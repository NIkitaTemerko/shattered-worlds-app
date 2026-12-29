"""Validate the Cargo workspace and build the developer handbook."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "target" / "manual" / "book"
LAYERS = {"sw-core": set(), "sw-rules": {"sw-core"}}


def check_layers(packages):
    # Cargo resolves workspace inheritance, dependency aliases and target tables.
    # --no-deps still lists every declared dependency, including optional ones.
    by_name = {pkg["name"]: pkg for pkg in packages}
    for name, allowed in LAYERS.items():
        if name not in by_name:
            raise ValueError(f"Missing workspace package: {name}")
        for dep in by_name[name]["dependencies"]:
            if dep["kind"] == "dev":
                continue
            other = dep["name"]
            if other not in allowed:
                raise ValueError(f"{name}: forbidden dependency on {other}")
            # A registry package of the same name is not our local crate.
            path = dep.get("path")
            local = Path(by_name[other]["manifest_path"]).resolve().parent
            if not path or Path(path).resolve() != local:
                raise ValueError(f"{name}: {other} must be a workspace path dependency")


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
    check_layers(json.loads(metadata)["packages"])
    check_docs(ROOT)
    print("Workspace layers and documentation links OK")


def build_docs():
    check_docs(ROOT)
    # Never modify sources or reuse removed chapters on the next build.
    with tempfile.TemporaryDirectory(prefix="sw-manual-") as directory:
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
