#!/usr/bin/env python3
"""Offline end-to-end test of the real CLI, using synthetic file:// fixtures.

No network, no credentials, no copyrighted images. This is the test CI runs.

    python tests/test_offline.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "still.py"
FIXTURES = ROOT / "tests" / "_fixtures"
PASSED: list[str] = []


def run(*args, cwd: Path | None = None, expect: int = 0) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, str(CLI), *[str(a) for a in args]],
        cwd=str(cwd or ROOT), env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode != expect:
        print(f"FAIL command: {' '.join(str(a) for a in args)}")
        print(f"  expected exit {expect}, got {proc.returncode}")
        print("  stdout:\n" + proc.stdout)
        print("  stderr:\n" + proc.stderr)
        raise SystemExit(1)
    return proc


def check(condition: bool, label: str) -> None:
    if not condition:
        print(f"FAIL: {label}")
        raise SystemExit(1)
    PASSED.append(label)
    print(f"  ok  {label}")


def main() -> int:
    # 0. Generate synthetic fixtures through the shipped generator.
    gen = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "make_fixtures.py"),
         "--out", str(FIXTURES), "--count", "12"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    check(gen.returncode == 0, "fixture generator runs standalone")
    page = (FIXTURES / "page.html")
    picks = FIXTURES / "picks.json"
    check(page.is_file() and picks.is_file(), "page.html and picks.json generated")
    check(len(list((FIXTURES / "images").glob("f*.jpg"))) == 12, "12 synthetic images")

    # 1. Environment + in-memory pipeline check.
    out = run("verify").stdout
    check("PASS: offline pipeline" in out, "CLI verify passes offline")

    # 2. Profiles are readable and the opt-in one is actually different.
    minimal = run("rules").stdout
    editorial = run("rules", "--profile", "profiles/editorial-wechat.json").stdout
    check("profile: minimal" in minimal, "default profile is minimal")
    check("dual-folder" in editorial and "single-folder" in minimal,
          "editorial profile changes delivery layout")
    check("hard rules" in editorial, "hard rules are surfaced to the agent")

    with tempfile.TemporaryDirectory(prefix="movie-still-finder-offline-") as tmp:
        tmp = Path(tmp)
        work, delivery_min, delivery_ed = tmp / "work", tmp / "delivery_min", tmp / "delivery_ed"

        # 3. Full pipeline against a local file:// page — the real grab command.
        run("grab", "--out", work, "--page", page.as_uri(),
            "--limit", "14", "--per", "6", "--cols", "3", "--workers", "4")
        candidates = work / "candidates"
        valid = sorted(candidates.glob("p1_*.jpg"))
        check(len(valid) == 12, "grab downloads 12 valid images")
        check(not (candidates / "p1_13.jpg").exists(),
              "broken image rejected in memory, never written")
        check((work / "contact_1.jpg").is_file() and (work / "contact_2.jpg").is_file(),
              "two numbered contact sheets generated")
        check((work / "page_1.html").is_file(), "raw HTML retained for re-extraction")
        manifest = json.loads((work / "manifest.json").read_text(encoding="utf-8"))
        check(manifest["downloaded"] == 12 and manifest["total"] == 13,
              "manifest counts match reality")
        check(all(i.get("source_page") and i.get("url") for i in manifest["items"]),
              "every candidate has provenance")
        check(any("invalid image" in str(i.get("error")) for i in manifest["items"]),
              "broken download recorded as a dead end")
        check(manifest["sheets"] == ["contact_1.jpg", "contact_2.jpg"],
              "sheets listed in manifest")

        # One source repeats a file from another. Both originals must stay selectable.
        pool = tmp / "pool"
        mix = tmp / "mix.html"
        mix.write_text(page.read_text(encoding="utf-8"), encoding="utf-8")
        for mode, count, per in [("quick", 3, 12), ("standard", 6, 24), ("deep", 9, 42)]:
            opts = [] if mode == "standard" else ["--mode", mode]
            run("grab", "--out", pool, "--page", page.as_uri(), "--page", mix.as_uri(), *opts)
            data = json.loads((pool / "manifest.json").read_text(encoding="utf-8"))
            preview = data["preview"]
            check(preview["target"] == count and preview["mode"] == mode, mode + " recommendation target")
            check(preview["unique"] + len(preview["duplicates"]) == data["downloaded"]
                  == len(list((pool / "candidates").glob("*.jpg")))
                  and preview["duplicates"]["p2_01"] == "p1_01", mode + " duplicates retained")
            ids = preview["pages"][0][:count]
            check(len(ids) == count and len(preview["pages"][0]) <= per, mode + " page size")
            run("shortlist", pool, *ids)
            check((pool / "shortlist_1.jpg").is_file() and not (pool / "review.json").exists(),
                  mode + " shortlist is not approval")
            run("shortlist", pool, *ids, "p1_10", expect=1)
        run("shortlist", pool, "p1_01", "p2_01", expect=1)
        run("shortlist", pool, "unknown", expect=1)
        run("shortlist", pool, "p2_01")
        run("grab", "--out", pool, "--page", page.as_uri(), "--page", mix.as_uri(),
            "--limit", "4", "--per", "1")
        data = json.loads((pool / "manifest.json").read_text(encoding="utf-8"))
        check(data["preview"]["pages"] == [["p1_02"], ["p1_01"]] and data["downloaded"] == 4,
              "balanced sources, pagination and explicit limit")
        check(not (pool / "shortlist_1.jpg").exists(), "old shortlist archived on new batch")
        run("sheet", pool / "candidates", "--out", tmp / "all", "--per", "1")
        check(len(list((tmp / "all").glob("contact_*.jpg"))) == 4, "full preview includes duplicates")
        run("grab", "--out", pool, "--page", page.as_uri(), "--mode", "invalid", expect=2)
        run("grab", "--out", pool, "--page", page.as_uri(), "--limit", "0", expect=2)
        check(len(list((pool / "candidates").glob("*.jpg"))) == 4, "invalid options leave batch intact")

        # 4. Regenerating a sheet from an existing folder.
        run("sheet", candidates, "--per", "6", "--cols", "3", "--out", work)
        check((work / "contact_1.jpg").is_file(), "sheet regeneration works")

        # 5. Image operations.
        clean = work / "clean.jpg"
        run("crop", candidates / "p1_02.jpg", "--bottom", "100", "-o", clean)
        from PIL import Image  # local import: Pillow is already a dependency
        with Image.open(clean) as im:
            check(im.size == (1280, 620), "crop removes the 100px subtitle strip")
        sub = work / "subtitled.png"
        sub_out = run("subtitle", clean, "VERIFY SUBTITLE",
                      "--second-line", "SECOND LINE", "-o", sub).stdout
        check(sub.is_file(), "subtitle compositing writes a file")
        check("LABEL AS COMPOSITED" in sub_out, "composited subtitle is labelled in output")

        # 6. Default delivery: single folder + provenance.
        run("deliver", work, "--picks", picks, "--out", delivery_min)
        sel = list((delivery_min / "selected").glob("*.jpg"))
        check(len(sel) == 2, "minimal delivery contains the 2 picks")
        check(not (delivery_min / "all-candidates").exists(),
              "minimal profile does not build the full candidate folder")
        m = json.loads((delivery_min / "manifest.json").read_text(encoding="utf-8"))
        check(m["layout"] == "single-folder", "manifest records the layout")
        check(all(i["source_page"] != "unknown" and i["source_image"] != "unknown"
                  for i in m["items"]), "delivered items carry source page + image URL")
        check(m["items"][0]["subtitle_composited"] is False,
              "subtitle_composited flag is derived correctly")

        # 7. Opt-in profile: dual folder, zero deletion, cover comparison.
        # Deliberately use a RELATIVE profile path from another cwd to exercise
        # the repo-root fallback in load_profile().
        editorial = ("--profile", "profiles/editorial-wechat.json")
        def blocked(path, error):
            target = tmp / "blocked"
            result = run("deliver", work, "--picks", path, *editorial, "--out", target, expect=1)
            check(error in result.stderr and not target.exists(), "blocked before writing: " + error)

        blocked(picks, "Selection confirmation")
        one = tmp / "one.json"
        one.write_text(json.dumps({"picks": [{"id": "p1_07", "as": "cover.jpg"}]}), encoding="utf-8")
        run("review", work, "select", "--picks", one, "--reply", "   ", expect=1)
        blocked(one, "Selection confirmation")
        run("review", work, "select", "--picks", one, "--reply", "07 cover")
        run("deliver", work, "--picks", one, *editorial, "--out", tmp / "one")
        check((tmp / "one/selected/cover.jpg").is_file(), "original needs only selection")
        blocked(picks, "Selection confirmation")
        run("review", work, "reset")
        blocked(one, "Selection confirmation")
        run("review", work, "select", "--picks", picks, "--reply", "02 crop and 07 original")
        blocked(picks, "edit confirmation")
        run("review", work, "edits", "--picks", picks, "--reply", "approve preview")
        run("crop", candidates / "p1_02.jpg", "--bottom", "90", "-o", clean)
        blocked(picks, "edit confirmation")
        run("crop", candidates / "p1_02.jpg", "--bottom", "100", "-o", clean)
        run("review", work, "edits", "--picks", picks, "--reply", "approve final preview")
        ed_out = run("deliver", work, "--picks", picks,
                     "--profile", "profiles/editorial-wechat.json",
                     "--out", delivery_ed, cwd=tmp).stdout
        allc = list((delivery_ed / "all-candidates").rglob("*.jpg"))
        check(len(allc) == 12, "editorial profile keeps EVERY candidate")
        check((delivery_ed / "cover_compare.jpg").is_file(),
              "2.35:1 cover comparison sheet built")
        m2 = json.loads((delivery_ed / "manifest.json").read_text(encoding="utf-8"))
        check(m2["layout"] == "dual-folder" and m2["all_candidates_count"] == 12,
              "dual-folder layout recorded with a count")
        check("confirmation verified" in ed_out, "approval verified before delivery")
        check("approve final preview" not in json.dumps(m2), "private reply excluded from delivery")
        check(len(sorted(candidates.glob("*.jpg"))) == 12,
              "no source candidate was deleted by any command")

        original = candidates / "p1_02.jpg"
        for folder, manifest in ((delivery_min, m), (delivery_ed, m2)):
            first, second = manifest["items"]
            check((folder / first["file"]).read_bytes() == clean.read_bytes()
                  and (first["width"], first["height"]) == (1280, 620)
                  and first["processed"] == ["cropped 100px bottom"]
                  and first["source_image"] == (FIXTURES / "images/f002.jpg").as_uri(),
                  "selected crop, dimensions, processing and source agree")
            check((folder / second["file"]).read_bytes() == (candidates / "p1_07.jpg").read_bytes(),
                  "unmodified pick delivers the original")
        check(original.read_bytes() == (FIXTURES / "images/f002.jpg").read_bytes()
              == (delivery_ed / "all-candidates/source_01/p1_02.jpg").read_bytes(),
              "original preserved in both work and delivery")
        trial = tmp / "trial.json"
        for change, error in [
            ({"edited_file": "missing.jpg"}, "Missing edited image"),
            ({"edited_file": "clean.jpg"}, "does not match candidate"),
            ({"processed": "cropped 100px bottom"}, "specify edited_file"),
            ({"edited_file": "../outside.jpg"}, "inside the workspace"),
        ]:
            trial.write_text(json.dumps({"picks": [{"id": "p1_02"}, {"id": "p1_07", **change}]}),
                             encoding="utf-8")
            bad = run("deliver", work, "--picks", trial, "--out", tmp / "bad", expect=1)
            check(error in bad.stderr and not (tmp / "bad/selected").exists(), error)
        trial.write_text(json.dumps({"picks": [{"id": "p1_02", "edited_file": sub.name}]}),
                         encoding="utf-8")
        run("deliver", work, "--picks", trial, "--out", tmp / "chain")
        check((tmp / "chain/selected" / sub.name).read_bytes() == sub.read_bytes(),
              "later edit of a crop retains the original association")
        # Compare actual delivery records for five variants of the same input.
        plain = work / "plain.jpg"
        removed = work / "removed.jpg"
        added = work / "added.png"
        replaced = work / "replaced.png"
        run("crop", original, "--bottom", "10", "-o", plain)
        run("crop", original, "--bottom", "100", "--for-subtitle-removal", "-o", removed)
        run("subtitle", original, "ADDED", "-o", added)
        run("subtitle", removed, "REPLACEMENT", "-o", replaced)
        removal = "cropped 100px bottom for subtitle removal"
        cases = [
            (original, ["none"], False),
            (plain, ["cropped 10px bottom"], False),
            (removed, [removal], False),
            (added, ["subtitle composited"], True),
            (replaced, [removal, "subtitle composited"], True),
        ]
        variants = [{"id": "p1_02"} if path == original else
                    {"id": "p1_02", "edited_file": path.name} for path, _, _ in cases]
        trial.write_text(json.dumps({"picks": variants}), encoding="utf-8")
        review = tmp / "review"
        run("deliver", work, "--picks", trial, "--out", review)
        rows = json.loads((review / "manifest.json").read_text(encoding="utf-8"))["items"]
        check(len(rows) == len(cases), "all subtitle variants delivered")
        for row, (path, steps, flag) in zip(rows, cases):
            check(row["processed"] == steps and row["subtitle_composited"] is flag
                  and (review / row["file"]).read_bytes() == path.read_bytes(),
                  f"{row['file']} {row['width']}x{row['height']} {row['processed']} "
                  f"composited={row['subtitle_composited']}")

        clean.write_bytes(original.read_bytes())
        bad = run("deliver", work, "--picks", picks, "--out", tmp / "bad", expect=1)
        check("does not match its record" in bad.stderr, "replaced crop rejected")
        run("crop", original, "--bottom", "100", "-o", original, expect=1)
        check(original.read_bytes() == (FIXTURES / "images/f002.jpg").read_bytes(),
              "in-place crop rejected")

        # Reuse one workspace and the same candidate ID across different sources.
        reuse = tmp / "reuse"
        gallery = tmp / "gallery.html"
        red, blue = tmp / "red.jpg", tmp / "blue.jpg"
        Image.new("RGB", (640, 360), "red").save(red)
        Image.new("RGB", (640, 360), "blue").save(blue)
        current = reuse / "candidates" / "p1_01.jpg"
        record = reuse / "manifest.json"

        def grab_one(image, expect=0):
            gallery.write_text(f'<img src="{image.as_uri()}">', encoding="utf-8")
            run("grab", "--out", reuse, "--page", gallery.as_uri(), expect=expect)
            return json.loads(record.read_text(encoding="utf-8"))["items"][0]

        grab_one(red)
        original = red.read_bytes()
        red.rename(tmp / "offline.jpg")
        grab_one(red)
        check(current.read_bytes() == original, "same source reused while original is offline")
        result = grab_one(blue)
        check(current.read_bytes() == blue.read_bytes() and result["url"] == blue.as_uri(),
              "same ID with changed URL fetches the matching image")
        check(any(p.read_bytes() == original for p in reuse.glob("previous-*/candidates/p1_01.jpg")),
              "earlier candidates preserved outside the active set")
        current.write_bytes(original)
        grab_one(blue)
        check(current.read_bytes() == blue.read_bytes(), "changed local bytes invalidate cache")
        record.rename(reuse / "missing.json")
        Image.new("RGB", (640, 360), "green").save(blue)
        grab_one(blue)
        check(current.read_bytes() == blue.read_bytes(), "missing manifest forces fresh download")
        failed = grab_one(red, expect=1)
        check(not failed["ok"] and not current.exists(), "failed fetch leaves no stale candidate")

        batch = tmp / "editorial-batch"
        run("grab", "--out", batch, "--page", page.as_uri(), *editorial)
        run("review", batch, "select", "--picks", one, "--reply", "07")
        bypass = run("deliver", batch, "--picks", one, "--out", tmp / "bypass", expect=1)
        check("editorial-wechat" in bypass.stderr, "editorial batch cannot default to auto")
        run("grab", "--out", batch, "--page", page.as_uri(), *editorial)
        check(not (batch / "review.json").exists()
              and any(batch.glob("previous-*/candidates/p1_07.jpg")), "new batch keeps originals, resets review")

        # 8. Hard rules cannot be switched off by a custom profile.
        bad = tmp / "bad-profile.json"
        bad.write_text(json.dumps({
            "name": "bad", "rules": {
                "human_picks": False, "auto_finalize": True,
                "deliver_layout": "single-folder", "min_width": 1000,
                "source_manifest": False,
                "subtitle_annotation_required": True,
                "record_dead_ends": True}}), encoding="utf-8")
        bad_run = run("rules", "--profile", bad, expect=1)
        check("cannot be disabled" in bad_run.stderr,
              "profile that disables a hard rule is rejected")

    print(f"\nPASS: {len(PASSED)} offline end-to-end checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
