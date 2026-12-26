"""Regression coverage for the final selection and handoff."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import still_lib as lib
import still
import gallery


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = Path(temp.name)
        self.dest = self.w / "output"
        self.pick = self.w / "picks.json"
        self.picks = {"picks": [{"id": "a", "placements": ["Slide", "Social post"]}]}
        lib.write_manifest(self.pick, self.picks)
        self.img = self.w / "candidates" / "a.jpg"
        self.img.parent.mkdir()
        Image.new("RGB", (1000, 500), "blue").save(self.img)
        self.m = self.w / "manifest.json"
        self.row = dict(ok=True, id="a", file="a.jpg", url="https://example.org/a.jpg",
                        source_page="https://example.org/", sha256=lib._digest(self.img))
        lib.write_manifest(self.m, {"items": [self.row]})
        self.reply = f"Batch {lib._digest(self.m)[:12]}\n01 · Film [a] → Slide + Social post"

    def deliver(self):
        return lib.deliver(self.w, self.pick, lib.load_profile(), self.dest)

    def test_changed_bytes(self):
        Image.new("RGB", (1000, 500), "green").save(self.img)
        with self.assertRaisesRegex(ValueError, "Changed candidate"):
            self.deliver()
        self.assertFalse(self.dest.exists())

    def test_stale_selection(self):
        lib.write_manifest(self.m, {"items": []})
        with self.assertRaisesRegex(ValueError, "Unknown candidate"):
            self.deliver()

    def test_previous_delivery_untouched(self):
        self.deliver()
        previous = (self.dest / "manifest.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "empty delivery"):
            self.deliver()
        self.assertEqual(previous, (self.dest / "manifest.json").read_bytes())

    def test_multiple_uses(self):
        gallery.check_reply(self.w, self.reply, self.picks)
        record = json.loads(self.deliver()["manifest"].read_text(encoding="utf8"))
        self.assertEqual(record["items"][0]["placements"], ["Slide", "Social post"])

    def test_wrong_use(self):
        with self.assertRaisesRegex(ValueError, "placements"):
            gallery.check_reply(self.w, self.reply.replace("Slide", "Cover"), self.picks)

    def test_manual_requires_reply(self):
        lib.write_manifest(self.m, {"profile": "manual", "items": [self.row]})
        with self.assertRaisesRegex(ValueError, "manual"):
            self.deliver()
        manual = lib.load_profile("profiles/manual.json")
        with self.assertRaisesRegex(ValueError, "confirmation"):
            lib.deliver(self.w, self.pick, manual, self.dest)
        lib.review(self.w, self.picks, "select", "Use a as slide and social post")
        lib.deliver(self.w, self.pick, manual, self.dest)
        self.assertFalse((self.dest / "cover_compare.jpg").exists())

    def test_no_original(self):
        frame = self.w / "frames"
        page = '<img src="https://caps2.b-cdn.net/movie-1.jpg?class=thumbnail">'
        with patch.object(still, "_ms_page", return_value=page), patch.object(lib, "fetch", return_value=self.img.read_bytes()):
            args = still.build_parser().parse_args(["frames", "movie", "1", "--out", str(frame)])
            self.assertEqual(args.func(args), 0)
        self.assertIn("1", lib.promote_candidates(frame, ["1"])["failed"])
        lib.write_manifest(self.pick, {"picks": [{"id": "1"}]})
        with self.assertRaisesRegex(ValueError, "preview"):
            lib.deliver(frame, self.pick, lib.load_profile(), self.dest)
