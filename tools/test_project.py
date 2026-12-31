"""Regression tests for the workspace and documentation checks."""
import tempfile
import unittest
from pathlib import Path

import project


class LayerTests(unittest.TestCase):
    def setUp(self):
        source = project.ENGINE_SOURCE + "a" * 40
        self.core = {"name": "taleaxis-core", "kind": None, "source": source}
        self.system = {"name": "taleaxis-system", "kind": None, "source": source}
        self.client = {"name": "taleaxis-client", "dependencies": [
            self.core, self.system, {"name": "bevy", "source": project.CRATES_IO, "kind": None}
        ]}

    def test_matching_engine_pins(self):
        project.check_layers([self.client])

    def test_direct_rules_must_share_the_same_git_source(self):
        rules = {"name": "taleaxis-rules", "kind": None, "rename": "actions",
                 "source": project.CRATES_IO}
        self.client["dependencies"].append(rules)
        with self.assertRaisesRegex(ValueError, "full Git revision"):
            project.check_layers([self.client])
        rules["source"] = project.ENGINE_SOURCE + "b" * 40
        with self.assertRaisesRegex(ValueError, "same revision"):
            project.check_layers([self.client])
        rules["source"] = self.core["source"]
        project.check_layers([self.client])

    def test_locked_rules_cannot_be_replaced_or_duplicated(self):
        revision = project.check_layers([self.client])
        expected = self.core["source"] + "#" + "a" * 40
        packages = [{"name": name, "source": expected}
                    for name in ("taleaxis-core", "taleaxis-system", "taleaxis-rules")]
        project.check_locked_engine(packages, revision)
        for bad in [None, project.CRATES_IO, self.core["source"] + "#" + "b" * 40]:
            with self.subTest(source=bad), self.assertRaisesRegex(ValueError, "taleaxis-rules"):
                project.check_locked_engine([*packages[:2], {
                    "name": "taleaxis-rules", "source": bad
                }], revision)
        for altered in [packages[:2], [*packages, packages[-1]]]:
            with self.assertRaisesRegex(ValueError, "taleaxis-rules"):
                project.check_locked_engine(altered, revision)

    def test_no_bundled_engine_or_missing_client(self):
        for packages in ([], [self.client, {"name": "taleaxis-core"}]):
            with self.assertRaisesRegex(ValueError, "Only taleaxis-client"):
                project.check_layers(packages)

    def test_rejects_unpinned_local_and_unrelated_sources(self):
        for source in [None, project.CRATES_IO, project.ENGINE_SOURCE + "main",
                       project.ENGINE_SOURCE + "a" * 7, "git+https://example.org/?rev=" + "a" * 40]:
            with self.subTest(source=source):
                self.core["source"] = source
                with self.assertRaisesRegex(ValueError, "full Git revision"):
                    project.check_layers([self.client])

    def test_engine_cannot_be_dev_only(self):
        self.system["kind"] = "dev"
        with self.assertRaisesRegex(ValueError, "requires"):
            project.check_layers([self.client])

    def test_rejects_different_engine_revisions(self):
        self.system["source"] = project.ENGINE_SOURCE + "b" * 40
        with self.assertRaisesRegex(ValueError, "same revision"):
            project.check_layers([self.client])

    def test_other_git_dependencies_are_rejected_even_in_target_tables(self):
        self.client["dependencies"].append({
            "name": "helper", "kind": "build", "rename": "plugin",
            "target": "cfg(windows)", "source": self.core["source"]
        })
        with self.assertRaisesRegex(ValueError, "must come from crates.io"):
            project.check_layers([self.client])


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
