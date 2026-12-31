#![cfg(feature = "desktop")]

use std::io;
use std::path::Path;
use std::process::{Command, Output, Stdio};
use std::thread;
use std::time::{Duration, Instant};

fn smoke_test(path: &Path) -> io::Result<Output> {
    let mut child = Command::new(env!("CARGO_BIN_EXE_taleaxis"))
        .arg("--smoke-test")
        .arg(path)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;

    // A regression in argument handling must not leave a window running in CI.
    let deadline = Instant::now() + Duration::from_secs(15);
    while child.try_wait()?.is_none() {
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                format!("--smoke-test did not exit for {}", path.display()),
            ));
        }
        thread::sleep(Duration::from_millis(20));
    }
    child.wait_with_output()
}

#[test]
fn uses_external_manifest_even_when_its_path_contains_spaces() {
    let path =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/long round/system.json");
    let output = smoke_test(&path).expect("run the client with an external manifest");
    assert!(output.status.success(), "{output:?}");
    assert_eq!(
        output.stdout,
        "Длинный раунд (long-round, v7) · 12 с\n".as_bytes()
    );
}

#[test]
fn invalid_file_fails_instead_of_loading_the_builtin_system() {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("Cargo.toml");
    let output = smoke_test(&path).expect("run the client with an invalid manifest");
    assert!(!output.status.success(), "{output:?}");
    assert!(output.stdout.is_empty(), "{output:?}");
    assert!(!output.stderr.is_empty(), "{output:?}");
}
