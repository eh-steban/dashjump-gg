"""Lane pressure calculation service.

Computes per-wave, per-second pressure based on alive creep positions relative
to the nearest alive enemy lane objective (lane-assigned, not proximity-based).

Formula per second:
  centroid        = mean position of alive creeps in wave
  target          = nearest alive enemy objective (Guardian -> Walker -> ... -> Patron)
  own_frontline   = nearest alive own objective (same priority ordering, own team)
  lane_length     = euclidean(own_frontline, target)  -- expands as objectives die (surviving objectives are further apart)
  dist            = euclidean(centroid, target)
  raw_pressure    = clamp(1.0 - dist / lane_length, 0.0, 1.0)

  Phase-normalized channels (Options A + D):
    creep_term      = clamp(creep_count / phase.expected_creeps, 0.0, 1.0)
    player_term     = clamp(players_in_lane / phase.expected_players, 0.0, 1.0)
    creep_pressure  = raw_pressure * phase.creep_channel_weight * creep_term
    player_pressure = raw_pressure * phase.player_channel_weight * player_term
    pressure        = creep_pressure + player_pressure  (max = raw_pressure <= 1.0)

  Phase constants and tuning values live in app.domain.match_phase. The phase
  classifier is resolved from match_duration at transform time and injected here.

Ghost creep filtering note:
  The parser's CreepTracker already suppresses dead and ghost entities at the snapshot
  layer using an NPC state whitelist (IDLE | ALERT | COMBAT | INERT) combined with
  life_state == LIFE_ALIVE. A None entry in a creep timeline means the entity was
  dead, dying, or not yet active at that second. No additional ghost filtering is
  needed here.
"""

import math
from typing import Callable, Optional

from app.domain.boss import BossData, BossSnapshot
from app.domain.creep import LaneCreepData, CreepSnapshot
from app.domain.match_phase import PhaseConfig
from app.domain.lane_pressure import LanePressureData, LanePressureSnapshot
from app.domain.player import PlayerData, Positions
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Boss type priority (lower number = attacked first by creeps)
# Maps boss_name_hash custom_id values from parser to priority order.
# Priority: Guardian=1, Walker=2, Base Guardian=3, Shrine=4, Patron=5
_BOSS_PRIORITY: dict[int, int] = {
    21: 1,  # CNPC_TROOPERBOSS_ENTITY  - Guardian
    25: 2,  # CNPC_BOSS_TIER2_ENTITY   - Walker
    26: 3,  # CNPC_BARRACKBOSS_ENTITY  - Base Guardian
    27: 4,  # CCITADEL_DESTROYABLE_BUILDING_ENTITY - Shrine
    28: 5,  # CNPC_BOSS_TIER3_ENTITY   - Patron
}

# Enemy team mapping
# bidirectional lookup table:
# team 2's enemy is team 3, and team 3's enemy is team 2
_ENEMY_TEAM: dict[int, int] = {2: 3, 3: 2}

# Debug window -- set to a match-relative second to log 10 seconds of per-second pressure detail.
# Set to None to disable. Example: 1660 to inspect seconds 1660-1669.
_DEBUG_PRESSURE_WINDOW_START_S: int | None = None
_DEBUG_PRESSURE_WINDOW_LEN = 10


def _euclidean(x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x1 - x2
    dy = y1 - y2
    return math.sqrt(dx * dx + dy * dy)


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class LanePressureCalculator:
    """Calculate lane pressure from per-creep data and boss objective positions."""

    # ---------------------------------------------------------------------------
    # Public entry point
    # ---------------------------------------------------------------------------

    @staticmethod
    def process_creep_waves(
        lane_creep_data: LaneCreepData,
        boss_data: BossData,
        positions: Positions,
        players_data: list[PlayerData],
        phase_classifier: Callable[[int], PhaseConfig],
    ) -> LanePressureData:
        """Process all waves and calculate lane pressure per second.

        Args:
            lane_creep_data: Per-creep timeline data from parser.
            boss_data: Boss snapshot and health timeline data.
            positions: Per-second player position windows (0-indexed from match start).
            players_data: Player metadata used to resolve custom_id -> team.
            phase_classifier: Maps a match-relative second to its PhaseConfig.
                              Build with match_phase.build_phase_classifier(match_duration).

        Returns:
            LanePressureData keyed by wave_id.
        """
        if not lane_creep_data or not lane_creep_data.wave_meta:
            logger.warning("No lane creep data available - returning empty pressure data")
            return LanePressureData(pressure={})

        # Build objective lookup: (lane, team) -> sorted list of BossSnapshots by priority
        objective_map = LanePressureCalculator._build_objective_map(boss_data)

        # Pre-build player-in-lane counts: {second: {(team, lane): count}}
        player_counts = LanePressureCalculator._build_player_counts(positions, players_data)

        pressure_timeline: dict[str, list[Optional[LanePressureSnapshot]]] = {}

        for wave_id, wave_meta in lane_creep_data.wave_meta.items():
            lane = wave_meta.lane
            team = wave_meta.team
            enemy_team = _ENEMY_TEAM.get(team)
            if enemy_team is None:
                logger.error("Unknown team id %d in wave %s -- skipping wave", team, wave_id)
                continue

            own_objectives = objective_map.get((lane, team), [])
            enemy_objectives = objective_map.get((lane, enemy_team), [])

            # Determine timeline length from creep data
            timeline_length = LanePressureCalculator._wave_timeline_length(
                wave_id, lane_creep_data
            )
            if timeline_length == 0:
                continue

            snapshots: list[Optional[LanePressureSnapshot]] = []

            for second in range(timeline_length):
                alive_creeps = LanePressureCalculator._alive_creeps_at(
                    wave_id, second, lane_creep_data
                )

                if not alive_creeps:
                    snapshots.append(None)
                    continue

                # Centroid (internal only — not in output)
                centroid_x = sum(c.x for c in alive_creeps) / len(alive_creeps)
                centroid_y = sum(c.y for c in alive_creeps) / len(alive_creeps)

                # Dynamic lane_length: distance between own frontline and enemy frontline at this second
                target = LanePressureCalculator._current_target(
                    enemy_objectives, boss_data, second, wave_id
                )
                own_frontline = LanePressureCalculator._own_frontline_objective(
                    own_objectives, boss_data, second, wave_id
                )
                lane_length = _euclidean(own_frontline.x, own_frontline.y, target.x, target.y)

                if lane_length == 0.0:
                    logger.warning(
                        "%s s=%d: lane_length=0 -- own_frontline entity=%d and target entity=%d"
                        " share the same position; skipping second",
                        wave_id, second, own_frontline.entity_index, target.entity_index,
                    )
                    snapshots.append(None)
                    continue

                dist = _euclidean(centroid_x, centroid_y, target.x, target.y)
                raw_pressure = _clamp(1.0 - dist / lane_length, 0.0, 1.0)

                players_in_lane = player_counts.get(second, {}).get((team, lane), 0)

                phase_config = phase_classifier(second)
                creep_term = _clamp(len(alive_creeps) / phase_config.expected_creeps, 0.0, 1.0)
                player_term = _clamp(players_in_lane / phase_config.expected_players, 0.0, 1.0)
                creep_pressure = raw_pressure * phase_config.creep_channel_weight * creep_term
                player_pressure = raw_pressure * phase_config.player_channel_weight * player_term
                pressure = creep_pressure + player_pressure

                if (
                    _DEBUG_PRESSURE_WINDOW_START_S is not None
                    and _DEBUG_PRESSURE_WINDOW_START_S <= second
                    < _DEBUG_PRESSURE_WINDOW_START_S + _DEBUG_PRESSURE_WINDOW_LEN
                ):
                    logger.debug(
                        "%s s=%d phase=%s raw=%.2f "
                        "creep=%.2f(%d/%d) player=%.2f(%d/%d) -> %.2f",
                        wave_id, second, phase_config.phase.value, raw_pressure,
                        creep_term, len(alive_creeps), phase_config.expected_creeps,
                        player_term, players_in_lane, phase_config.expected_players,
                        pressure,
                    )

                attributed_players: list[int] = []
                seen: set[int] = set()
                for creep in alive_creeps:
                    for pid in creep.nearby_players:
                        if pid not in seen:
                            seen.add(pid)
                            attributed_players.append(pid)

                snapshots.append(
                    LanePressureSnapshot(
                        pressure=pressure,
                        team=team,
                        wave_id=wave_id,
                        creep_count=len(alive_creeps),
                        attributed_players=attributed_players,
                        match_phase=phase_config.phase.value,
                        creep_pressure=creep_pressure,
                        player_pressure=player_pressure,
                    )
                )

            pressure_timeline[wave_id] = snapshots

        logger.debug(
            "Calculated pressure for %d wave(s)",
            len(pressure_timeline),
        )

        return LanePressureData(pressure=pressure_timeline)

    # ---------------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------------

    @staticmethod
    def _build_objective_map(
        boss_data: BossData,
    ) -> dict[tuple[int, int], list[BossSnapshot]]:
        """Build lookup: (lane, team) -> BossSnapshots sorted by attack priority."""
        objective_map: dict[tuple[int, int], list[BossSnapshot]] = {}

        for snap in boss_data.snapshots:
            key = (snap.lane, snap.team)
            objective_map.setdefault(key, []).append(snap)

        # Sort each bucket by priority (lower custom_id priority value = first target)
        for key in objective_map:
            objective_map[key].sort(
                key=lambda s: _BOSS_PRIORITY.get(s.custom_id, 99)
            )

        return objective_map

    @staticmethod
    def _build_player_counts(
        positions: Positions,
        players_data: list[PlayerData],
    ) -> dict[int, dict[tuple[int, int], int]]:
        """Pre-build per-second (team, lane) -> player count lookup.

        Only counts human players with an active lane assignment (deduced_lane != 0).
        Players in base or jungle (deduced_lane == 0) are excluded.
        """
        custom_id_to_team: dict[str, int] = {p.custom_id: p.team for p in players_data}
        counts: dict[int, dict[tuple[int, int], int]] = {}
        for second, window in enumerate(positions):
            for pos in window:
                if pos.is_npc or pos.deduced_lane == 0:
                    continue
                team = custom_id_to_team.get(pos.custom_id)
                if team is None:
                    continue
                key = (team, pos.deduced_lane)
                second_counts = counts.setdefault(second, {})
                second_counts[key] = second_counts.get(key, 0) + 1
        return counts

    @staticmethod
    def _wave_timeline_length(wave_id: str, lane_creep_data: LaneCreepData) -> int:
        """Return the timeline length for this wave by finding any live creep snapshot.

        Every wave has at least one live snapshot (creeps live for at least ~1 second),
        so we can return as soon as we find a matching entry.
        """
        for timeline in lane_creep_data.creeps.values():
            for snap in timeline:
                if snap is not None and snap.wave_id == wave_id:
                    return len(timeline)
        logger.warning(
            "No live snapshots found for wave %s -- wave_meta references unknown wave (orphan wave; skipping)",
            wave_id,
        )
        return 0

    @staticmethod
    def _alive_creeps_at(
        wave_id: str,
        second: int,
        lane_creep_data: LaneCreepData,
    ) -> list[CreepSnapshot]:
        """Return all alive creep snapshots for a wave at a given second.

        A non-None snapshot is alive by definition -- the parser's CreepTracker
        suppresses dead and ghost entities at the source using an NPC state whitelist.
        Cage creeps (is_cage=True) are excluded: they are zipline transit units,
        not lane fighters.
        """
        alive: list[CreepSnapshot] = []
        for timeline in lane_creep_data.creeps.values():
            if second >= len(timeline):
                continue
            snap = timeline[second]
            if snap is not None and snap.wave_id == wave_id and not snap.is_cage:
                alive.append(snap)
        return alive

    @staticmethod
    def _near_objective(
        snap: CreepSnapshot,
        objective_positions: list[tuple[float, float]],
        range_units: float,
    ) -> bool:
        """Return True if this snapshot is within range_units of any objective position.

        Utility for objective-proximity analysis -- e.g., attributing players or creeps
        to an objective fight.
        """
        for ox, oy in objective_positions:
            dx = snap.x - ox
            dy = snap.y - oy
            if dx * dx + dy * dy < range_units * range_units:
                return True
        return False

    @staticmethod
    def _current_target(
        enemy_objectives: list[BossSnapshot],
        boss_data: BossData,
        second: int,
        wave_id: str,
    ) -> BossSnapshot:
        """Find the lowest-priority enemy objective that is alive at the given second.

        Liveness check (both must pass to treat a boss as dead):
        - death_time_s: authoritative -- set by the parser at the deletion tick
        - health_timeline: belt-and-suspenders -- health=0 carried forward after death
        health_timeline is a list of dicts keyed by str(entity_index).
        """
        health_window = boss_data.health_timeline[second] if second < len(boss_data.health_timeline) else {}

        for boss in enemy_objectives:  # Already sorted by priority
            if boss.death_time_s is not None and second >= boss.death_time_s:
                continue  # Confirmed dead via authoritative death timestamp
            key = str(boss.entity_index)
            health = health_window.get(key)
            if health is None or health > 0:
                return boss

        # All objectives confirmed dead; game should be over at this point.
        logger.warning(
            "%s s=%d: all enemy objectives confirmed dead -- falling back to patron entity=%d;"
            " pressure will be 0 if creeps are still active",
            wave_id, second, enemy_objectives[-1].entity_index,
        )
        return enemy_objectives[-1]

    @staticmethod
    def _own_frontline_objective(
        own_objectives: list[BossSnapshot],
        boss_data: BossData,
        second: int,
        wave_id: str,
    ) -> BossSnapshot:
        """Find the lowest-priority own objective still alive at this second.

        This is the 'own frontline' -- the nearest own objective to neutral ground.
        Used as the near endpoint when computing dynamic lane_length per second.

        Liveness check mirrors _current_target: death_time_s first, health_timeline second.
        """
        health_window = boss_data.health_timeline[second] if second < len(boss_data.health_timeline) else {}

        for boss in own_objectives:  # Already sorted by priority
            if boss.death_time_s is not None and second >= boss.death_time_s:
                continue  # Confirmed dead via authoritative death timestamp
            key = str(boss.entity_index)
            health = health_window.get(key)
            if health is None or health > 0:
                return boss

        # All own objectives confirmed dead; game should be over.
        logger.warning(
            "%s s=%d: all own objectives confirmed dead -- falling back to patron entity=%d",
            wave_id, second, own_objectives[-1].entity_index,
        )
        return own_objectives[-1]
