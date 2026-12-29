#![cfg_attr(all(windows, not(debug_assertions)), windows_subsystem = "windows")]

use bevy::prelude::*;
use sw_core::WorldTime;

fn main() -> AppExit {
    let mode = std::env::args_os().nth(1);
    if mode.is_some_and(|arg| arg == "--smoke-test") {
        return self_check();
    }

    App::new()
        .insert_resource(ClearColor(Color::srgb(0.045, 0.065, 0.105)))
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: format!("Осколки миров · {}", env!("CARGO_PKG_VERSION")),
                resolution: (1280, 720).into(),
                ..default()
            }),
            ..default()
        }))
        .add_systems(Startup, |mut commands: Commands| {
            commands.spawn(Camera2d);
        })
        .run()
}

// The installed executable must work without a checkout, network or display.
fn self_check() -> AppExit {
    let start = WorldTime::default();
    match sw_rules::after_rounds(start, 1) {
        Some(now) if start.seconds_until(now) == 12 => AppExit::Success,
        _ => AppExit::error(),
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn headless_start_succeeds() {
        assert_eq!(super::self_check(), bevy::app::AppExit::Success);
    }
}
