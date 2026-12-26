"""Offline coverage for preview-first downloads and original delivery guards."""
import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import still_lib as lib


def picture(size):
    buf = BytesIO()
    Image.new("RGB", size, "blue").save(buf, "JPEG")
    return buf.getvalue()


class TrafficTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.work = Path(self.temp.name)
        self.full = "https://example.test/full.jpg"
        self.small = "https://example.test/thumb/frame.jpg"
        self.job = {"id": "p1_001", "url": self.full, "preview_url": self.small,
                    "source_page": "https://film-grab.com/film/"}
        self.payload = {self.full: picture((1200, 800)), self.small: picture((240, 160))}

    def tearDown(self):
        self.temp.cleanup()

    def fetch(self, url, **kwargs):
        value = self.payload[url]
        if isinstance(value, Exception):
            raise value
        return value

    def grab(self, **kwargs):
        return lib.download_jobs([self.job], self.work / "candidates", **kwargs)

    def manifest(self, rows):
        lib.write_manifest(self.work / "manifest.json", {"items": rows})

    def test_default_keeps_original_behavior(self):
        with patch.object(lib, "fetch", side_effect=self.fetch) as fetch:
            rows = self.grab()
        self.assertEqual(rows[0]["width"], 1200)
        self.assertEqual([c.args[0] for c in fetch.call_args_list], [self.full])

    def test_preview_then_promote_only_selected(self):
        with patch.object(lib, "fetch", side_effect=self.fetch) as fetch:
            rows = self.grab(preview_first=True)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], [self.small])
            self.assertEqual(rows[0]["resolution"], "preview")
            self.manifest(rows)
            result = lib.promote_candidates(self.work, ["p1_001"])
        self.assertEqual(result, {"promoted": ["p1_001"], "failed": {}})
        row = json.loads((self.work / "manifest.json").read_text(encoding="utf-8"))["items"][0]
        self.assertEqual((row["resolution"], row["url"], row["width"]), ("original", self.full, 1200))

    def test_preview_failure_falls_back(self):
        self.payload[self.small] = lib.FetchError("404")
        with patch.object(lib, "fetch", side_effect=self.fetch):
            rows = self.grab(preview_first=True)
        self.assertEqual(rows[0]["width"], 1200)
        self.assertNotEqual(rows[0].get("resolution"), "preview")

    def test_failed_promotion_preserves_preview_and_blocks_approval_delivery(self):
        with patch.object(lib, "fetch", side_effect=self.fetch):
            self.manifest(self.grab(preview_first=True))
            self.payload[self.full] = lib.FetchError("403")
            result = lib.promote_candidates(self.work, ["p1_001"])
        self.assertIn("p1_001", result["failed"])
        picks = {"picks": [{"id": "p1_001"}]}
        with self.assertRaisesRegex(ValueError, "preview"):
            lib.review(self.work, picks, "select", "yes")
        lib.write_manifest(self.work / "picks.json", picks)
        with self.assertRaisesRegex(ValueError, "preview"):
            lib.deliver(self.work, self.work / "picks.json", {"rules": {}}, self.work / "delivery")
        self.assertFalse((self.work / "delivery").exists())

    def test_sina_uses_known_thumbnail(self):
        thumb = "https://k.sinaimg.cn/n/sinakd2020/1/w1200h800/20200101/abc.jpg/w640d1q75cms.jpg"
        original = lib.sina_original(thumb)
        self.job = {"id": "sina", "url": thumb}
        self.payload[thumb] = picture((640, 400))
        with patch.object(lib, "fetch", side_effect=self.fetch) as fetch:
            row = self.grab(preview_first=True)[0]
        self.assertEqual(row["original_url"], original)
        self.assertEqual([c.args[0] for c in fetch.call_args_list], [thumb])

    def test_filmgrab_explicit_pairs_only(self):
        html = ('<a href="/full.jpg"><img src="/thumb/frame.jpg"></a>'
                '<img src="/unknown.jpg">'
                '<img src="/a.jpg" srcset="/small.jpg 240w, /large.jpg 1200w">')
        base = "https://film-grab.com/film/"
        self.assertEqual(lib.extract_preview_map(html, base), {
            "https://film-grab.com/full.jpg": "https://film-grab.com/thumb/frame.jpg",
            "https://film-grab.com/large.jpg": "https://film-grab.com/small.jpg"})
        self.assertEqual(lib.extract_preview_map(html, "https://other.test/"), {})

    def test_archive_includes_gallery(self):
        (self.work / "gallery.html").write_text("gallery", encoding="utf-8")
        previous = lib.archive_run(self.work)
        self.assertTrue((previous / "gallery.html").exists())

    def test_cache_reuses_validated_preview(self):
        with patch.object(lib, "fetch", side_effect=self.fetch):
            self.manifest(self.grab(preview_first=True))
        previous = lib.archive_run(self.work)
        with patch.object(lib, "fetch", side_effect=AssertionError("network forbidden")):
            rows = self.grab(preview_first=True, previous=previous)
        self.assertEqual(rows[0]["resolution"], "preview")

    def test_promotion_checks_bytes_and_path(self):
        with patch.object(lib, "fetch", side_effect=self.fetch):
            rows = self.grab(preview_first=True)
        self.manifest(rows)
        (self.work / "candidates" / "p1_001.jpg").write_bytes(b"changed")
        with patch.object(lib, "fetch", side_effect=AssertionError("network forbidden")):
            self.assertIn("p1_001", lib.promote_candidates(self.work, ["p1_001"])["failed"])
        rows[0]["file"] = "../outside.jpg"
        self.manifest(rows)
        with patch.object(lib, "fetch", side_effect=AssertionError("network forbidden")):
            result = lib.promote_candidates(self.work, ["p1_001"])
        self.assertIn("Invalid candidate path", result["failed"]["p1_001"])

    def test_noop_promotion_keeps_manifest_bytes(self):
        self.manifest([{"id": "original", "resolution": "original"}])
        path = self.work / "manifest.json"
        original = path.read_bytes()
        lib.promote_candidates(self.work, ["original"])
        self.assertEqual(path.read_bytes(), original)

    def test_previews_in_separate_delivery_folder(self):
        with patch.object(lib, "fetch", side_effect=self.fetch):
            rows = self.grab(preview_first=True)
            other = lib.download_jobs([{**self.job, "id": "full"}], self.work / "candidates")
        self.manifest(rows + other)
        picks = self.work / "picks.json"
        lib.write_manifest(picks, {"picks": [{"id": "full"}]})
        out = self.work / "delivery"
        lib.deliver(self.work, picks, {"rules": {"keep_every_candidate": True}}, out)
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["preview_candidates"][0]["resolution"], "preview")
        self.assertTrue((out / manifest["preview_candidates"][0]["file"]).is_file())
        self.assertEqual(manifest["all_candidates_count"], 1)


if __name__ == "__main__":
    unittest.main()
