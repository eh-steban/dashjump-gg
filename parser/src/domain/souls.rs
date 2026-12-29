use std::collections::HashMap;

use serde::Serialize;

/// Souls balance for all players at one match second.
///
/// Index into `SoulsData::networth` or `SoulsData::spendable` with a match-relative second
/// (0 = match start). Both timelines are parallel-indexed and share the same length.
#[derive(Debug, Clone, Serialize)]
pub struct SoulsSnapshot {
    /// player_slot (string) -> balance at this second (carry-forward from last known value)
    pub balances: HashMap<u32, i32>,
}

/// A hero kill event recorded during the match.
///
/// Fields map directly from `CCitadelUserMsgHeroKilled` (proto ID 319).
/// `match_sec` is a parser-derived match-relative second (not from the proto).
/// Bounty value is NOT included -- it is derived work deferred to a later initiative.
#[derive(Debug, Clone, Serialize)]
pub struct KillBountyEvent {
    /// Match-relative second when the kill occurred
    pub match_sec: u32,
    /// `entindex_victim` from proto
    pub victim_entindex: i32,
    /// `entindex_inflictor` from proto
    pub inflictor_entindex: i32,
    /// `entindex_attacker` from proto
    pub attacker_entindex: i32,
    /// `entindex_assisters` (repeated field) from proto; empty list if no assisters
    pub assister_entindexes: Vec<i32>,
    /// `entindex_scorer` from proto; raw entity index, not resolved to player slot
    pub scorer_entindex: i32,
    /// `respawn_reason` from proto
    pub respawn_reason: i32,
    /// `victim_team_number` from proto
    pub victim_team_number: i32,
}

/// All souls data collected from a single replay.
#[derive(Debug, Clone, Serialize)]
pub struct SoulsData {
    /// Per-second networth snapshots. Index i = match second i (0 = match start).
    /// Balance = CCitadelPlayerController.m_PlayerDataGlobal.m_iGoldNetWorth (H-NW-1).
    pub networth: Vec<SoulsSnapshot>,
    /// Per-second spendable balance snapshots. Parallel-indexed to `networth` -- same length,
    /// same seconds. Balance = CCitadelPlayerPawn.m_nCurrencies base key (H-NW-2b).
    pub spendable: Vec<SoulsSnapshot>,
    /// Hero kill events in match-time order.
    pub kill_events: Vec<KillBountyEvent>,
}
