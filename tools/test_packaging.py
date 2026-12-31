"""Exercise package staging without invoking native tools or installing software."""
import importlib.util
import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import call, patch

# Avoid shadowing the Python packaging library.
script = Path(__file__).resolve().parents[1] / "packaging" / "package.py"
spec = importlib.util.spec_from_file_location("taleaxis_package", script)
pkg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pkg)


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="taleaxis test ")))
        self.dist = self.work / "dist"
        self.dist.mkdir()
        self.enterContext(patch.object(pkg, "DIST", self.dist))
        self.run_process = self.enterContext(patch.object(pkg.subprocess, "run"))

    def test_packager_matches_client_manifest(self):
        manifest = tomllib.loads((pkg.ROOT / "crates/client/Cargo.toml").read_text(encoding="utf-8"))
        config = json.loads((pkg.ROOT / "packaging/packager.json").read_text(encoding="utf-8"))
        self.assertEqual(config["productName"], "TaleAxis Tabletop")
        self.assertEqual(config["publisher"], "TaleAxis")
        self.assertEqual(config["name"], manifest["package"]["name"])
        self.assertEqual(pkg.NAME, "taleaxis")
        self.assertIn(pkg.NAME, [target["name"] for target in manifest["bin"]])

    def test_supported_targets(self):
        for system, arch, expected in [
            ("darwin", "arm64", ("macos-arm64", "app")),
            ("darwin", "x86_64", ("macos-x64", "app")),
            ("win32", "AMD64", ("windows-x64", "nsis")),
        ]:
            with self.subTest(arch=arch), patch.object(pkg.sys, "platform", system), \
                    patch.object(pkg.platform, "machine", return_value=arch):
                self.assertEqual(pkg.target(), expected)
        with patch.object(pkg.sys, "platform", "linux"), self.assertRaises(SystemExit):
            pkg.target()

    def test_standalone_config_and_unique_output(self):
        for fmt, filename in [("app", "TaleAxis Tabletop.app"), ("nsis", "taleaxis-setup.exe")]:
            work = self.work / fmt
            work.mkdir()
            expected = work / "out" / filename
            self.run_process.side_effect = lambda *args, **kwargs: expected.touch()
            self.assertEqual(pkg.bundle(work, fmt, "1.2.3"), expected)
            path = work / "packager.json"
            self.run_process.assert_called_with(
                ["cargo", "packager", "--config", str(path)], check=True, cwd=pkg.ROOT
            )
            config = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(config["name"], "taleaxis-client")
            self.assertEqual(config["version"], "1.2.3")
            self.assertEqual(config["formats"], [fmt])
            self.assertEqual(config["binaries"], [{"main": True, "path": pkg.NAME}])
            self.assertEqual(Path(config["binariesDir"]), work)
            self.assertEqual(Path(config["outDir"]), expected.parent)

        self.run_process.side_effect = None
        with self.assertRaisesRegex(RuntimeError, "Expected one"):
            pkg.bundle(self.work, "app", "1.2.3")

    def test_windows_portable_smoke_and_no_local_install(self):
        installer = self.work / "installer.exe"
        installer.touch()
        binary = self.work / "client.exe"
        binary.write_bytes(b"test client")
        with patch.dict(os.environ, GITHUB_ACTIONS="true", RUNNER_ENVIRONMENT="self-hosted"):
            pkg.windows(self.work, installer, binary, "taleaxis", signed=False)
        extracted = self.work / "portable" / binary.name
        self.assertEqual(extracted.read_bytes(), binary.read_bytes())
        self.run_process.assert_called_once_with(
            [str(extracted), "--smoke-test"], check=True, timeout=45, cwd=extracted.parent
        )
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()), ["taleaxis-portable.zip", "taleaxis-setup.exe"])

    def test_nsis_cleanup_even_after_failed_smoke(self):
        installed = self.work / "installed"
        installed.mkdir()
        uninstaller = installed / "uninstall.exe"
        uninstaller.touch()
        installer = self.work / "setup.exe"
        with patch.object(pkg, "smoke", side_effect=RuntimeError("failed")) as smoke, \
                self.assertRaisesRegex(RuntimeError, "failed"):
            pkg.smoke_nsis(installer, installed, "client.exe")
        smoke.assert_called_once_with(installed / "client.exe")
        self.assertEqual(self.run_process.call_args_list, [
            call(f'"{installer}" /S /NS /D={installed}', check=True, timeout=120),
            call(f'"{uninstaller}" /S _?={installed}', check=True, timeout=120),
        ])

    def test_bad_mounted_app_detaches_and_is_not_exported(self):
        app = self.work / "TaleAxis Tabletop.app"
        app.mkdir()
        mount = self.work / "mounted"
        with patch.object(Path, "symlink_to"), \
                patch.object(pkg, "smoke", side_effect=RuntimeError("failed")) as smoke, \
                self.assertRaisesRegex(RuntimeError, "failed"):
            pkg.macos(self.work, app, "taleaxis", signed=False)
        smoke.assert_called_once_with(mount / app.name / "Contents" / "MacOS" / pkg.NAME)
        self.run_process.assert_called_with(["hdiutil", "detach", str(mount)], check=True)
        self.assertFalse(any(self.dist.iterdir()))
