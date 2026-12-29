use super::*;

fn make_tracker() -> SoulsTracker {
    SoulsTracker::new()
}

// -------------------------------------------------------------------------
// Networth carry-forward: player with no update this second keeps last balance
// -------------------------------------------------------------------------
#[test]
fn test_networth_carry_forward() {
    let mut tracker = make_tracker();

    // Player slot 0 gets a networth update at sec 0
    tracker.handle_networth_update(1, 0, 1000);
    tracker.build_snapshot(0);

    // Sec 1: player 0 gets no update, player 1 appears
    tracker.handle_networth_update(2, 1, 500);
    tracker.build_snapshot(1);

    let output = tracker.get_output();
    assert_eq!(output.networth.len(), 2);

    // Sec 0: only player 0 was present
    let sec0 = &output.networth[0];
    assert_eq!(sec0.balances.get(&0), Some(&1000));
    assert_eq!(sec0.balances.get(&1), None);

    // Sec 1: player 0 still has 1000 (carry-forward), player 1 has 500
    let sec1 = &output.networth[1];
    assert_eq!(sec1.balances.get(&0), Some(&1000));
    assert_eq!(sec1.balances.get(&1), Some(&500));
}

// -------------------------------------------------------------------------
// Both timelines update and carry forward independently for 2 players over 3 seconds
// -------------------------------------------------------------------------
#[test]
fn test_both_timelines_carry_forward_independently() {
    let mut tracker = make_tracker();

    // Sec 0: register pawn->slot mappings and set initial balances
    tracker.register_pawn_slot(10, 0); // pawn 10 -> slot 0
    tracker.register_pawn_slot(11, 1); // pawn 11 -> slot 1

    tracker.handle_networth_update(1, 0, 1000);
    tracker.handle_networth_update(2, 1, 2000);
    tracker.handle_spendable_update(10, 800);
    tracker.handle_spendable_update(11, 1600);
    tracker.build_snapshot(0);

    // Sec 1: only player 0 networth updates; only player 1 spendable updates
    tracker.handle_networth_update(1, 0, 1100);
    tracker.handle_spendable_update(11, 1700);
    tracker.build_snapshot(1);

    // Sec 2: only player 1 networth updates; only player 0 spendable updates
    tracker.handle_networth_update(2, 1, 2200);
    tracker.handle_spendable_update(10, 900);
    tracker.build_snapshot(2);

    let output = tracker.get_output();
    assert_eq!(output.networth.len(), 3, "networth must have 3 seconds");
    assert_eq!(output.spendable.len(), 3, "spendable must have 3 seconds");

    // Networth at sec 0
    assert_eq!(output.networth[0].balances[&0], 1000);
    assert_eq!(output.networth[0].balances[&1], 2000);

    // Networth at sec 1: player 0 updated, player 1 carries forward
    assert_eq!(output.networth[1].balances[&0], 1100);
    assert_eq!(output.networth[1].balances[&1], 2000); // carry-forward

    // Networth at sec 2: player 1 updated, player 0 carries forward
    assert_eq!(output.networth[2].balances[&0], 1100); // carry-forward
    assert_eq!(output.networth[2].balances[&1], 2200);

    // Spendable at sec 0
    assert_eq!(output.spendable[0].balances[&0], 800);
    assert_eq!(output.spendable[0].balances[&1], 1600);

    // Spendable at sec 1: player 1 updated, player 0 carries forward
    assert_eq!(output.spendable[1].balances[&0], 800); // carry-forward
    assert_eq!(output.spendable[1].balances[&1], 1700);

    // Spendable at sec 2: player 0 updated, player 1 carries forward
    assert_eq!(output.spendable[2].balances[&0], 900);
    assert_eq!(output.spendable[2].balances[&1], 1700); // carry-forward
}

// -------------------------------------------------------------------------
// Networth-only: spendable has no entries for a player who never fires a pawn update
// -------------------------------------------------------------------------
#[test]
fn test_networth_only_spendable_absent() {
    let mut tracker = make_tracker();

    // Only networth updates; no pawn-slot registration, no spendable updates
    tracker.handle_networth_update(1, 0, 1000);
    tracker.build_snapshot(0);
    tracker.build_snapshot(1);

    let output = tracker.get_output();
    assert_eq!(output.networth.len(), 2);
    assert_eq!(output.spendable.len(), 2);

    // Networth has the value
    assert_eq!(output.networth[0].balances.get(&0), Some(&1000));
    assert_eq!(output.networth[1].balances.get(&0), Some(&1000)); // carry-forward

    // Spendable has no entry for this player -- missing values are absent, not zero-padded
    assert_eq!(output.spendable[0].balances.get(&0), None);
    assert_eq!(output.spendable[1].balances.get(&0), None);
}

// -------------------------------------------------------------------------
// Spendable update silently skipped when no pawn->slot mapping exists
// -------------------------------------------------------------------------
#[test]
fn test_spendable_skip_when_no_slot_mapping() {
    let mut tracker = make_tracker();

    // No register_pawn_slot call -- pawn index 99 has no slot mapping
    tracker.handle_spendable_update(99, 5000);
    tracker.build_snapshot(0);

    let output = tracker.get_output();
    assert!(
        output.spendable[0].balances.is_empty(),
        "spendable snapshot should be empty when no slot mapping exists"
    );
}

// -------------------------------------------------------------------------
// Snapshot alignment: networth snapshot at second N contains all players seen so far
// -------------------------------------------------------------------------
#[test]
fn test_snapshot_contains_all_players() {
    let mut tracker = make_tracker();

    for slot in 0u32..12 {
        tracker.handle_networth_update(slot as i32 + 1, slot, (slot as i32 + 1) * 100);
    }
    tracker.build_snapshot(0);

    let output = tracker.get_output();
    let sec0 = &output.networth[0];
    assert_eq!(sec0.balances.len(), 12);

    for slot in 0u32..12 {
        assert_eq!(
            sec0.balances.get(&slot),
            Some(&((slot as i32 + 1) * 100)),
            "slot {} missing or wrong balance",
            slot
        );
    }
}

// -------------------------------------------------------------------------
// Kill event recorded correctly with all fields
// -------------------------------------------------------------------------
#[test]
fn test_kill_event_recorded() {
    let mut tracker = make_tracker();

    tracker.handle_hero_killed(KillBountyEvent {
        match_sec: 120,
        victim_entindex: 7,
        inflictor_entindex: 99,
        attacker_entindex: 5,
        assister_entindexes: vec![3, 4],
        scorer_entindex: 5,
        respawn_reason: 1,
        victim_team_number: 2,
    });
    tracker.handle_hero_killed(KillBountyEvent {
        match_sec: 200,
        victim_entindex: 2,
        inflictor_entindex: 88,
        attacker_entindex: 3,
        assister_entindexes: vec![],
        scorer_entindex: 3,
        respawn_reason: 0,
        victim_team_number: 3,
    });

    let output = tracker.get_output();
    assert_eq!(output.kill_events.len(), 2);

    let ev0 = &output.kill_events[0];
    assert_eq!(ev0.match_sec, 120);
    assert_eq!(ev0.victim_entindex, 7);
    assert_eq!(ev0.inflictor_entindex, 99);
    assert_eq!(ev0.attacker_entindex, 5);
    assert_eq!(ev0.assister_entindexes, vec![3, 4]);
    assert_eq!(ev0.scorer_entindex, 5);
    assert_eq!(ev0.respawn_reason, 1);
    assert_eq!(ev0.victim_team_number, 2);

    let ev1 = &output.kill_events[1];
    assert_eq!(ev1.match_sec, 200);
    assert_eq!(ev1.victim_entindex, 2);
    assert_eq!(ev1.assister_entindexes, Vec::<i32>::new());
    assert_eq!(ev1.scorer_entindex, 3);
    assert_eq!(ev1.respawn_reason, 0);
    assert_eq!(ev1.victim_team_number, 3);
}

// -------------------------------------------------------------------------
// Empty match: get_output() returns empty timelines and events
// -------------------------------------------------------------------------
#[test]
fn test_empty_match() {
    let tracker = make_tracker();
    let output = tracker.get_output();
    assert!(output.networth.is_empty());
    assert!(output.spendable.is_empty());
    assert!(output.kill_events.is_empty());
}

// -------------------------------------------------------------------------
// Balance update replaces previous value for the same entity
// -------------------------------------------------------------------------
#[test]
fn test_networth_update_replaces_previous() {
    let mut tracker = make_tracker();

    tracker.handle_networth_update(1, 0, 500);
    tracker.build_snapshot(0);

    tracker.handle_networth_update(1, 0, 750);
    tracker.build_snapshot(1);

    let output = tracker.get_output();
    assert_eq!(output.networth[0].balances.get(&0), Some(&500));
    assert_eq!(output.networth[1].balances.get(&0), Some(&750));
}

// -------------------------------------------------------------------------
// Spendable balance update replaces previous value for the same pawn
// -------------------------------------------------------------------------
#[test]
fn test_spendable_update_replaces_previous() {
    let mut tracker = make_tracker();

    tracker.register_pawn_slot(10, 0);
    tracker.handle_spendable_update(10, 300);
    tracker.build_snapshot(0);

    tracker.handle_spendable_update(10, 450);
    tracker.build_snapshot(1);

    let output = tracker.get_output();
    assert_eq!(output.spendable[0].balances.get(&0), Some(&300));
    assert_eq!(output.spendable[1].balances.get(&0), Some(&450));
}

// -------------------------------------------------------------------------
// Both timelines have equal length after mixed updates
// -------------------------------------------------------------------------
#[test]
fn test_timelines_equal_length() {
    let mut tracker = make_tracker();

    tracker.register_pawn_slot(10, 0);
    for sec in 0u32..5 {
        tracker.handle_networth_update(1, 0, 1000 + sec as i32 * 100);
        tracker.handle_spendable_update(10, 800 + sec as i32 * 50);
        tracker.build_snapshot(sec);
    }

    let output = tracker.get_output();
    assert_eq!(output.networth.len(), output.spendable.len());
    assert_eq!(output.networth.len(), 5);
}

// -------------------------------------------------------------------------
// register_pawn_slot rejects index 0 (Source 2 world entity) and negative indices
// -------------------------------------------------------------------------

/// Index 0 is the world entity in Source 2; registering it must be a no-op.
/// A subsequent spendable update for index 0 must not produce any snapshot data.
#[test]
fn test_register_pawn_slot_rejects_zero() {
    let mut tracker = make_tracker();

    tracker.register_pawn_slot(0, 0); // world entity -- must be rejected
    tracker.handle_spendable_update(0, 9999);
    tracker.build_snapshot(0);

    let output = tracker.get_output();
    assert!(
        output.spendable[0].balances.is_empty(),
        "pawn index 0 (world entity) must not produce a spendable entry"
    );
}

/// Negative pawn index (handle not yet set / pre-spawn) must also be a no-op.
/// A subsequent spendable update for that index must not produce any snapshot data.
#[test]
fn test_register_pawn_slot_rejects_negative() {
    let mut tracker = make_tracker();

    tracker.register_pawn_slot(-1, 1); // pre-spawn handle -- must be rejected
    tracker.handle_spendable_update(-1, 8888);
    tracker.build_snapshot(0);

    let output = tracker.get_output();
    assert!(
        output.spendable[0].balances.is_empty(),
        "negative pawn index (pre-spawn) must not produce a spendable entry"
    );
}

// -------------------------------------------------------------------------
// Pawn-before-controller ordering recovery
//
// handle_spendable_update with no prior register_pawn_slot is silently dropped.
// After the controller fires and registers the mapping, subsequent pawn updates
// flow through correctly and appear in the snapshot.
// -------------------------------------------------------------------------
#[test]
fn test_pawn_before_controller_ordering_recovery() {
    let mut tracker = make_tracker();

    // Pawn fires before controller has registered the mapping -- must be dropped silently
    tracker.handle_spendable_update(10, 500);

    // Controller now registers the pawn->slot mapping
    tracker.register_pawn_slot(10, 0);

    // Pawn fires again -- this one must be recorded
    tracker.handle_spendable_update(10, 600);

    tracker.build_snapshot(0);

    let output = tracker.get_output();
    let balances = &output.spendable[0].balances;
    assert_eq!(
        balances.get(&0),
        Some(&600),
        "slot 0 should have balance 600 from the post-registration update"
    );
    // The early 500 update (before registration) must not bleed through
    assert_ne!(
        balances.get(&0),
        Some(&500),
        "the pre-registration update (500) must not appear in the snapshot"
    );
}

// -------------------------------------------------------------------------
// Controller handle change: new pawn wins; stale pawn is evicted
//
// When register_pawn_slot is called for the same player_slot with a new pawn_index,
// the old pawn_index entry is cleared from both pawn_index_to_slot and current_spendable.
// This ensures the snapshot contains the slot exactly once with a deterministic value
// (the value reported by the new pawn).
// -------------------------------------------------------------------------
#[test]
fn test_controller_handle_change_new_pawn_wins() {
    let mut tracker = make_tracker();

    // Initial pawn registration and update
    tracker.register_pawn_slot(10, 0);
    tracker.handle_spendable_update(10, 400);

    // Controller switches to a new pawn (same slot, new entity index)
    tracker.register_pawn_slot(20, 0);

    // Both old and new pawn send updates. Only the new pawn (20) should contribute.
    tracker.handle_spendable_update(10, 111); // old pawn -- must be ignored (mapping cleared)
    tracker.handle_spendable_update(20, 700); // new pawn -- must be recorded

    tracker.build_snapshot(0);

    let output = tracker.get_output();
    let balances = &output.spendable[0].balances;

    // Slot 0 must appear exactly once
    assert_eq!(balances.len(), 1, "slot 0 must appear exactly once (no duplicate from stale pawn)");
    assert_eq!(
        balances.get(&0),
        Some(&700),
        "slot 0 must reflect new pawn's balance (700), not stale pawn's (111 or 400)"
    );
}

// -------------------------------------------------------------------------
// build_snapshot with a gap: both timelines carry forward across skipped seconds
// -------------------------------------------------------------------------
#[test]
fn test_build_snapshot_with_gap() {
    let mut tracker = make_tracker();

    tracker.register_pawn_slot(10, 0);
    tracker.handle_networth_update(1, 0, 1000);
    tracker.handle_spendable_update(10, 800);

    // Build second 0
    tracker.build_snapshot(0);

    // Jump directly to second 5 (skipping 1-4)
    tracker.build_snapshot(5);

    let output = tracker.get_output();

    // Both timelines must have exactly 6 entries (seconds 0-5)
    assert_eq!(output.networth.len(), 6, "networth must have 6 entries (seconds 0-5)");
    assert_eq!(output.spendable.len(), 6, "spendable must have 6 entries (seconds 0-5)");
    assert_eq!(
        output.networth.len(),
        output.spendable.len(),
        "networth and spendable must remain equal length after gap"
    );

    // All gap seconds (1-5) must carry forward the last-known value from second 0
    for sec in 1..=5 {
        assert_eq!(
            output.networth[sec].balances.get(&0),
            Some(&1000),
            "networth[{}] must carry forward 1000 from second 0",
            sec
        );
        assert_eq!(
            output.spendable[sec].balances.get(&0),
            Some(&800),
            "spendable[{}] must carry forward 800 from second 0",
            sec
        );
    }
}
