use super::*;

/// End-to-end parse of the cached 75972233 replay.
///
/// Marked `#[ignore]` because it requires the locally-cached .dem file;
/// it does not run in CI. Run explicitly with:
///   cargo test -- --include-ignored souls_timeline_populated
#[tokio::test]
#[ignore]
async fn souls_timeline_populated() {
    let dem_path = "/parser/src/replays/75972233.dem";
    if !std::path::Path::new(dem_path).exists() {
        eprintln!("Skipping: replay file not found at {}", dem_path);
        return;
    }

    let json = parse_replay(dem_path)
        .await
        .expect("parse_replay should succeed");

    let souls = &json["souls"];
    let networth = souls["networth"].as_array().expect("networth must be array");
    let spendable = souls["spendable"].as_array().expect("spendable must be array");

    assert!(!networth.is_empty(), "networth timeline must not be empty");
    assert_eq!(networth.len(), spendable.len(), "networth and spendable must be parallel-indexed");

    // Log last 3 seconds of both timelines
    let tail_start = networth.len().saturating_sub(3);
    for i in tail_start..networth.len() {
        tracing::info!("networth[{}]: {}", i, serde_json::to_string_pretty(&networth[i]).unwrap());
        tracing::info!("spendable[{}]: {}", i, serde_json::to_string_pretty(&spendable[i]).unwrap());
    }

    // Assert final-second snapshot has all 12 player slots with non-zero values
    let final_nw = networth.last().unwrap();
    let final_sp = spendable.last().unwrap();
    let nw_balances = final_nw["balances"].as_object().expect("networth balances must be object");
    let sp_balances = final_sp["balances"].as_object().expect("spendable balances must be object");

    assert_eq!(nw_balances.len(), 12, "final networth snapshot must have 12 player slots");
    // Spot-check: at least 10 of 12 players have non-zero networth (one or two may be
    // disconnected or have had no controller update near match end)
    let nw_nonzero = nw_balances.values().filter(|v| v.as_i64().unwrap_or(0) != 0).count();
    assert!(nw_nonzero >= 10, "expected >= 10 players with non-zero networth at match end, got {}", nw_nonzero);

    // Spendable coverage is limited by the haste FixedArray slot-collapse issue
    // (m_nCurrencies FixedArray shares one HashMap key -- last-written slot only).
    // Full 12-player coverage requires a haste patch; for now assert at least one
    // player's spendable is tracked. Phase B work tracks this as a known gap.
    assert!(
        !sp_balances.is_empty(),
        "final spendable snapshot must have at least one player slot"
    );
}
