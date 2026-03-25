"""Match phase classification and phase-specific tuning constants.

Maps any match-relative second to one of three phases (laning / mid / late)
and provides the per-phase constants consumed by the lane pressure formula.

Tuning
------
All calibration constants are grouped below. Adjust these values to tune
lane pressure without touching service logic. Each phase requires that
creep_weight + player_weight == 1.0 (enforced at construction time).

Phase boundaries are expressed as fractions of match duration so they scale
correctly across matches of different lengths. Call build_phase_classifier()
with the known match_duration at transform time to get a callable that resolves
any second to its PhaseConfig.

Extensibility
-------------
PhaseConfig is a plain frozen dataclass -- injectable at the service layer.
A future coach-config feature can load per-rank or per-game-mode PhaseConfigs
from the DB and pass them to build_phase_classifier() without changing any
service code.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable

# ---------------------------------------------------------------------------
# Phase tuning -- adjust these values to calibrate lane pressure.
# creep_weight + player_weight must equal 1.0 per phase.
# TODO: calibrate with coaches
# ---------------------------------------------------------------------------

_LANING_EXPECTED_CREEPS  = 4
_LANING_EXPECTED_PLAYERS = 2
_LANING_CREEP_WEIGHT     = 0.40
_LANING_PLAYER_WEIGHT    = 0.60

_MID_EXPECTED_CREEPS     = 6
_MID_EXPECTED_PLAYERS    = 3
_MID_CREEP_WEIGHT        = 0.50
_MID_PLAYER_WEIGHT       = 0.50

_LATE_EXPECTED_CREEPS    = 8
_LATE_EXPECTED_PLAYERS   = 5
_LATE_CREEP_WEIGHT       = 0.60
_LATE_PLAYER_WEIGHT      = 0.40

# Phase boundary fractions of match_duration (0-33% laning, 33-66% mid, 66-100% late)
_LANING_END_FRACTION = 1 / 3
_MID_END_FRACTION    = 2 / 3

# ---------------------------------------------------------------------------
# Domain types
# ---------------------------------------------------------------------------


class MatchPhase(str, Enum):
    LANING = "laning"
    MID    = "mid"
    LATE   = "late"


@dataclass(frozen=True)
class PhaseConfig:
    """Per-phase constants for lane pressure normalization.

    expected_creeps / expected_players define the "full lane" denominator
    for each channel. creep_channel_weight + player_channel_weight must == 1.0.
    """

    phase: MatchPhase
    expected_creeps: int
    expected_players: int
    creep_channel_weight: float
    player_channel_weight: float

    def __post_init__(self) -> None:
        total = self.creep_channel_weight + self.player_channel_weight
        if abs(total - 1.0) > 1e-9:
            raise ValueError(
                f"PhaseConfig({self.phase}): creep_channel_weight + player_channel_weight "
                f"must equal 1.0, got {total}"
            )


# ---------------------------------------------------------------------------
# Default phase configs (built from tuning constants above)
# ---------------------------------------------------------------------------

_PHASE_CONFIGS: dict[MatchPhase, PhaseConfig] = {
    MatchPhase.LANING: PhaseConfig(
        phase=MatchPhase.LANING,
        expected_creeps=_LANING_EXPECTED_CREEPS,
        expected_players=_LANING_EXPECTED_PLAYERS,
        creep_channel_weight=_LANING_CREEP_WEIGHT,
        player_channel_weight=_LANING_PLAYER_WEIGHT,
    ),
    MatchPhase.MID: PhaseConfig(
        phase=MatchPhase.MID,
        expected_creeps=_MID_EXPECTED_CREEPS,
        expected_players=_MID_EXPECTED_PLAYERS,
        creep_channel_weight=_MID_CREEP_WEIGHT,
        player_channel_weight=_MID_PLAYER_WEIGHT,
    ),
    MatchPhase.LATE: PhaseConfig(
        phase=MatchPhase.LATE,
        expected_creeps=_LATE_EXPECTED_CREEPS,
        expected_players=_LATE_EXPECTED_PLAYERS,
        creep_channel_weight=_LATE_CREEP_WEIGHT,
        player_channel_weight=_LATE_PLAYER_WEIGHT,
    ),
}


# ---------------------------------------------------------------------------
# Classifier factory
# ---------------------------------------------------------------------------


def build_phase_classifier(
    match_duration: int,
    phase_configs: dict[MatchPhase, PhaseConfig] | None = None,
) -> Callable[[int], PhaseConfig]:
    """Return a function that maps a match-relative second to its PhaseConfig.

    Args:
        match_duration: Total match duration in seconds (total_match_time_s - match_start_time_s).
        phase_configs:  Optional override -- pass custom configs for coach tuning or tests.
                        Defaults to _PHASE_CONFIGS (the module-level tuning constants).

    Returns:
        classify(second: int) -> PhaseConfig
    """
    configs = phase_configs if phase_configs is not None else _PHASE_CONFIGS
    laning_end = int(match_duration * _LANING_END_FRACTION)
    mid_end    = int(match_duration * _MID_END_FRACTION)

    def classify(second: int) -> PhaseConfig:
        if second < laning_end:
            return configs[MatchPhase.LANING]
        if second < mid_end:
            return configs[MatchPhase.MID]
        return configs[MatchPhase.LATE]

    return classify
