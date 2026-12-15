"""Offline regression checks using disposable fictional workspaces."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class IdeaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        repo = Path(__file__).resolve().parent
        shutil.copy(repo / "projectos.py", self.root)
        shutil.copytree(repo / "_templates", self.root / "_templates")
        self.base = self.root / "workspace"
        self.run_cli("init")

    def run_cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-I", "projectos.py", *args], cwd=self.root,
                                capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, int(fail), result.stderr)
        return result.stderr if fail else result.stdout

    def graph(self):
        page = (self.base / "Idea-map.html").read_text(encoding="utf-8")
        return json.loads(page.split("const data=", 1)[1].split(";\n", 1)[0])

    def add(self, name, tags):
        self.run_cli("idea", name, "--title", name, "--summary", name, "--tags", tags)

    def test_connections_and_drafts(self):
        self.add("rowing", "Learning, retention, river")
        self.add("violin", "learning, retention, music")
        self.add("ceramics", "learning, clay")
        graph = self.graph()
        self.assertEqual(len(graph["links"]), 3)
        self.assertEqual(sum(n["group"] == "Draft" for n in graph["nodes"]), 1)
        self.assertFalse(any("ceramics" in str(link) for link in graph["links"]))
        self.assertIn("rowing", self.run_cli("related", "river"))
        text = self.run_cli("brainstorm", "retention")
        self.assertIn("Prototype", text)
        self.assertIn("ideas/violin.md", text)
        self.assertIn("ideas/rowing.md", text)
        self.run_cli("audit")

    def test_files_and_privacy(self):
        (self.base / ".private").mkdir()
        (self.base / ".private" / "hidden.md").write_text("neverexpose")
        (self.base / "Preferences.md").write_text("neverexpose")
        (self.base / "garden.pdf").write_bytes(b"neverexpose")
        (self.base / "plants.md").write_text("# </script>\nflower pollen")
        self.run_cli("refresh")
        graph = self.graph()
        self.assertNotIn("neverexpose", str(graph))
        self.assertIn("pollen", str(graph))
        self.assertIn("garden", str(graph))
        self.assertEqual((self.base / "Idea-map.html").read_text(encoding="utf-8").count("</script>"), 1)
        (self.base / "plants.md").write_text("tulip")
        self.assertIn("stale", self.run_cli("audit", fail=True))
        self.run_cli("refresh")
        self.run_cli("audit")

    def test_cross_project_and_audit(self):
        for name, goal in [("east", "orchard apple citrus"), ("west", "orchard apple peach")]:
            self.run_cli("start", "--name", name, "--goal", goal)
        drafts = [n for n in self.graph()["nodes"] if n["group"] == "Draft"]
        self.assertEqual(len(drafts), 1)
        self.run_cli("audit")
        self.assertIn("Idea-map.html", (self.base / "Dashboard.html").read_text(encoding="utf-8"))

    def test_link_exclusion(self):
        external = self.root / "external.md"
        external.write_text("neverexpose")
        try:
            (self.base / "pointer.md").symlink_to(external)
        except OSError:
            self.skipTest("Links unavailable")
        self.run_cli("refresh")
        self.assertNotIn("pointer.md", str(self.graph()))


if __name__ == "__main__":
    unittest.main()
