"""Offline integration checks for ranking, local gallery and preview promotion."""
import hashlib
import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gallery
import still


class GalleryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.work = self.root / "work"
        self.brief = self.root / "brief.json"

    def cli(self, *args):
        with patch.object(sys, "argv", ["still", *map(str, args)]):
            return still.main()

    def test_style_is_optional_and_never_overrides_a_visual_miss(self):
        def card(v, u, s):
            return dict(film="Title", context="scene", reason="visible cue",
                        visual=v, context_fit=1, use=u, style_fit=s)
        cards = {"A": card(2, 2, 0), "B": card(2, 1, 2), "C": card(1, 2, 2)}
        for unified, expected in [(False, "ABC"), (True, "BAC")]:
            self.brief.write_text(json.dumps(dict(style="cool", unified=unified, cards=cards)))
            order, _ = gallery.rank(list(cards), self.brief, dict.fromkeys(cards, {"sha256": "x"}))
            self.assertEqual("".join(order), expected)

    def test_batch_and_ids(self):
        (self.root / "manifest.json").write_bytes(b"{}")
        digest = hashlib.sha256(b"{}").hexdigest()[:12]
        reply = f"Batch {digest}\n01 · Film [a] → Cover"
        picks = {"picks": [{"id": "a", "placements": ["Cover"]}]}
        gallery.check_reply(self.root, reply, picks)
        with self.assertRaises(ValueError):
            gallery.check_reply(self.root, reply.replace("Cover", "Article"), picks)
        with self.assertRaises(ValueError):
            gallery.check_reply(self.root, reply.replace("[a]", "[b]"), picks)
        (self.root / "manifest.json").write_bytes(b"new")
        with self.assertRaises(ValueError):
            gallery.check_reply(self.root, reply, picks)

    def test_grab_and_shortlist(self):
        def jpeg(width):
            buf = BytesIO()
            Image.new("RGB", (width, width // 2), "red").save(buf, "JPEG")
            return buf.getvalue()

        page = "https://film-grab.com/test/"
        full = "https://film-grab.com/photo-gallery/01%20(1).jpg"
        thumb = full.replace("gallery/", "gallery/thumb/")
        html = f'<a href="{full}"><img src="{thumb}"></a>'.encode()
        with patch.object(still.lib, "fetch", side_effect=[html, jpeg(320), jpeg(1200)]) as fetch:
            self.assertEqual(self.cli("grab", "--out", self.work, "--page", page), 0)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], [page, thumb])
            notes = dict(film="Film", context="scene", reason="</script><script>bad()</script>",
                         visual=2, context_fit=1, use=2)
            self.brief.write_text(json.dumps({"cards": {"p1_01": notes}}))
            self.assertEqual(self.cli("shortlist", self.work, "p1_01", "--brief", self.brief), 0)
            self.assertEqual(fetch.call_args.args[0], full)
        output = (self.work / "gallery.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>bad()", output)
        self.assertIn("1200 × 600", output)
        self.assertFalse((self.work / "review.json").exists())
        still.lib.archive_run(self.work)
        self.assertFalse((self.work / "gallery.html").exists())


if __name__ == "__main__":
    unittest.main()
