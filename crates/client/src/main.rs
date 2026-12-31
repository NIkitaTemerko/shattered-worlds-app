#![cfg_attr(all(windows, not(debug_assertions)), windows_subsystem = "windows")]

use std::path::Path;

use bevy::prelude::*;
use taleaxis_client::self_check;

const SMOKE_TEST_FLAG: &str = "--smoke-test";

fn main() -> AppExit {
    let mut args = std::env::args_os().skip(1);
    if args.next().is_some_and(|arg| arg == SMOKE_TEST_FLAG) {
        return match self_check(args.next().as_deref().map(Path::new)) {
            Ok(summary) => {
                println!("{summary}");
                AppExit::Success
            }
            Err(error) => {
                eprintln!("{error}");
                AppExit::error()
            }
        };
    }

    App::new()
        .insert_resource(ClearColor(Color::srgb(0.045, 0.065, 0.105)))
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: format!("TaleAxis Tabletop · {}", env!("CARGO_PKG_VERSION")),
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
