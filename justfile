set windows-shell := ["powershell.exe", "-NoProfile", "-Command"]

python := if os() == "windows" { "python" } else { "python3" }

deny_mode := if env("CARGO_NET_OFFLINE", "false") == "true" { "--frozen" } else { "--locked" }

default:
    @just --list

# Rust is selected by rustup, other tools are installed from mise.toml.
setup:
    rustup show active-toolchain
    mise install
    cargo fetch --locked

dev:
    cargo run --locked -p taleaxis-client

hooks:
    sh .githooks/install.sh

test-hooks:
    sh .githooks/test.sh

pre-commit: validate lint-code
    cargo deny --frozen -L error check --hide-inclusion-graph

lint: lint-code
    cargo deny {{deny_mode}} check --hide-inclusion-graph

lint-code:
    cargo fmt --all -- --check
    cargo clippy --workspace --all-targets --locked -- -D warnings
    cargo fallow check --locked --fail-on-issues
    typos
    actionlint
    zizmor --offline --min-severity high .

test:
    cargo nextest run --locked --workspace
    cargo test --locked --workspace --doc
    cargo run --locked -p taleaxis-client -- --smoke-test

coverage:
    cargo llvm-cov clean --workspace
    cargo llvm-cov --locked -p taleaxis-client --no-default-features --lib --fail-under-lines 90

docs:
    {{python}} tools/project.py docs
    cargo doc --locked --no-deps --workspace

validate:
    {{python}} tools/project.py validate
    {{python}} -m unittest discover -s tools -p "test_*.py"

check: test-hooks validate lint test coverage docs

package:
    {{python}} packaging/package.py
