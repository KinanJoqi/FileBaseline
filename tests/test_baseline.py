import tempfile
import unittest
from pathlib import Path

from baseline import diff, inventory, read_manifest, save


class BaselineTests(unittest.TestCase):
    def test_round_trip_content_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "tree"
            root.mkdir()
            (root / "plain").write_bytes(b"abc")
            (root / "link").symlink_to("../absent")
            old = inventory(root)
            manifest = Path(tmp) / "base.json"
            save(manifest, old)
            self.assertEqual(read_manifest(manifest), old)
            (root / "plain").rename(root / "moved")
            (root / "link").unlink()
            (root / "link").symlink_to("../new")
            report = diff(old, inventory(root))
            self.assertEqual(report["possible_moves"], [{"from": "plain", "to": "moved"}])
            self.assertEqual(report["changed"], ["link"])

    def test_ambiguous_names_stay_separate(self):
        report = diff({"a": "x", "b": "x"}, {"c": "x"})
        self.assertEqual(report["possible_moves"], [])
        self.assertEqual(report["removed"], ["a", "b"])

    def test_rejects_bad_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad"
            for content in ['{"version":true,"entries":{}}', '{"version":1,"entries":{"../x":"link:x"}}',
                            '{"version":1,"entries":{},"entries":{}}']:
                p.write_text(content)
                with self.assertRaises(ValueError):
                    read_manifest(p)

    def test_changed_added_removed(self):
        report = diff({"a": "old", "b": "gone"}, {"a": "new", "c": "fresh"})
        self.assertEqual(report, dict(added=["c"], changed=["a"], removed=["b"], possible_moves=[]))
