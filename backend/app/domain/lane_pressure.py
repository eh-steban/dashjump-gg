"""Lane pressure domain models for map control tracking."""

from typing import Optional
from sqlmodel import SQLModel


class LanePressureSnapshot(SQLModel):
    """Snapshot of lane pressure at a given second.

    pressure = creep_pressure + player_pressure, bounded [0.0, raw_pressure].
    raw_pressure itself is clamped to [0.0, 1.0], so pressure never exceeds 1.0.

    creep_pressure and player_pressure expose each channel separately for
    coaching analysis and future UI breakdowns.
    """

    pressure: float               # creep_pressure + player_pressure (≤ 1.0)
    team: int                     # Team (2 = Amber, 3 = Sapphire)
    wave_id: str                  # "lane_team_spawnsec"
    creep_count: int              # alive creep count at this second
    attributed_players: list[int] # union of nearby_players across alive creeps
    match_phase: str              # match phase: "laning", "mid", or "late"
    creep_pressure: float         # raw * creep_channel_weight * creep_term
    player_pressure: float        # raw * player_channel_weight * player_term


class LanePressureData(SQLModel):
    """Container for all lane pressure data.

    Key: wave_id (same keys as LaneCreepData.wave_meta)
    Value: per-second snapshots (None = no alive creeps that second)
    """

    pressure: dict[str, list[Optional[LanePressureSnapshot]]]
