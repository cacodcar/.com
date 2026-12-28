"""Standalone apps should keep their routes and assets separate."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from tools.build import build_apps


class AppTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.apps = Path(tmp.name) / "apps"
        self.out = Path(tmp.name) / "dist/apps"

    def test_standalone_apps(self):
        for name in ("prices", "wind-map"):
            web = self.apps / name / "public"
            (web / "assets").mkdir(parents=True)
            (web / "index.html").write_text('<script src="./assets/app.js"></script>')
            (web / "assets/app.js").write_text(f'console.log("{name}")')
            (web.parent / "README.md").write_text("Development notes")
        (self.apps / "other").mkdir()
        build_apps(self.apps, self.out)
        self.assertEqual({p.name for p in self.out.iterdir()}, {"prices", "wind-map"})
        for name in ("prices", "wind-map"):
            self.assertTrue((self.out / name / "index.html").is_file())
            self.assertEqual((self.out / name / "assets/app.js").read_text(), f'console.log("{name}")')
            self.assertFalse((self.out / name / "README.md").exists())

        shutil.rmtree(self.apps / "prices")
        build_apps(self.apps, self.out)
        self.assertFalse((self.out / "prices").exists())
        self.assertTrue((self.out / "wind-map/index.html").is_file())

    def test_invalid_app_keeps_previous_build(self):
        web = self.apps / "example/public"
        web.mkdir(parents=True)
        (web / "index.html").write_text("Working version")
        build_apps(self.apps, self.out)
        (web / "index.html").write_text("Incomplete version")
        (web / ".env").touch()
        with self.assertRaisesRegex(ValueError, "outside"):
            build_apps(self.apps, self.out)
        self.assertEqual((self.out / "example/index.html").read_text(), "Working version")

    def test_app_needs_an_entry_point(self):
        (self.apps / "example/public").mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "index.html"):
            build_apps(self.apps, self.out)
