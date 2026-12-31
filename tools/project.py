"""Validate the Cargo workspace and build the developer handbook."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "target" / "manual" / "book"
CRATES_IO = "registry+https://github.com/rust-lang/crates.io-index"
ENGINE_SOURCE = "git+https://github.com/TaleAxis/rules-engine.git?rev="
REQUIRED_DIRECT = {"taleaxis-core", "taleaxis-system"}
ENGINE_CRATES = REQUIRED_DIRECT | {"taleaxis-rules"}


def check_layers(packages):
    # Cargo resolves workspace inheritance, renamed dependencies and target tables.
    if [pkg["name"] for pkg in packages] != ["taleaxis-client"]:
        raise ValueError("Only taleaxis-client belongs in the tabletop workspace")
    revisions = set()
    found = set()
    for dep in packages[0]["dependencies"]:
        name = dep["name"]
        source = dep.get("source") or ""
        if name in ENGINE_CRATES:
            revision = source.removeprefix(ENGINE_SOURCE)
            if not source.startswith(ENGINE_SOURCE) or not re.fullmatch("[a-f0-9]{40}", revision):
                raise ValueError(f"{name} must pin a full Git revision of the TaleAxis engine")
            revisions.add(revision)
            if dep["kind"] is None:
                found.add(name)
        elif source != CRATES_IO:
            raise ValueError(f"{name} must come from crates.io")
    if not REQUIRED_DIRECT.issubset(found):
        raise ValueError("The client requires taleaxis-core and taleaxis-system")
    if len(revisions) != 1:
        raise ValueError("All engine dependencies must use the same revision")
    return revisions.pop()


def check_locked_engine(packages, revision):
    # Cargo metadata --no-deps reports declarations but omits transitive crates
    # and the resolved source after a local [patch] override.
    expected = f"{ENGINE_SOURCE}{revision}#{revision}"
    for name in sorted(ENGINE_CRATES):
        sources = [pkg.get("source") for pkg in packages if pkg["name"] == name]
        if sources != [expected]:
            raise ValueError(f"Cargo.lock must contain exactly one {name} from {expected}")


def local_links(page, root):
    links = set()
    for href in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
        if "://" in href or href.startswith(("#", "mailto:")):
            continue
        dest = (page.parent / href.split("#")[0]).resolve()
        if not dest.is_relative_to(root) or not dest.is_file():
            raise ValueError(f"{page.name}: broken internal link {href}")
        links.add(dest)
    return links


def check_docs(root):
    root = root.resolve()
    docs = root / "docs"
    summary = docs / "SUMMARY.md"
    chapters = local_links(summary, docs)
    if not chapters:
        raise ValueError("docs/SUMMARY.md has no chapters")
    for page in docs.rglob("*.md"):
        if page == summary:
            continue
        if page not in chapters:
            raise ValueError(f"{page.relative_to(root)} is missing from SUMMARY.md")
        local_links(page, docs)
    for page in ("README.md", "AGENTS.md"):
        local_links(root / page, root)


def validate():
    if not (ROOT / "Cargo.lock").is_file():
        raise ValueError("Missing Cargo.lock. Restore the workspace lock file.")
    metadata = subprocess.check_output(
        ["cargo", "metadata", "--locked", "--format-version", "1", "--no-deps"], cwd=ROOT
    )
    revision = check_layers(json.loads(metadata)["packages"])
    with (ROOT / "Cargo.lock").open("rb") as lock:
        check_locked_engine(tomllib.load(lock)["package"], revision)
    check_docs(ROOT)
    print("Workspace layers and documentation links OK")


def build_docs():
    check_docs(ROOT)
    # Never modify sources or reuse removed chapters on the next build.
    with tempfile.TemporaryDirectory(prefix="taleaxis-manual-") as directory:
        book = Path(directory)
        shutil.copytree(ROOT / "docs", book / "src")
        shutil.copyfile(ROOT / "book.toml", book / "book.toml")
        subprocess.run(["mdbook-mermaid", "install", "."], cwd=book, check=True)
        subprocess.run(["mdbook", "build", "--dest-dir", str(BOOK)], cwd=book, check=True)


if __name__ == "__main__":
    commands = {"validate": validate, "docs": build_docs}
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()
