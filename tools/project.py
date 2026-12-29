"""Small cross-platform checks shared by just and GitHub Actions."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "Cargo.toml"
BOOK = ROOT / "target" / "manual"
# Production dependencies only. The core cannot acquire a platform dependency
# by renaming a package, putting it behind a target or using a build script.
LAYERS = {"sw-core": set(), "sw-rules": {"sw-core"}}


def read_toml(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def check_layer(manifest, workspace):
    name = manifest["package"]["name"]
    if name not in LAYERS:
        return
    for group in (manifest, *manifest.get("target", {}).values()):
        for kind in ("dependencies", "build-dependencies"):
            for alias, spec in group.get(kind, {}).items():
                if isinstance(spec, dict) and spec.get("workspace"):
                    spec = workspace["dependencies"][alias]
                package = spec.get("package", alias) if isinstance(spec, dict) else alias
                if package not in LAYERS[name]:
                    raise ValueError(f"{name}: forbidden {kind} entry: {package}")


def validate():
    workspace = read_toml(MANIFEST)["workspace"]
    names = set()
    for member in workspace["members"]:
        manifest = read_toml(ROOT / member / "Cargo.toml")
        check_layer(manifest, workspace)
        names.add(manifest["package"]["name"])
    if not set(LAYERS).issubset(names):
        raise ValueError("A protected crate is missing from the workspace")
    for path in (ROOT / "docs").rglob("*.md"):
        for href in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if "://" in href or href.startswith("#"):
                continue
            dest = (path.parent / href.split("#")[0]).resolve()
            if not dest.is_relative_to(ROOT / "docs") or not dest.is_file():
                raise ValueError(f"{path.name}: broken internal link {href}")
    print("Workspace layers and documentation links OK")


def prepare():
    lock = ROOT / "Cargo.lock"
    if not lock.exists():
        subprocess.run(["cargo", "generate-lockfile"], cwd=ROOT, check=True)
        print("First bootstrap: include Cargo.lock in the initial PR.")
    subprocess.run(["cargo", "metadata", "--locked", "--format-version", "1", "--no-deps"],
                   cwd=ROOT, stdout=subprocess.DEVNULL, check=True)


def build_docs():
    validate()
    # The plugin installs its vendored JS into a disposable book, never into docs/.
    shutil.copytree(ROOT / "docs", BOOK / "src", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "book.toml", BOOK / "book.toml")
    subprocess.run(["mdbook-mermaid", "install", "."], cwd=BOOK, check=True)
    subprocess.run(["mdbook", "build"], cwd=BOOK, check=True)


if __name__ == "__main__":
    commands = {"validate": validate, "prepare": prepare, "docs": build_docs}
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()
