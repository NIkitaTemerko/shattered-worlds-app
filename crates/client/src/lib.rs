//! Headless startup checks for the TaleAxis desktop client.

use std::path::Path;
use taleaxis_core::WorldTime;
use taleaxis_system::System as GameSystem;

/// Validate a system file or the built-in example and advance a single round.
pub fn self_check(path: Option<&Path>) -> Result<String, Box<dyn std::error::Error>> {
    let manifest = match path {
        Some(path) => {
            std::fs::read_to_string(path).map_err(|error| format!("{}: {error}", path.display()))?
        }
        None => include_str!("../../../tests/fixtures/short-round/system.json").to_owned(),
    };
    let system = GameSystem::from_json(&manifest)?;
    let start = WorldTime::default();
    let seconds = system.round.seconds.get();
    let now = system
        .round
        .after_rounds(start, 1)
        .ok_or("round overflow")?;
    if start.seconds_until(now) != seconds {
        return Err("unexpected round duration".into());
    }
    Ok(format!(
        "{} ({}, v{}) · {seconds} с",
        system.name, system.id, system.revision
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn headless_start_succeeds() {
        assert_eq!(
            self_check(None).unwrap(),
            "Короткий раунд (short-round, v1) · 6 с"
        );
    }

    #[test]
    fn explicit_path_never_falls_back_to_the_fixture() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        self_check(Some(
            &root.join("../../tests/fixtures/short-round/system.json"),
        ))
        .unwrap();
        assert!(self_check(Some(&root.join("Cargo.toml"))).is_err());
        assert!(self_check(Some(&root.join("missing/system.json"))).is_err());
    }
}
