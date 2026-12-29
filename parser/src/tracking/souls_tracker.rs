use std::collections::HashMap;

use crate::domain::{KillBountyEvent, SoulsData, SoulsSnapshot};

/// Tracks per-player souls balances and hero kill events throughout a match.
///
/// Two parallel timelines are maintained:
/// - `networth`: CCitadelPlayerController.m_PlayerDataGlobal.m_iGoldNetWorth (H-NW-1)
/// - `spendable`: CCitadelPlayerPawn.m_nCurrencies base key (H-NW-2b)
///
/// Both timelines are carry-forward: a player's last-known balance is repeated for every
/// second until a new update arrives. This means no gaps in the output arrays.
///
/// Player-slot join for spendable: the controller update supplies `(pawn_entity_index,
/// player_slot)` via the `m_hPawn` handle. `handle_spendable_update` then looks up the
/// player_slot from `pawn_index_to_slot` when a pawn entity fires.
#[derive(Debug)]
pub struct SoulsTracker {
    /// entity_index -> (player_slot, balance) -- updated on every CCitadelPlayerController
    /// entity event (m_PlayerDataGlobal.m_iGoldNetWorth lives on the controller, not the pawn)
    current_networth: HashMap<i32, (u32, i32)>,
    /// pawn_entity_index -> player_slot -- populated from controller updates via m_hPawn handle
    pawn_index_to_slot: HashMap<i32, u32>,
    /// pawn_entity_index -> (player_slot, balance) -- updated on CCitadelPlayerPawn entity events
    current_spendable: HashMap<i32, (u32, i32)>,
    networth: Vec<SoulsSnapshot>,
    spendable: Vec<SoulsSnapshot>,
    kill_events: Vec<KillBountyEvent>,
}

impl SoulsTracker {
    pub fn new() -> Self {
        Self {
            current_networth: HashMap::new(),
            pawn_index_to_slot: HashMap::new(),
            current_spendable: HashMap::new(),
            networth: Vec::new(),
            spendable: Vec::new(),
            kill_events: Vec::new(),
        }
    }

    /// Update networth balance for a controller entity.
    ///
    /// Called from on_entity for CCitadelPlayerController updates.
    /// `m_PlayerDataGlobal.m_iGoldNetWorth` lives on the controller.
    pub fn handle_networth_update(&mut self, entity_index: i32, player_slot: u32, balance: i32) {
        self.current_networth.insert(entity_index, (player_slot, balance));
    }

    /// Register the pawn -> player_slot mapping from a controller entity update.
    ///
    /// Called from on_entity for CCitadelPlayerController updates whenever `m_hPawn` is
    /// available. This populates `pawn_index_to_slot` so subsequent pawn entity events
    /// can resolve back to a player_slot without re-reading the controller.
    ///
    /// Rejects `pawn_index <= 0`: negative means the handle is not yet set (pre-spawn),
    /// and index 0 is the world entity in Source 2 -- never a valid player pawn.
    ///
    /// When the same `player_slot` is re-registered with a new `pawn_index` (controller
    /// handle change mid-match), the stale `pawn_index_to_slot` entry for the old pawn index
    /// and its corresponding `current_spendable` entry are both cleared. This ensures the new
    /// pawn wins and no duplicate slot entries accumulate in snapshots.
    pub fn register_pawn_slot(&mut self, pawn_index: i32, player_slot: u32) {
        if pawn_index <= 0 {
            return;
        }

        // If this slot was previously mapped to a different pawn, clear the stale entries
        // so the new pawn is the sole source for this slot's spendable balance.
        let old_pawn: Option<i32> = self
            .pawn_index_to_slot
            .iter()
            .find(|(_, slot)| **slot == player_slot)
            .map(|(idx, _)| *idx)
            .filter(|&idx| idx != pawn_index);

        if let Some(old_idx) = old_pawn {
            self.pawn_index_to_slot.remove(&old_idx);
            self.current_spendable.remove(&old_idx);
        }

        self.pawn_index_to_slot.insert(pawn_index, player_slot);
    }

    /// Update spendable balance for a pawn entity.
    ///
    /// Called from on_entity for CCitadelPlayerPawn updates.
    /// `m_nCurrencies` base key (FixedArray slot-collapse -- last-written slot) lives on the pawn.
    /// If no player_slot mapping exists for `pawn_index` yet (pre-spawn), silently skips.
    pub fn handle_spendable_update(&mut self, pawn_index: i32, balance: i32) {
        if let Some(&player_slot) = self.pawn_index_to_slot.get(&pawn_index) {
            self.current_spendable.insert(pawn_index, (player_slot, balance));
        }
        // No slot mapping yet -- skip silently; mapping arrives on the next controller update
    }

    /// Emit one snapshot for `match_sec` into both timelines.
    ///
    /// Carries forward all current balances -- no reset per second. Called from on_tick_end
    /// once per match second alongside the existing boss/creep snapshot calls.
    pub fn build_snapshot(&mut self, match_sec: u32) {
        let needed_len = (match_sec + 1) as usize;

        // Fill any gap between the last snapshot and this second
        while self.networth.len() < needed_len.saturating_sub(1) {
            let nw = self.make_networth_map();
            let sp = self.make_spendable_map();
            self.networth.push(SoulsSnapshot { balances: nw });
            self.spendable.push(SoulsSnapshot { balances: sp });
        }

        let nw = self.make_networth_map();
        let sp = self.make_spendable_map();
        self.networth.push(SoulsSnapshot { balances: nw });
        self.spendable.push(SoulsSnapshot { balances: sp });
    }

    fn make_networth_map(&self) -> HashMap<u32, i32> {
        self.current_networth
            .values()
            .map(|&(slot, balance)| (slot, balance))
            .collect()
    }

    fn make_spendable_map(&self) -> HashMap<u32, i32> {
        self.current_spendable
            .values()
            .map(|&(slot, balance)| (slot, balance))
            .collect()
    }

    /// Record a hero kill event. Called from on_packet for KEUserMsgHeroKilled.
    ///
    /// Accepts a fully-constructed `KillBountyEvent` -- callers build the struct
    /// from proto fields before calling, keeping this method free of positional
    /// argument ambiguity.
    pub fn handle_hero_killed(&mut self, event: KillBountyEvent) {
        self.kill_events.push(event);
    }

    /// Return all collected data.
    pub fn get_output(&self) -> SoulsData {
        SoulsData {
            networth: self.networth.clone(),
            spendable: self.spendable.clone(),
            kill_events: self.kill_events.clone(),
        }
    }
}

#[cfg(test)]
mod tests;
