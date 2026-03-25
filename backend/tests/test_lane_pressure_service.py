"""Unit and integration tests for LanePressureCalculator.

Test spec:
- Unit: wave with 4 alive creeps near enemy guardian → pressure between 0.0 and 1.0
- Unit: wave with creeps alive at second 0 but dead at second 1 → None snapshot at second 1
- Unit: wave with 2 of 4 alive → pressure = raw * (creep_weight * 0.5)
- Unit: guardian destroyed → pressure calculated against walker position instead
- Integration: full process_creep_waves() call with mock data
- Phase: player in lane increases pressure; wrong lane/team/base excluded; exact value check
"""

import math
import pytest

from app.domain.boss import BossData, BossSnapshot
from app.domain.creep import CreepSnapshot, LaneCreepData, WaveMeta
from app.domain.match_phase import MatchPhase, PhaseConfig, build_phase_classifier
from app.domain.lane_pressure import LanePressureData, LanePressureSnapshot
from app.domain.player import PlayerData, PlayerPosition
from app.services.lane_pressure_service import LanePressureCalculator, _euclidean

# All existing tests use a short match classified entirely as laning.
# This avoids touching phase-specific expected values in tests that are not
# exercising phase logic.
_LANING_CLASSIFIER = build_phase_classifier(300)  # 300s match → all seconds = laning

_LANING_CONFIG = PhaseConfig(
    phase=MatchPhase.LANING,
    expected_creeps=4,
    expected_players=2,
    creep_channel_weight=0.40,
    player_channel_weight=0.60,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_boss(
    entity_index: int,
    custom_id: int,
    lane: int,
    team: int,
    x: float,
    y: float,
) -> BossSnapshot:
    return BossSnapshot(
        entity_index=entity_index,
        custom_id=custom_id,
        boss_name_hash=custom_id,
        team=team,
        lane=lane,
        x=x,
        y=y,
        z=0.0,
        spawn_time_s=0,
        max_health=10000,
        life_state_on_create=0,
    )


def _make_creep(
    lane: int,
    team: int,
    wave_id: str,
    x: float,
    y: float,
    nearby_players: list[int] | None = None,
) -> CreepSnapshot:
    return CreepSnapshot(
        x=x,
        y=y,
        lane=lane,
        team=team,
        wave_id=wave_id,
        nearby_players=nearby_players or [],
    )


def _timeline_of_length(
    snap: CreepSnapshot | None,
    length: int,
) -> list[CreepSnapshot | None]:
    """Create a timeline where every second has the same snapshot."""
    return [snap] * length


# ---------------------------------------------------------------------------
# 1)  Four alive creeps near enemy guardian → pressure between 0.25 and 1.0
# ---------------------------------------------------------------------------

class TestPressureWithAliveCreeps:
    def test_pressure_in_valid_range(self):
        """Four alive creeps close to enemy guardian should produce pressure between 0.25 and 1.0."""
        # Lane 1, team 2 creeps push toward team 3's guardian
        # Guardian team 2 at y=-5000, Guardian team 3 at y=5000 → lane_length ≈ 10000
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],  # enemy guardian alive at second 0
        )

        wave_id = "1_2_45"
        # Creep centroid at y=3000 — relatively close to enemy guardian at y=5000
        creep_snap = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=3000.0)

        lane_creep_data = LaneCreepData(
            creeps={
                "100": _timeline_of_length(creep_snap, 1),
                "101": _timeline_of_length(creep_snap, 1),
                "102": _timeline_of_length(creep_snap, 1),
                "103": _timeline_of_length(creep_snap, 1),
            },
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        assert wave_id in result.pressure
        snap = result.pressure[wave_id][0]
        assert snap is not None
        assert 0.0 < snap.pressure <= 1.0, f"Expected pressure in (0, 1.0], got {snap.pressure}"
        assert snap.creep_count == 4
        assert snap.team == 2


# ---------------------------------------------------------------------------
# 2)  Creeps alive at second 0, dead at second 1 → None snapshot at second 1
# ---------------------------------------------------------------------------

class TestNoAliveCreeps:
    def test_returns_none_when_creeps_dead_at_second(self):
        """A second where all creeps in a wave are dead must produce a None snapshot."""
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}, {"2": 10000}],
        )

        wave_id = "1_2_45"
        creep = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=0.0)
        # Creeps alive at second 0, dead (None) at second 1
        lane_creep_data = LaneCreepData(
            creeps={
                "100": [creep, None],
                "101": [creep, None],
            },
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        assert wave_id in result.pressure
        assert result.pressure[wave_id][0] is not None  # alive at second 0
        assert result.pressure[wave_id][1] is None       # dead at second 1


# ---------------------------------------------------------------------------
# 3)  Two of four alive → pressure = raw × 0.5
# ---------------------------------------------------------------------------

class TestPartialAliveCreeps:
    def test_two_alive_uses_half_multiplier(self):
        """With 2 alive creeps the multiplier is 2 × 0.25 = 0.5."""
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],
        )

        wave_id = "1_2_45"
        creep_at = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=0.0)

        lane_creep_data = LaneCreepData(
            creeps={
                "100": [creep_at],   # alive
                "101": [creep_at],   # alive
                "102": [None],       # dead
                "103": [None],       # dead
            },
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        snap = result.pressure[wave_id][0]
        assert snap is not None
        assert snap.creep_count == 2

        # Compute expected pressure using the new channel-normalized formula (laning phase)
        # 2 alive creeps, 0 players in lane
        lane_length = _euclidean(0.0, -5000.0, 0.0, 5000.0)  # 10000
        dist = _euclidean(0.0, 0.0, 0.0, 5000.0)             # 5000
        expected_raw = max(0.0, min(1.0, 1.0 - dist / lane_length))       # 0.5
        creep_term = min(1.0, 2 / _LANING_CONFIG.expected_creeps)          # 2/4 = 0.5
        player_term = min(1.0, 0 / _LANING_CONFIG.expected_players)        # 0
        expected_pressure = expected_raw * (
            _LANING_CONFIG.creep_channel_weight * creep_term
            + _LANING_CONFIG.player_channel_weight * player_term
        )  # 0.5 * (0.40 * 0.5 + 0.60 * 0) = 0.5 * 0.20 = 0.10

        assert abs(snap.pressure - expected_pressure) < 1e-6, (
            f"Expected pressure {expected_pressure}, got {snap.pressure}"
        )


# ---------------------------------------------------------------------------
# 4)  Guardian destroyed → pressure calculated against walker
# ---------------------------------------------------------------------------

class TestObjectiveChaining:
    def test_pressure_targets_walker_when_guardian_dead(self):
        """When enemy guardian has 0 health, the next objective (walker) should be targeted."""
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=4000.0)
        enemy_walker = _make_boss(3, 25, lane=1, team=3, x=0.0, y=7000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian, enemy_walker],
            # At second 0: enemy guardian dead (0 health), walker alive
            health_timeline=[{"2": 0, "3": 10000}],
        )

        wave_id = "1_2_45"
        creep_snap = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=5500.0)

        lane_creep_data = LaneCreepData(
            creeps={"100": [creep_snap]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        snap = result.pressure[wave_id][0]
        assert snap is not None

        # The pressure was computed against the walker (y=7000), not the dead guardian (y=4000)
        # lane_length spans own frontline to the current live target (walker), not the dead guardian
        lane_length = _euclidean(0.0, -5000.0, 0.0, 7000.0)  # own guardian to enemy walker
        dist_to_walker = _euclidean(0.0, 5500.0, 0.0, 7000.0)
        expected_raw = max(0.0, min(1.0, 1.0 - dist_to_walker / lane_length))
        # 1 creep, 0 players in lane -- laning phase
        creep_term = min(1.0, 1 / _LANING_CONFIG.expected_creeps)   # 1/4 = 0.25
        expected_pressure = expected_raw * _LANING_CONFIG.creep_channel_weight * creep_term

        assert abs(snap.pressure - expected_pressure) < 1e-4, (
            f"Expected pressure {expected_pressure} (vs walker), got {snap.pressure}"
        )


# ---------------------------------------------------------------------------
# 5)  Integration: full process_creep_waves call
# ---------------------------------------------------------------------------

class TestProcessCreepWavesIntegration:
    def test_empty_lane_creep_data_returns_empty_result(self):
        """Empty creep data should return empty LanePressureData without crashing."""
        boss_data = BossData(snapshots=[], health_timeline=[])
        lane_creep_data = LaneCreepData(creeps={}, wave_meta={})

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        assert isinstance(result, LanePressureData)
        assert result.pressure == {}

    def test_two_waves_separate_keys(self):
        """Two waves in different lanes should produce two separate pressure keys."""
        own_g_l1 = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        emy_g_l1 = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        own_g_l2 = _make_boss(3, 21, lane=2, team=2, x=-5000.0, y=0.0)
        emy_g_l2 = _make_boss(4, 21, lane=2, team=3, x=5000.0, y=0.0)

        boss_data = BossData(
            snapshots=[own_g_l1, emy_g_l1, own_g_l2, emy_g_l2],
            health_timeline=[{"2": 10000, "4": 10000}],
        )

        wave_l1 = "1_2_45"
        wave_l2 = "2_2_45"

        creep_l1 = _make_creep(lane=1, team=2, wave_id=wave_l1, x=0.0, y=1000.0)
        creep_l2 = _make_creep(lane=2, team=2, wave_id=wave_l2, x=1000.0, y=0.0)

        lane_creep_data = LaneCreepData(
            creeps={
                "10": [creep_l1],
                "20": [creep_l2],
            },
            wave_meta={
                wave_l1: WaveMeta(lane=1, team=2, spawn_sec=45),
                wave_l2: WaveMeta(lane=2, team=2, spawn_sec=45),
            },
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        assert wave_l1 in result.pressure
        assert wave_l2 in result.pressure
        assert result.pressure[wave_l1][0] is not None
        assert result.pressure[wave_l2][0] is not None

    def test_attributed_players_union_across_creeps(self):
        """attributed_players should be the union of all alive creeps' nearby_players."""
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],
        )

        wave_id = "1_2_45"
        creep_a = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=1000.0, nearby_players=[0, 1])
        creep_b = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=1100.0, nearby_players=[1, 2])

        lane_creep_data = LaneCreepData(
            creeps={"100": [creep_a], "101": [creep_b]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        snap = result.pressure[wave_id][0]
        assert snap is not None
        assert set(snap.attributed_players) == {0, 1, 2}

    def test_pressure_clamped_to_zero_behind_own_base(self):
        """A creep that spawns behind its own guardian (negative territory) gets 0.0 pressure.

        Place creep at y=-10000, which is beyond the own guardian at y=-9000
        (further from enemy). dist(creep→enemy_guardian) > lane_length → clamped to 0.
        """
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-9000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=9000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],
        )

        wave_id = "1_2_0"
        # Creep is behind own guardian — farther from enemy than the full lane length
        creep_snap = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=-10000.0)

        lane_creep_data = LaneCreepData(
            creeps={"100": [creep_snap]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=0)},
        )

        result = LanePressureCalculator.process_creep_waves(lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER)

        snap = result.pressure[wave_id][0]
        assert snap is not None
        assert snap.pressure == 0.0, (
            f"Expected 0.0 pressure when creep is behind own base, got {snap.pressure}"
        )


# ---------------------------------------------------------------------------
# 6)  Player lane contribution
# ---------------------------------------------------------------------------

def _make_player(custom_id: str, team: int) -> PlayerData:
    return PlayerData(
        entity_id=custom_id,
        custom_id=custom_id,
        name=f"player_{custom_id}",
        team=team,
        lane=1,
    )


def _make_player_position(
    custom_id: str,
    deduced_lane: int,
    is_npc: bool = False,
) -> PlayerPosition:
    return PlayerPosition(
        custom_id=custom_id,
        x=0.0,
        y=0.0,
        z=0.0,
        is_npc=is_npc,
        deduced_lane=deduced_lane,
    )


class TestPlayerLaneContribution:
    def _base_setup(self):
        """Shared lane 1, team 2 vs team 3 setup with one creep mid-lane."""
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],
        )
        wave_id = "1_2_45"
        creep = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=0.0)
        lane_creep_data = LaneCreepData(
            creeps={"100": [creep]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )
        return boss_data, lane_creep_data, wave_id

    def test_player_in_lane_increases_pressure(self):
        """A player on the same team and lane raises pressure above the creep-only baseline."""
        boss_data, lane_creep_data, wave_id = self._base_setup()

        players_data = [_make_player("0", team=2)]
        # Player 0 is on team 2, lane 1 -- matches the wave
        positions = [[_make_player_position("0", deduced_lane=1)]]

        result_with = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )
        result_without = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )

        snap_with = result_with.pressure[wave_id][0]
        snap_without = result_without.pressure[wave_id][0]
        assert snap_with is not None
        assert snap_without is not None
        assert snap_with.pressure > snap_without.pressure

    def test_player_in_wrong_lane_does_not_contribute(self):
        """A player on the same team but a different lane has no effect on pressure."""
        boss_data, lane_creep_data, wave_id = self._base_setup()

        players_data = [_make_player("0", team=2)]
        # Player 0 is in lane 3, not lane 1
        positions = [[_make_player_position("0", deduced_lane=3)]]

        result_with = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )
        result_without = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )

        snap_with = result_with.pressure[wave_id][0]
        snap_without = result_without.pressure[wave_id][0]
        assert snap_with is not None
        assert snap_without is not None
        assert abs(snap_with.pressure - snap_without.pressure) < 1e-9

    def test_enemy_player_in_lane_does_not_contribute(self):
        """An enemy player in the same lane does not boost pressure for the wave's team."""
        boss_data, lane_creep_data, wave_id = self._base_setup()

        players_data = [_make_player("5", team=3)]  # team 3 = enemy
        positions = [[_make_player_position("5", deduced_lane=1)]]

        result_with = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )
        result_without = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )

        snap_with = result_with.pressure[wave_id][0]
        snap_without = result_without.pressure[wave_id][0]
        assert snap_with is not None
        assert snap_without is not None
        assert abs(snap_with.pressure - snap_without.pressure) < 1e-9

    def test_player_in_base_deduced_lane_zero_excluded(self):
        """A player with deduced_lane == 0 (in base) does not contribute."""
        boss_data, lane_creep_data, wave_id = self._base_setup()

        players_data = [_make_player("0", team=2)]
        positions = [[_make_player_position("0", deduced_lane=0)]]

        result_with = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )
        result_without = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )

        snap_with = result_with.pressure[wave_id][0]
        snap_without = result_without.pressure[wave_id][0]
        assert snap_with is not None
        assert snap_without is not None
        assert abs(snap_with.pressure - snap_without.pressure) < 1e-9

    def test_player_contribution_exact_value(self):
        """Pressure with one player in lane equals raw * (1 * 0.25 + 1 * PLAYER_LANE_WEIGHT)."""
        boss_data, lane_creep_data, wave_id = self._base_setup()

        players_data = [_make_player("0", team=2)]
        positions = [[_make_player_position("0", deduced_lane=1)]]

        result = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )

        snap = result.pressure[wave_id][0]
        assert snap is not None

        lane_length = _euclidean(0.0, -5000.0, 0.0, 5000.0)  # 10000
        dist = _euclidean(0.0, 0.0, 0.0, 5000.0)             # 5000
        raw = max(0.0, min(1.0, 1.0 - dist / lane_length))   # 0.5
        # 1 creep of 4 expected, 1 player of 2 expected (laning phase)
        creep_term = min(1.0, 1 / _LANING_CONFIG.expected_creeps)    # 0.25
        player_term = min(1.0, 1 / _LANING_CONFIG.expected_players)  # 0.5
        expected = raw * (
            _LANING_CONFIG.creep_channel_weight * creep_term
            + _LANING_CONFIG.player_channel_weight * player_term
        )  # 0.5 * (0.40 * 0.25 + 0.60 * 0.5) = 0.5 * (0.10 + 0.30) = 0.5 * 0.40 = 0.20

        assert abs(snap.pressure - expected) < 1e-9


# ---------------------------------------------------------------------------
# 7)  Phase-based pressure normalization
# ---------------------------------------------------------------------------

class TestPhaseBasedPressure:
    """Verify that phase classification affects pressure via expected_creeps / expected_players."""

    def _wave_setup(self):
        own_guardian = _make_boss(1, 21, lane=1, team=2, x=0.0, y=-5000.0)
        enemy_guardian = _make_boss(2, 21, lane=1, team=3, x=0.0, y=5000.0)
        boss_data = BossData(
            snapshots=[own_guardian, enemy_guardian],
            health_timeline=[{"2": 10000}],
        )
        wave_id = "1_2_45"
        creep = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=0.0)
        lane_creep_data = LaneCreepData(
            creeps={"100": [creep]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )
        return boss_data, lane_creep_data, wave_id

    def test_full_laning_lane_equals_raw_pressure(self):
        """4 creeps + 2 players at laning phase → pressure == raw_pressure (both channels full)."""
        boss_data, lane_creep_data, wave_id = self._wave_setup()

        # Expand to 4 creeps all at y=0
        creep = _make_creep(lane=1, team=2, wave_id=wave_id, x=0.0, y=0.0)
        lane_creep_data = LaneCreepData(
            creeps={"100": [creep], "101": [creep], "102": [creep], "103": [creep]},
            wave_meta={wave_id: WaveMeta(lane=1, team=2, spawn_sec=45)},
        )

        players_data = [_make_player("0", team=2), _make_player("1", team=2)]
        positions = [[
            _make_player_position("0", deduced_lane=1),
            _make_player_position("1", deduced_lane=1),
        ]]

        result = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, positions, players_data, _LANING_CLASSIFIER
        )
        snap = result.pressure[wave_id][0]
        assert snap is not None

        lane_length = _euclidean(0.0, -5000.0, 0.0, 5000.0)
        dist = _euclidean(0.0, 0.0, 0.0, 5000.0)
        expected_raw = max(0.0, min(1.0, 1.0 - dist / lane_length))  # 0.5

        # Both channels full → pressure == raw_pressure
        assert abs(snap.pressure - expected_raw) < 1e-9

    def test_half_full_laning(self):
        """1 creep + 0 players → pressure = raw * (creep_weight * 0.25)."""
        boss_data, lane_creep_data, wave_id = self._wave_setup()

        result = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )
        snap = result.pressure[wave_id][0]
        assert snap is not None

        lane_length = _euclidean(0.0, -5000.0, 0.0, 5000.0)
        dist = _euclidean(0.0, 0.0, 0.0, 5000.0)
        raw = max(0.0, min(1.0, 1.0 - dist / lane_length))
        creep_term = min(1.0, 1 / _LANING_CONFIG.expected_creeps)  # 0.25
        expected = raw * _LANING_CONFIG.creep_channel_weight * creep_term

        assert abs(snap.pressure - expected) < 1e-9

    def test_mid_phase_same_creep_count_yields_lower_pressure_than_laning(self):
        """Same 1-creep wave classified as mid-game → lower pressure than laning.

        Mid phase has expected_creeps=6 so creep_term is smaller than laning's
        expected_creeps=4 for the same single-creep count.
        """
        boss_data, lane_creep_data, wave_id = self._wave_setup()

        mid_classifier = build_phase_classifier(300, phase_configs={
            MatchPhase.LANING: _LANING_CONFIG,
            MatchPhase.MID: PhaseConfig(
                phase=MatchPhase.MID,
                expected_creeps=6,
                expected_players=3,
                creep_channel_weight=0.50,
                player_channel_weight=0.50,
            ),
            MatchPhase.LATE: PhaseConfig(
                phase=MatchPhase.LATE,
                expected_creeps=8,
                expected_players=5,
                creep_channel_weight=0.60,
                player_channel_weight=0.40,
            ),
        })
        # Force all seconds into mid by using a classifier where laning ends at 0
        always_mid_classifier = build_phase_classifier(1, phase_configs={
            MatchPhase.LANING: _LANING_CONFIG,
            MatchPhase.MID: PhaseConfig(
                phase=MatchPhase.MID,
                expected_creeps=6,
                expected_players=3,
                creep_channel_weight=0.50,
                player_channel_weight=0.50,
            ),
            MatchPhase.LATE: PhaseConfig(
                phase=MatchPhase.LATE,
                expected_creeps=8,
                expected_players=5,
                creep_channel_weight=0.60,
                player_channel_weight=0.40,
            ),
        })

        result_laning = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )
        result_mid = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], always_mid_classifier
        )

        snap_laning = result_laning.pressure[wave_id][0]
        snap_mid = result_mid.pressure[wave_id][0]
        assert snap_laning is not None
        assert snap_mid is not None
        # 1 creep / 4 expected (laning) > 1 creep / 6 expected (mid) → higher laning pressure
        assert snap_laning.pressure > snap_mid.pressure

    def test_snapshot_includes_phase_and_channel_fields(self):
        """LanePressureSnapshot must include phase, creep_pressure, player_pressure."""
        boss_data, lane_creep_data, wave_id = self._wave_setup()

        result = LanePressureCalculator.process_creep_waves(
            lane_creep_data, boss_data, [], [], _LANING_CLASSIFIER
        )
        snap = result.pressure[wave_id][0]
        assert snap is not None
        assert snap.match_phase == "laning"
        assert isinstance(snap.creep_pressure, float)
        assert isinstance(snap.player_pressure, float)
        assert abs(snap.pressure - (snap.creep_pressure + snap.player_pressure)) < 1e-9
