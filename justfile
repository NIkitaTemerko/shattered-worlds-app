set windows-shell := ["powershell.exe", "-NoProfile", "-Command"]

default:
    @just --list

# Rust is selected by rustup, other tools are installed from mise.toml.
setup:
    rustup show active-toolchain
    mise install
    python3 tools/project.py prepare
    cargo fetch --locked

dev:
    cargo run --locked -p sw-client

lint:
    cargo fmt --all -- --check
    cargo clippy --workspace --all-targets --locked -- -D warnings
    cargo fallow boundaries --fail-on-issues
    cargo fallow deps --fail-on-issues
    cargo fallow files --fail-on-issues
    cargo fallow complexity --fail-on-issues
    cargo fallow dupes --threshold 3
    cargo fallow visibility
    cargo deny check
    typos
    actionlint
    zizmor --offline --min-severity high .github/workflows

test:
    cargo nextest run --locked --workspace
    cargo test --locked --workspace --doc
    cargo run --locked -p sw-client -- --smoke-test

coverage:
    cargo llvm-cov --locked -p sw-core --fail-under-lines 90
    cargo llvm-cov --locked -p sw-rules --fail-under-lines 95

bench:
    cargo bench --locked -p sw-rules --bench turns

mutants:
    cargo fallow mutants --package sw-core --locked
    cargo fallow mutants --package sw-rules --locked

docs:
    python3 tools/project.py docs
    cargo doc --locked --no-deps --workspace

validate:
    python3 tools/project.py validate
    python3 -m unittest discover -s tools -p "test_*.py"

check: validate lint test coverage docs

package:
    python3 packaging/package.py
