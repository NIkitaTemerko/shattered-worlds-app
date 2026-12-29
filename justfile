set windows-shell := ["powershell.exe", "-NoProfile", "-Command"]

python := if os() == "windows" { "python" } else { "python3" }

default:
    @just --list

# Rust is selected by rustup, other tools are installed from mise.toml.
setup:
    rustup show active-toolchain
    mise install
    cargo fetch --locked

dev:
    cargo run --locked -p sw-client

lint:
    cargo fmt --all -- --check
    cargo clippy --workspace --all-targets --locked -- -D warnings
    cargo fallow check --locked --fail-on-issues
    cargo deny --locked check --hide-inclusion-graph
    typos
    actionlint
    zizmor --offline --min-severity high .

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
    {{python}} tools/project.py docs
    cargo doc --locked --no-deps --workspace

validate:
    {{python}} tools/project.py validate
    {{python}} -m unittest discover -s tools -p "test_*.py"

check: validate lint test coverage docs

package:
    {{python}} packaging/package.py
