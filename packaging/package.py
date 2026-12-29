"""Build one native installer. Never publish or upload from this process."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
NAME = "shattered-worlds"


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def version():
    with (ROOT / "Cargo.toml").open("rb") as f:
        return tomllib.load(f)["workspace"]["package"]["version"]


def target():
    arch = {"x86_64": "x64", "amd64": "x64", "arm64": "arm64"}.get(platform.machine().lower())
    if sys.platform == "darwin" and arch in ("x64", "arm64"):
        return f"macos-{arch}", "app"
    if sys.platform == "win32" and arch == "x64":
        return "windows-x64", "nsis"
    raise SystemExit("Native packaging requires macOS (arm64/x64) or Windows (x64)")


def smoke(binary):
    run(binary, "--smoke-test", cwd=binary.parent, timeout=45)


def macos(work, app, prefix, signed):
    identity = os.environ["MAC_SIGN_IDENTITY"] if signed else "-"
    flags = ["--options", "runtime", "--timestamp"] if signed else []
    run("codesign", "--force", "--sign", identity, *flags, app)
    run("codesign", "--verify", "--strict", "--deep", app)
    contents = work / "image"
    contents.mkdir()
    shutil.move(app, contents / app.name)
    (contents / "Applications").symlink_to("/Applications")
    image = DIST / f"{prefix}.dmg"
    run("hdiutil", "create", "-ov", "-format", "UDZO", "-volname", "Shattered Worlds",
        "-srcfolder", contents, image)
    if signed:
        run("codesign", "--sign", identity, "--timestamp", image)
        run("xcrun", "notarytool", "submit", image, "--keychain-profile", "sw-notary", "--wait")
        run("xcrun", "stapler", "staple", image)
        run("xcrun", "stapler", "validate", image)
    run("hdiutil", "verify", image)
    mount = work / "mounted"
    mount.mkdir()
    run("hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mount, image)
    try:
        smoke(mount / app.name / "Contents" / "MacOS" / NAME)
    finally:
        run("hdiutil", "detach", mount)


def sign_windows(path):
    signer = os.environ["WIN_SIGNTOOL"]
    run(signer, "sign", "/sha1", os.environ["WIN_CERT_THUMBPRINT"], "/fd", "SHA256",
        "/tr", "http://timestamp.digicert.com", "/td", "SHA256", path)
    run(signer, "verify", "/pa", path)


def windows(work, installer, binary, prefix, signed):
    if signed:
        sign_windows(installer)
    dest = DIST / f"{prefix}-setup.exe"
    shutil.copy2(installer, dest)
    with zipfile.ZipFile(DIST / f"{prefix}-portable.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(binary, binary.name)
    # NSIS silent installation is restricted to ephemeral CI runners.
    if os.getenv("GITHUB_ACTIONS") == "true":
        installed = work / "installed"
        try:
            run(dest, "/S", f"/D={installed}", timeout=120)
            smoke(installed / binary.name)
        finally:
            uninstaller = installed / "uninstall.exe"
            if uninstaller.exists():
                run(uninstaller, "/S", timeout=120)


def package():
    suffix, fmt = target()
    signed = os.getenv("SW_SIGN") == "true"
    prefix = f"ShatteredWorlds-{version()}-{suffix}"
    run("cargo", "build", "--locked", "--release", "-p", "sw-client", cwd=ROOT)
    binary_name = NAME + (".exe" if fmt == "nsis" else "")
    binary_path = ROOT / os.environ.get("CARGO_TARGET_DIR", "target") / "release" / binary_name
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sw-package-") as directory:
        work = Path(directory)
        binary = work / binary_name
        shutil.copy2(binary_path, binary)
        if signed and fmt == "nsis":
            sign_windows(binary)
        smoke(binary)
        config = json.loads((ROOT / "packaging/packager.json").read_text(encoding="utf-8"))
        out = work / "out"
        out.mkdir()
        config.update(version=version(), binariesDir=str(work), outDir=str(out), formats=[fmt])
        (work / "packager.json").write_text(json.dumps(config), encoding="utf-8")
        run("cargo", "packager", "--release", cwd=work)
        pattern = "*.app" if fmt == "app" else "*.exe"
        files = list(out.glob(pattern))
        if len(files) != 1:
            raise RuntimeError(f"Expected one {pattern} under {out}, got {files}")
        if fmt == "app":
            macos(work, files[0], prefix, signed)
        else:
            windows(work, files[0], binary, prefix, signed)


if __name__ == "__main__":
    package()
