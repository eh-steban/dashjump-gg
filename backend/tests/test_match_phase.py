"""Unit tests for the match_phase domain module.

Tests build_phase_classifier() boundary conditions and PhaseConfig invariant enforcement.
Uses match_duration=3000 for round phase boundaries: laning ends at 1000s, mid ends at 2000s.
"""

import pytest

from app.domain.match_phase import (
    MatchPhase,
    PhaseConfig,
    build_phase_classifier,
    _PHASE_CONFIGS,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

MATCH_DURATION = 3000  # laning: 0-999, mid: 1000-1999, late: 2000-2999


@pytest.fixture
def classify():
    return build_phase_classifier(MATCH_DURATION)


# ---------------------------------------------------------------------------
# Phase boundary tests
# ---------------------------------------------------------------------------

class TestPhaseClassifierBoundaries:
    def test_second_zero_is_laning(self, classify):
        assert classify(0).phase == MatchPhase.LANING

    def test_last_laning_second(self, classify):
        assert classify(999).phase == MatchPhase.LANING

    def test_first_mid_second(self, classify):
        assert classify(1000).phase == MatchPhase.MID

    def test_last_mid_second(self, classify):
        assert classify(1999).phase == MatchPhase.MID

    def test_first_late_second(self, classify):
        assert classify(2000).phase == MatchPhase.LATE

    def test_last_second_is_late(self, classify):
        assert classify(2999).phase == MatchPhase.LATE


# ---------------------------------------------------------------------------
# PhaseConfig field correctness
# ---------------------------------------------------------------------------

class TestPhaseConfigFields:
    def test_laning_config(self, classify):
        config = classify(0)
        assert config.expected_creeps == _PHASE_CONFIGS[MatchPhase.LANING].expected_creeps
        assert config.expected_players == _PHASE_CONFIGS[MatchPhase.LANING].expected_players
        assert config.creep_channel_weight == _PHASE_CONFIGS[MatchPhase.LANING].creep_channel_weight
        assert config.player_channel_weight == _PHASE_CONFIGS[MatchPhase.LANING].player_channel_weight

    def test_mid_config(self, classify):
        config = classify(1000)
        assert config.expected_creeps == _PHASE_CONFIGS[MatchPhase.MID].expected_creeps
        assert config.expected_players == _PHASE_CONFIGS[MatchPhase.MID].expected_players

    def test_late_config(self, classify):
        config = classify(2000)
        assert config.expected_creeps == _PHASE_CONFIGS[MatchPhase.LATE].expected_creeps
        assert config.expected_players == _PHASE_CONFIGS[MatchPhase.LATE].expected_players

    def test_creep_weight_scales_up_across_phases(self):
        """creep_channel_weight increases from laning to late."""
        laning = _PHASE_CONFIGS[MatchPhase.LANING].creep_channel_weight
        mid    = _PHASE_CONFIGS[MatchPhase.MID].creep_channel_weight
        late   = _PHASE_CONFIGS[MatchPhase.LATE].creep_channel_weight
        assert laning < mid < late

    def test_player_weight_scales_down_across_phases(self):
        """player_channel_weight decreases from laning to late."""
        laning = _PHASE_CONFIGS[MatchPhase.LANING].player_channel_weight
        mid    = _PHASE_CONFIGS[MatchPhase.MID].player_channel_weight
        late   = _PHASE_CONFIGS[MatchPhase.LATE].player_channel_weight
        assert laning > mid > late


# ---------------------------------------------------------------------------
# PhaseConfig invariant enforcement
# ---------------------------------------------------------------------------

class TestPhaseConfigInvariant:
    def test_weights_must_sum_to_one(self):
        with pytest.raises(ValueError, match="must equal 1.0"):
            PhaseConfig(
                phase=MatchPhase.LANING,
                expected_creeps=4,
                expected_players=2,
                creep_channel_weight=0.6,
                player_channel_weight=0.6,  # sum = 1.2, invalid
            )

    def test_valid_config_does_not_raise(self):
        config = PhaseConfig(
            phase=MatchPhase.MID,
            expected_creeps=6,
            expected_players=3,
            creep_channel_weight=0.5,
            player_channel_weight=0.5,
        )
        assert config.phase == MatchPhase.MID


# ---------------------------------------------------------------------------
# Custom phase_configs injection
# ---------------------------------------------------------------------------

class TestCustomPhaseConfigs:
    def test_custom_configs_are_used(self):
        custom = {
            MatchPhase.LANING: PhaseConfig(
                phase=MatchPhase.LANING,
                expected_creeps=10,
                expected_players=5,
                creep_channel_weight=0.3,
                player_channel_weight=0.7,
            ),
            MatchPhase.MID: PhaseConfig(
                phase=MatchPhase.MID,
                expected_creeps=10,
                expected_players=5,
                creep_channel_weight=0.5,
                player_channel_weight=0.5,
            ),
            MatchPhase.LATE: PhaseConfig(
                phase=MatchPhase.LATE,
                expected_creeps=10,
                expected_players=5,
                creep_channel_weight=0.7,
                player_channel_weight=0.3,
            ),
        }
        classify = build_phase_classifier(MATCH_DURATION, phase_configs=custom)
        assert classify(0).expected_creeps == 10
        assert classify(0).creep_channel_weight == 0.3
