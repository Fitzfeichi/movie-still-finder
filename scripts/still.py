#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""movie-still-finder CLI — find, prepare and deliver sourced film stills.

    python scripts/still.py --help
    python scripts/still.py probe
    python scripts/still.py grab --out ./work --page <url> --limit 40
    python scripts/still.py deliver ./work --picks picks.json --out ./delivery

No credentials, no machine-specific paths. Only Pillow is required.
See SKILL.md and references/ for the workflow around these commands.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageFont

try:
    import still_lib as lib
    import gallery
except ImportError:  # allow `python -m scripts.still` from the repo root
    from scripts import still_lib as lib, gallery

QUOTE_API = "https://zhaotaici.cn/php/api/subtitle_seek_api.php"
MS_BASE = "https://movie-screencaps.com"


def _origin(url: str) -> str:
    """Site root, which is what image CDNs usually expect as Referer."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}/"
    return ""


def _open_rgb(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGB")


def _load_sheet_items(directory: Path) -> list[tuple[str, Image.Image]]:
    items = []
    for f in sorted(directory.iterdir()):
        if f.suffix.lower() in lib.IMAGE_SUFFIXES and not f.name.startswith("contact"):
            try:
                items.append((f.stem, _open_rgb(f)))
            except Exception:  # noqa: BLE001 - one bad file should not break the sheet
                print(f"[warn] unreadable image: {f.name}", file=sys.stderr)
    return items


def cmd_probe(a) -> int:
    hosts = [] if a.only else list(lib.PROBE_HOSTS)
    if a.only and not a.host:
        raise ValueError("--only requires --host")
    for extra in a.host or []:
        hosts.append((extra, extra, None))
    results = lib.probe(hosts, timeout=a.timeout)
    print(f"{'source':<20} {'status':<8} {'bytes':<8} result")
    for r in results:
        status = r["status"] or "ERR"
        size = r.get("bytes", "-")
        note = "page only; image untested" if r["ok"] else r.get("error", "unreachable")
        print(f"{r['name']:<20} {str(status):<8} {str(size):<8} {note[:90]}")
    dead = [r for r in results if not r["ok"]]
    print(f"\n{len(results) - len(dead)}/{len(results)} reachable. "
          "A 403 means switch source, not retry.")
    if a.json:
        lib.write_manifest(Path(a.json), {"generated_at": lib.now_iso(), "results": results})
        print(f"[probe] wrote {a.json}")
    return 0


def _positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive number")
    return number


def _preview_options(p):
    p.add_argument("--mode", choices=lib.MODES, default="standard",
                   help="quick / standard / deep: recommend 3 / 6 / 9 per illustration")
    p.add_argument("--per", type=_positive, help="override preview page size (12/24/42)")
    p.add_argument("--cols", type=_positive, default=6)


def _preview(a, results, out):
    sheets, info = lib.preview_batch(results, out, a.mode, a.per, a.cols)
    if sheets:
        print(f"[{a.mode}] {info['unique']} unique, {len(info['duplicates'])} repeats kept. "
              f"Inspect {out / sheets[0]} first. Aim for {info['target']} strong picks. "
              f"More pages if needed: {len(sheets)-1}.")
    return {"sheets": sheets, "preview": info}


def cmd_shortlist(a):
    """Show visually chosen IDs without confirming an editorial selection."""
    work = Path(a.work)
    data = json.loads((work / "manifest.json").read_text(encoding="utf-8"))
    mode = a.mode or data.get("preview", {}).get("mode", "standard")
    target = lib.MODES[mode]["target"]
    if len(a.ids) > target:
        raise ValueError(f"{mode} accepts up to {target} picks per illustration")
    rows = {r["id"]: r for r in data["items"] if r.get("ok")}
    tags = {}
    names = {"clean": "干净画面", "subtitles": "带字幕", "logo": "带角标",
             "promo": "宣传素材", "collage": "拼图", "uncertain": "待核实"}
    font = None
    if a.zh:
        for path in (*lib.FONT_CANDIDATES, "/System/Library/Fonts/PingFang.ttc"):
            if "CJK" in path or "PingFang" in path or "msyh" in path or "wqy" in path:
                try:
                    font = ImageFont.truetype(path, 15)
                    break
                except OSError:
                    continue
    for entry in a.tag or []:
        cid, _, value = entry.partition("=")
        labels = set(value.split(","))
        if (cid not in a.ids or cid in tags or not labels <= names.keys()
                or ("clean" in labels and len(labels) > 1)):
            raise ValueError(f"Invalid visual tags: {entry}")
        tags[cid] = ("、".join(names[key] for key in sorted(labels)) if font
                     else ", ".join(sorted(labels)))

    if any(cid not in rows or not re.fullmatch(r"[\w-]+", cid) for cid in a.ids):
        raise ValueError("Unknown candidate in shortlist")
    a.ids, brief = gallery.rank(a.ids, a.brief, rows)
    if any(rows[cid].get("resolution") == "preview" for cid in a.ids):
        report = lib.promote_candidates(work, a.ids, **data.get("minimum", {}))
        if report["failed"]:
            raise ValueError(f"Original unavailable; replace these picks: {report['failed']}")
        data = json.loads((work / "manifest.json").read_text(encoding="utf-8"))
        rows = {r["id"]: r for r in data["items"] if r.get("ok")}

    seen, items = set(), []
    for cid in a.ids:
        row = rows[cid]
        path = work / "candidates" / f"{cid}.jpg"
        if path.name != row["file"] or lib._digest(path) != row.get("sha256"):
            raise ValueError(f"Candidate changed: {cid}")
        if row["sha256"] in seen:
            raise ValueError(f"Duplicate candidate: {cid}")
        seen.add(row["sha256"])
        label = f"{cid}  {tags[cid]}" if cid in tags else cid
        items.append((label, _open_rgb(path)))
    sheet = lib.contact_sheet(items, work, prefix="shortlist", cell=(400, 240),
                              cols=2 if len(items) == 4 else min(3, len(items)),
                              label_font=font, label_h=26)[0]
    page, batch = gallery.render(work, a.ids, rows, brief, tags, a.zh)
    print(f"[gallery] {page} (batch {batch})")
    print(f"[{mode}] {len(items)}/{target} visual picks -> {sheet}")
    for cid in a.ids:
        row = rows[cid]
        print(f"{cid} {tags.get(cid, 'unreviewed')} {row['width']}x{row['height']} {row['source_page']} {row['url']}")
    return 0


def cmd_grab(a) -> int:
    out = Path(a.out).resolve()
    profile = lib.load_profile(a.profile)
    previous = lib.archive_run(out)
    sources, dead_ends = [], []
    limit = a.limit or lib.MODES[a.mode]["limit"]

    def read_page(page):
        try:
            data = lib.fetch(page, referer=a.referer or page, timeout=a.timeout, retries=0)
            lib.check_page(data)
            return data
        except lib.FetchError as exc:
            return exc

    cand = out / "candidates"

    def collect(urls_to_read, start):
        jobs = []
        with ThreadPoolExecutor(max_workers=min(4, max(1, a.workers))) as pool:
            pages = list(pool.map(read_page, urls_to_read))
        for i, (page, data) in enumerate(zip(urls_to_read, pages), start):
            referer = a.referer or page
            # Page requests use the page URL; image CDNs usually want the site root.
            image_referer = a.image_referer or _origin(page) or referer
            try:
                if isinstance(data, lib.FetchError):
                    raise data
                (out / f"page_{i}.html").write_bytes(data)
                html = data.decode("utf-8", "ignore")
                urls = lib.extract_image_urls(html, page)
                previews = lib.extract_preview_map(html, page)
                if previews:
                    originals = {v: k for k, v in previews.items()}
                    urls = list(dict.fromkeys([originals.get(u, u) for u in urls] + list(previews)))
                if not urls:
                    raise lib.FetchError("No candidate image links")
                urls = urls[:limit]
                sources.append({"index": i, "page": page, "status": 200,
                                "urls_found": len(urls), "fetched_at": lib.now_iso()})
                print(f"[page {i}] {len(urls)} image URLs from {page[:90]}")
                for j, url in enumerate(urls, 1):
                    jobs.append({"id": f"p{i}_{j:02d}", "url": url,
                                 "source_page": page, "source_index": i,
                                 "preview_url": previews.get(url), "referer": image_referer})
            except lib.FetchError as exc:
                dead_ends.append({"page": page, "error": str(exc), "action": "skipped / switched source"})
                print(f"[page {i}] FAIL {page[:90]}: {exc}", file=sys.stderr)

        jobs = lib.mix_sources(jobs)[:limit]
        return lib.download_jobs(jobs, cand, previous=previous, workers=a.workers, preview_first=True,
                                 timeout=a.timeout, min_width=a.min_width, min_height=a.min_height)

    results = collect(a.page, 1)
    backups = list(dict.fromkeys(p for p in a.fallback or [] if p not in a.page))
    if backups and not any(row["ok"] for row in results):
        print("[fallback] no usable primary images; trying alternate pages")
        dead_ends.append({"pages": a.page, "error": "No usable primary images",
                          "action": "tried fallback pages", "fallback": backups})
        results.extend(collect(backups, len(a.page) + 1))
    if not results:
        print("No image URLs found. Check the page, Referer, or try another source "
              "(see references/sources.md).", file=sys.stderr)
        lib.write_manifest(out / "manifest.json", {
            "generated_at": lib.now_iso(), "profile": profile.get("name"),
            "sources": sources, "items": [], "sheets": [], "dead_ends": dead_ends})
        return 1

    items = []
    for r in results:
        item = {"id": r["id"], "url": r["url"], "source_page": r["source_page"],
                "source_index": r["source_index"], "ok": r["ok"]}
        item.update({k: r[k] for k in ("file", "width", "height", "sha256", "error",
                                     "page_image_url", "original_error", "referer", "resolution",
                                     "original_url", "preview_url") if r.get(k) is not None})
        items.append(item)

    ok = [r for r in results if r["ok"]]
    preview = _preview(a, results, out)
    lib.write_manifest(out / "manifest.json", {
        "generated_at": lib.now_iso(),
        "profile": profile.get("name"),
        "sources": sources,
        "minimum": {"min_width": a.min_width, "min_height": a.min_height},
        "items": items,
        **preview,
        "downloaded": len(ok),
        "total": len(results),
        "dead_ends": dead_ends,
    })
    print(f"[grab] {len(ok)}/{len(results)} valid images -> {cand}")
    print(f"[manifest] {out / 'manifest.json'}")
    if dead_ends:
        print(f"[dead ends] {len(dead_ends)} recorded; see manifest.json")
    return 0 if ok else 1


def cmd_sheet(a) -> int:
    directory = Path(a.dir).resolve()
    outdir = Path(a.out).resolve() if a.out else directory
    items = _load_sheet_items(directory)
    if not items:
        print(f"No images found in {directory}", file=sys.stderr)
        return 1
    paths = lib.contact_sheet(items, outdir, per=a.per, cols=a.cols)
    for p in paths:
        print(f"[sheet] {p}")
    print(f"[sheet] {len(items)} images")
    return 0


def cmd_quote(a) -> int:
    is_en = 0 if re.search(r"[\u4e00-\u9fff]", a.query) else 1
    params = {
        "action": "seek_all", "search_type": "text",
        "query": a.query.replace(" ", "_"), "pageNum": a.page,
        "title_filter": a.title, "tag_filter": "", "actor_filter": "",
        "area_filter": "", "year_filter": "", "director_filter": "",
        "is_en": is_en,
    }
    url = QUOTE_API + "?" + urllib.parse.urlencode(params)
    try:
        data = lib.fetch(url, referer="https://zhaotaici.cn/", timeout=a.timeout)
    except lib.FetchError as exc:
        print(f"[quote] source unavailable: {exc}", file=sys.stderr)
        print("Do not retry in a loop. Verify the line another way and switch source.",
              file=sys.stderr)
        return 1
    payload = json.loads(data.decode("utf-8", "ignore"))
    hits = payload.get("items") or []
    print(f"pages={payload.get('pageTotal')}  is_en={is_en}  hits={len(hits)}")
    for it in hits[:a.limit]:
        title = (it.get("subTableItem") or {}).get("title", "")
        sentence = it.get("sentence") or {}
        sub = sentence.get("json_sub_item") or {}
        print(f"  sub_id={sentence.get('sub_id')} start_ms={sub.get('start')} "
              f"[{title[:34]}] zh={str(sub.get('zh', ''))[:44]!r} "
              f"en={str(sub.get('en', ''))[:44]!r}")
    print("Fact-check the line before searching for a frame (references/fact-check.md).")
    if a.json:
        lib.write_manifest(Path(a.json), {"query": a.query, "title": a.title,
                                          "is_en": is_en, "items": hits[:a.limit]})
    return 0


def _ms_page(slug: str, page: int, timeout: float) -> str:
    return lib.fetch(f"{MS_BASE}/{slug}/page/{page}",
                     referer=MS_BASE + "/", timeout=timeout).decode("utf-8", "ignore")


def cmd_frames(a) -> int:
    try:
        text = _ms_page(a.slug, a.page, a.timeout)
    except lib.FetchError as exc:
        print(f"[frames] {exc}", file=sys.stderr)
        return 1
    nums = sorted({int(n) for n in re.findall(
        r"caps2\.b-cdn\.net/[^\"'\s<>]*?-(\d+)\.jpg", text)})
    m = re.search(r'(https://caps2\.b-cdn\.net/[^\s"\'<>]*?)-\d+\.jpg', text)
    if not nums or not m:
        print("No frame template found; the gallery markup may have changed. "
              "Check references/sources.md.", file=sys.stderr)
        return 1
    gallery = f"{MS_BASE}/{a.slug}/page/{a.page}"
    tmpl = m.group(1) + "-{}.jpg?class=thumbnail"
    jobs = [{"id": str(n), "url": tmpl.format(n), "source_page": gallery,
             "referer": MS_BASE + "/"} for n in nums]
    # Pair frame numbers only with full URLs actually present on this page.
    full = {str(int(n)): url for url, n in re.findall(
        r'(https://i0\.wp\.com/imgs\.screencaps\.us/[^"\s<>]*?-(\d+)\.jpg\?ssl=1)', text)}
    for job in jobs:
        if job["id"] in full:
            job["preview_url"] = job["url"]
            job["url"] = full[job["id"]]
    out = Path(a.out).resolve()
    profile = lib.load_profile(a.profile)
    previous = lib.archive_run(out)
    results = lib.download_jobs(jobs, out / "candidates", previous=previous, preview_first=True,
                                workers=a.workers,
                                timeout=a.timeout, min_width=a.min_width,
                                min_height=a.min_height)
    for row in results:
        if row["id"] not in full:
            row.update(resolution="preview", preview_url=row["url"])
    ok = [r for r in results if r["ok"]]
    print(f"[frames] page {a.page}: {len(nums)} frame numbers, {len(ok)} downloaded")
    preview = _preview(a, results, out)
    lib.write_manifest(out / "manifest.json", {
        "generated_at": lib.now_iso(), "source_page": gallery, "profile": profile.get("name"),
        "minimum": {"min_width": a.min_width, "min_height": a.min_height},
        "items": results, **preview, "dead_ends": []})
    return 0 if ok else 1


def cmd_full(a) -> int:
    try:
        text = _ms_page(a.slug, a.page, a.timeout)
    except lib.FetchError as exc:
        print(f"[full] {exc}", file=sys.stderr)
        return 1
    m = re.search(r'(https://i0\.wp\.com/imgs\.screencaps\.us/[^\s"\'<>]*?)-\d+\.jpg\?ssl=1', text)
    if not m:
        print("Full-size template not found on the gallery page.", file=sys.stderr)
        return 1
    url = m.group(1) + f"-{a.number}.jpg?ssl=1"
    try:
        data = lib.fetch(url, referer=MS_BASE + "/", timeout=a.timeout)
    except lib.FetchError as exc:
        print(f"[full] {exc}", file=sys.stderr)
        return 1
    if lib.validate_image(data, 1000, 500) is None:
        print("[full] response is not a valid high-resolution image", file=sys.stderr)
        return 1
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"full_{a.number}.jpg"
    dest.write_bytes(data)
    with Image.open(dest) as im:
        print(f"[full] {dest} {im.size}  {url}")
    return 0


def cmd_crop(a) -> int:
    src = Path(a.image)
    if not src.is_file():
        print(f"No such image: {src}", file=sys.stderr)
        return 1
    dest = Path(a.output) if a.output else src.with_name(src.stem + "_clean.jpg")
    original = _open_rgb(src)
    if not 0 < a.bottom < original.height:
        raise ValueError("Crop must remove fewer rows than the image height and at least one row.")
    result = lib.crop_bottom(original, a.bottom)
    step = f"cropped {a.bottom}px bottom"
    if a.for_subtitle_removal:
        step += " for subtitle removal"
    lib.save_edit(src, dest, result, step, quality=92)
    print(f"[crop] {dest} {result.size} (removed {a.bottom}px from bottom)")
    print("Re-open it visually: some films place subtitles higher.")
    return 0


def cmd_subtitle(a) -> int:
    src = Path(a.image)
    if not src.is_file():
        print(f"No such image: {src}", file=sys.stderr)
        return 1
    dest = Path(a.output) if a.output else src.with_name(src.stem + "_subtitled.png")
    result = lib.composite_subtitle(_open_rgb(src), a.text,
                                    second_line=a.second_line, font_path=a.font)
    lib.save_edit(src, dest, result, lib.SUBTITLE_COMPOSITED)
    print(f"[subtitle] {dest} {result.size}")
    print("LABEL AS COMPOSITED: this subtitle is not present in the original frame.")
    if a.note:
        print(f"[note] {a.note}")
    print('Set edited_file in picks.json to the output path relative to the workspace.')
    return 0


def cmd_review(a) -> int:
    work = Path(a.work)
    if not work.is_dir():
        raise ValueError("Missing workspace")
    if a.stage != "reset" and not a.picks:
        raise ValueError("--picks is required")
    picks = json.loads(Path(a.picks).read_text(encoding="utf-8")) if a.picks else {}
    if a.stage == "select" and a.reply:
        gallery.check_reply(work, a.reply, picks)
    lib.review(work, picks, a.stage, a.reply)
    print(f"[review] {a.stage} recorded")
    return 0


def cmd_deliver(a) -> int:
    profile = lib.load_profile(a.profile)
    work = Path(a.work)
    if not work.is_dir():
        print(f"No such workspace: {work}", file=sys.stderr)
        return 1
    result = lib.deliver(work, Path(a.picks), profile, Path(a.out))
    print(f"[deliver] {result['selected']} selected -> {Path(a.out).resolve()}")
    if result["all_candidates"]:
        print(f"[deliver] all {result['all_candidates']} candidates kept in all-candidates/")
    else:
        print(f"[deliver] candidates are untouched in {work / 'candidates'} "
              "(minimal profile does not copy them; nothing was deleted)")
    print(f"[manifest] {result['manifest']}")
    for warning in result["warnings"]:
        print(f"[warn] {warning}", file=sys.stderr)
    if profile["rules"].get("human_picks"):
        print("Editor confirmation verified before delivery.")
    return 0


def cmd_rules(a) -> int:
    profile = lib.load_profile(a.profile)
    print(f"profile: {profile.get('name')}  ({profile.get('description', '')[:80]})")
    for key, value in profile["rules"].items():
        print(f"  {key:<30} {json.dumps(value, ensure_ascii=False)}")
    print("\nhard rules (cannot be disabled): " + ", ".join(lib.HARD_RULE_KEYS))
    print("plus: no file deletion, no invented URLs, provenance on every delivery")
    return 0


def cmd_verify(a) -> int:
    """Offline environment + pipeline check. Never touches the network."""
    print(f"Pillow: {__import__('PIL').__version__}")
    font = lib.load_font(28)
    print(f"font: {getattr(font, 'path', 'built-in') or 'built-in'}")
    for name in ("minimal", "manual", "editorial-wechat"):
        profile = lib.load_profile(lib.ROOT / "profiles" / f"{name}.json")
        print(f"profile {name}: ok ({profile['rules']['deliver_layout']})")
    with tempfile.TemporaryDirectory(prefix="movie-still-finder-verify-") as tmp:
        root = Path(tmp)
        im = Image.new("RGB", (640, 360), (70, 90, 120))
        for n in range(3):
            shifted = Image.new("RGB", (640, 360), (70 + n * 30, 90, 120))
            shifted.save(root / f"f{n}.jpg", quality=85)
        sheets = lib.contact_sheet([(f"f{n}", im) for n in range(3)], root, per=2)
        assert len(sheets) == 2, "contact sheet pagination failed"
        assert lib.crop_bottom(im, 100).size == (640, 260), "crop failed"
        assert lib.crop_ratio(im, 2.35, 0.42).height < 360, "ratio crop failed"
        sub = lib.composite_subtitle(im, "verify", second_line="確認")
        assert sub.size == (640, 360), "subtitle compositing failed"
        urls = lib.extract_image_urls(
            '<img src="https://example.com/a.jpg"><img data-src="https://mmbiz.qpic.cn/x">',
            "https://example.com/")
        assert len(urls) == 2, "URL extraction failed"
    print("PASS: offline pipeline (extraction, sheet, crop, subtitle, profiles)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="still.py",
        description="Find, prepare and deliver sourced film stills. No login, no keys.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("probe", help="check which public sources are reachable")
    p.add_argument("--host", action="append", help="extra URL to probe (repeatable)")
    p.add_argument("--timeout", type=float, default=8)
    p.add_argument("--json", help="write results to a JSON file")
    p.add_argument("--only", action="store_true", help="check only supplied --host URLs")
    p.add_argument("--no-proxy", action="store_true", help="ignore app proxies; VPN/TUN may remain")
    p.set_defaults(func=cmd_probe)

    p = sub.add_parser("grab", help="extract + download candidates from page(s)")
    p.add_argument("--out", required=True, help="workspace directory")
    p.add_argument("--page", action="append", required=True, help="page URL (repeatable)")
    p.add_argument("--fallback", action="append", help="alternate page if no images pass (repeatable)")
    p.add_argument("--limit", type=_positive, help="override candidate limit per source round (18/40/84)")
    p.add_argument("--workers", type=int, default=10)
    p.add_argument("--timeout", type=float, default=20)
    p.add_argument("--referer", help="override Referer for page requests")
    p.add_argument("--image-referer",
                   help="override Referer for image CDN requests (default: site root)")
    p.add_argument("--min-width", type=int, default=400)
    p.add_argument("--min-height", type=int, default=250)
    _preview_options(p)
    p.add_argument("--profile", default=None)
    p.add_argument("--no-proxy", action="store_true", help="ignore app proxies; VPN/TUN may remain")
    p.set_defaults(func=cmd_grab)

    p = sub.add_parser("shortlist", help="make a preview of visually chosen IDs, without confirming")
    p.add_argument("work")
    p.add_argument("ids", nargs="+")
    p.add_argument("--mode", choices=lib.MODES)
    p.add_argument("--tag", action="append",
                   help="visual review: ID=clean or ID=subtitles,logo,promo,collage,uncertain")
    p.add_argument("--zh", action="store_true", help="Chinese gallery and tags (CJK font needed for image labels)")
    p.add_argument("--brief", help="agent visual notes and ranking JSON")
    p.add_argument("--no-proxy", action="store_true", help="ignore app proxies during original fetch")
    p.set_defaults(func=cmd_shortlist)

    p = sub.add_parser("sheet", help="regenerate numbered contact sheet(s) from a folder")
    p.add_argument("dir")
    p.add_argument("--out", default=None)
    p.add_argument("--per", type=int, default=42)
    p.add_argument("--cols", type=int, default=6)
    p.set_defaults(func=cmd_sheet)

    p = sub.add_parser("quote", help="line -> film + millisecond timestamp")
    p.add_argument("query")
    p.add_argument("--title", default="")
    p.add_argument("--page", type=int, default=0)
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--timeout", type=float, default=20)
    p.add_argument("--json", default=None)
    p.set_defaults(func=cmd_quote)

    p = sub.add_parser("frames", help="frame-by-frame gallery thumbnails + sheet")
    p.add_argument("slug")
    p.add_argument("page", type=int)
    p.add_argument("--profile", default=None)
    p.add_argument("--out", default="out")
    p.add_argument("--workers", type=int, default=10)
    p.add_argument("--timeout", type=float, default=20)
    p.add_argument("--min-width", type=int, default=400)
    p.add_argument("--min-height", type=int, default=250)
    _preview_options(p)
    p.set_defaults(func=cmd_frames)

    p = sub.add_parser("full", help="download one high-resolution frame by number")
    p.add_argument("slug")
    p.add_argument("page", type=int)
    p.add_argument("number", type=int)
    p.add_argument("--out", default="out")
    p.add_argument("--timeout", type=float, default=30)
    p.set_defaults(func=cmd_full)

    p = sub.add_parser("crop", help="remove burned-in subtitles / watermark at bottom")
    p.add_argument("image")
    p.add_argument("--bottom", type=int, default=100)
    p.add_argument("--for-subtitle-removal", action="store_true",
                   help="record the purpose of the crop; verify the result visually")
    p.add_argument("-o", "--output", default=None)
    p.set_defaults(func=cmd_crop)

    p = sub.add_parser("subtitle", help="composite a labelled subtitle onto a frame")
    p.add_argument("image")
    p.add_argument("text")
    p.add_argument("-o", "--output", default=None)
    p.add_argument("--second-line", default=None)
    p.add_argument("--font", default=None, help="path to a TTF/TTC font (CJK)")
    p.add_argument("--note", default=None)
    p.set_defaults(func=cmd_subtitle)

    p = sub.add_parser("review", help="record an editor decision from chat")
    p.add_argument("work")
    p.add_argument("stage", choices=["select", "edits", "reset"])
    p.add_argument("--picks")
    p.add_argument("--reply", default="")
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("deliver", help="copy picks + provenance; never delete candidates")
    p.add_argument("work")
    p.add_argument("--picks", required=True)
    p.add_argument("--out", default="delivery")
    p.add_argument("--profile", default=None)
    p.set_defaults(func=cmd_deliver)

    p = sub.add_parser("rules", help="show the active profile's rules")
    p.add_argument("--profile", default=None)
    p.set_defaults(func=cmd_rules)

    p = sub.add_parser("verify", help="offline environment + pipeline check")
    p.set_defaults(func=cmd_verify)
    return ap


def main() -> int:
    args = build_parser().parse_args()
    if getattr(args, "no_proxy", False):
        urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
        print("Application proxy disabled for this process. VPN/TUN routing may still apply.")
    try:
        return int(args.func(args) or 0)
    except (ValueError, OSError) as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
