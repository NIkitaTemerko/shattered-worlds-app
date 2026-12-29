"""Regression tests for the workspace and documentation checks."""
import tempfile
import unittest
from pathlib import Path

import project


class LayerTests(unittest.TestCase):
    def setUp(self):
        self.core = {"name": "sw-core", "manifest_path": "core/Cargo.toml", "dependencies": []}
        self.rules = {"name": "sw-rules", "dependencies": [
            {"name": "sw-core", "path": "core", "kind": None}
        ]}

    def test_dev_dependencies_are_allowed(self):
        self.core["dependencies"].append({"kind": "dev", "name": "proptest"})
        project.check_layers([self.core, self.rules])

    def test_renamed_platform_and_build_dependencies_are_checked(self):
        for kind in [None, "build"]:
            with self.subTest(kind=kind):
                self.core["dependencies"] = [
                    {"kind": kind, "name": "bevy", "rename": "ui", "target": "cfg(windows)"}
                ]
                with self.assertRaisesRegex(ValueError, "sw-core: forbidden dependency on bevy"):
                    project.check_layers([self.core, self.rules])

    def test_external_namesake_cannot_replace_core(self):
        del self.rules["dependencies"][0]["path"]
        with self.assertRaisesRegex(ValueError, "workspace path"):
            project.check_layers([self.core, self.rules])

    def test_missing_layer_fails(self):
        with self.assertRaisesRegex(ValueError, "sw-core"):
            project.check_layers([self.rules])


class HandbookTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs = self.root / "docs"
        self.docs.mkdir()
        (self.root / "README.md").write_text("[Manual](docs/SUMMARY.md)")
        (self.root / "AGENTS.md").touch()
        (self.docs / "SUMMARY.md").write_text("[Intro](intro.md)")
        self.intro = self.docs / "intro.md"
        self.intro.write_text("[Local](intro.md#title) [Site](https://example.org)")

    def test_local_and_external_links(self):
        project.check_docs(self.root)

    def test_book_cannot_link_to_files_outside_the_book(self):
        self.intro.write_text("[Readme](../README.md)")
        with self.assertRaisesRegex(ValueError, "broken internal link"):
            project.check_docs(self.root)

    def test_dangling_chapter_and_orphan_page_fail(self):
        (self.docs / "orphan.md").touch()
        with self.assertRaisesRegex(ValueError, "missing from SUMMARY"):
            project.check_docs(self.root)
        self.intro.unlink()
        with self.assertRaisesRegex(ValueError, "intro.md"):
            project.check_docs(self.root)
