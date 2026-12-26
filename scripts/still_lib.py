# -*- coding: utf-8 -*-
"""Portable building blocks for movie-still-finder.

Only the standard library and Pillow are used. No credentials, no machine
paths, no deletion. ``file://`` URLs are supported on purpose: they let the
offline test exercise the real download/extract pipeline without a network.
"""
from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import tempfile
import html as html_mod
import json
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROFILE = ROOT / "profiles" / "minimal.json"
HARD_RULE_KEYS = ("source_manifest", "subtitle_annotation_required", "record_dead_ends")
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".gif")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

# (label, probe URL, referer). Only public, login-free hosts.
PROBE_HOSTS = (
    ("sina", "https://news.sina.com.cn/", None),
    ("xinhua", "https://www.news.cn/", None),
    ("thepaper", "https://www.thepaper.cn/", None),
    ("douban", "https://movie.douban.com/", None),
    ("cctv", "https://tv.cctv.com/", None),
    ("film-grab", "https://film-grab.com/?s=Yi+Yi", None),
    ("movie-screencaps", "https://movie-screencaps.com/", "https://movie-screencaps.com/"),
    ("screencapsmovie", "https://www.screencapsmovie.com/", "https://www.screencapsmovie.com/"),
    ("zhaotaici", "https://zhaotaici.cn/", "https://zhaotaici.cn/"),
    ("sohu", "https://www.sohu.com/", None),
    ("weixin", "https://mp.weixin.qq.com/", "https://mp.weixin.qq.com/"),
    ("bing-images", "https://www.bing.com/images/search?q=film+still&mkt=en-US", None),
)

# Cross-platform font candidates. Nothing here contains a user directory.
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/msyh.ttc",
)

IMG_RE = re.compile(
    r'(?:[a-zA-Z][a-zA-Z0-9+.-]*:)?//[^\s"\'<>()\\]+?\.(?:jpg|jpeg|png|webp)'
    r'(?:\?[^\s"\'<>()\\]*)?', re.I)
QPIC_RE = re.compile(r'https?://mmbiz\.qpic\.cn/[^\s"\'<>()\\]+', re.I)


class FetchError(RuntimeError):
    """A source could not be read. A 403 is a decision to switch source."""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def fetch(url: str, referer: str | None = None, timeout: float = 20,
          retries: int = 1, max_bytes: int | None = None) -> bytes:
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", None) or 200
                if status >= 400:
                    raise FetchError(f"HTTP {status} for {url}")
                return resp.read(max_bytes) if max_bytes else resp.read()
        except urllib.error.HTTPError as exc:
            # 403 / 404 / paywalls are not transient: fail immediately.
            raise FetchError(f"HTTP {exc.code} for {url}") from exc
        except FetchError:
            raise
        except Exception as exc:  # noqa: BLE001 - network errors are reported, not swallowed
            last = exc
            if attempt >= retries:
                break
    raise FetchError(f"{url}: {last}")


def check_page(data: bytes) -> None:
    head = data[:32768].decode("utf-8", "ignore")
    title = re.search(r"<title\b[^>]*>(.*?)</title>", head, re.I | re.S)
    if title and re.search(r"安全验证|验证码|bot verification|checking your browser|just a moment|captcha", title[1], re.I):
        raise FetchError("Verification page; switch source")
    if not data.strip():
        raise FetchError("Empty page")


def probe(hosts=PROBE_HOSTS, timeout: float = 8) -> list[dict]:
    def check(host):
        name, url, referer = host
        try:
            data = fetch(url, referer=referer, timeout=timeout, retries=0, max_bytes=32768)
            check_page(data)
            return {"name": name, "url": url, "status": 200, "bytes": len(data), "ok": True}
        except FetchError as exc:
            m = re.search(r"HTTP (\d+)", str(exc))
            return {"name": name, "url": url, "status": int(m[1]) if m else 0,
                    "ok": False, "error": str(exc)}

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(check, hosts))


_NOISE = re.compile(r"/(?:icon|titlepic)/|/view/photo/(?:s|sqxs)/|/(?:ewm|qr[-_]?code|zxcode|"
                    r"logo|sharelogo|avatar|icon|apple-touch-icon|ajax_loader)[^/]*$", re.I)


class _PageImages(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base = base
        self.links = {}

    def add(self, raw, label=""):
        if not raw or raw.startswith("data:"):
            return False
        try:
            url = urllib.parse.urljoin(self.base, raw.strip()).split("#", 1)[0]
            parts = urllib.parse.urlsplit(url)
        except ValueError:
            return False
        if parts.scheme not in ("http", "https") and not (
                parts.scheme == "file" and self.base.startswith("file:")):
            return False
        path = parts.path
        if not (path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or parts.hostname == "mmbiz.qpic.cn"):
            return False
        if _NOISE.search(path) or "/photo-gallery/thumb/" in path:
            return False
        url = url.replace(" ", "%20")
        backup = bool(re.search(r"海报|定妆|宣传照|幕后|poster|promo|behind.the.scenes", label + path, re.I))
        self.links.setdefault(url, backup)
        return True

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        label = attr.get("alt") or attr.get("title") or ""
        if tag == "a":
            self.add(attr.get("href"), label)
        elif tag == "img":
            for key in ("data-src", "data-original", "data-lazy-src", "src"):
                if self.add(attr.get(key), label):
                    break


def extract_image_urls(text: str, base: str) -> list[str]:
    """Prefer article and gallery images over page metadata and incidental assets."""
    parser = _PageImages(base)
    parser.feed(text)
    parser.close()
    if not parser.links or urllib.parse.urlsplit(base).hostname in ("www.sohu.com", "m.sohu.com"):
        text = html_mod.unescape(text).replace("\\/", "/").replace("\\u002F", "/")
        for pattern in (QPIC_RE, IMG_RE):
            for match in pattern.finditer(text):
                parser.add(match[0])
    links = sorted(parser.links, key=parser.links.get)
    if urllib.parse.urlsplit(base).hostname == "k.sina.com.cn":
        # Article photos follow login icons, ads and author avatars on this site.
        links.sort(key=lambda url: (parser.links[url], sina_original(url) is None))
    return links


def extract_preview_map(text: str, base: str) -> dict[str, str]:
    """Use explicit FilmGrab HTML pairs only; never guess a thumbnail path."""
    host = urllib.parse.urlsplit(base).hostname or ""
    if host not in ("film-grab.com", "www.film-grab.com"):
        return {}

    class Pairs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.anchor = None
            self.pairs = {}

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "a":
                self.anchor = attrs.get("href")
            if tag != "img":
                return
            src = attrs.get("data-src") or attrs.get("src")
            variants = []
            for entry in attrs.get("srcset", "").split(","):
                bits = entry.strip().rsplit(None, 1)
                if len(bits) == 2 and re.fullmatch(r"\d+w", bits[1]):
                    variants.append((int(bits[1][:-1]), bits[0]))
            original = self.anchor
            preview = src if src and "/thumb/" in src else None
            if variants:
                variants.sort()
                original = original or variants[-1][1]
                usable = [entry for entry in variants[:-1] if entry[0] >= 240]
                preview = usable[0][1] if usable else preview
            if not original or not preview:
                return
            original = urllib.parse.urljoin(base, original).replace(" ", "%20")
            preview = urllib.parse.urljoin(base, preview).replace(" ", "%20")
            if (original != preview and all(
                    urllib.parse.urlsplit(url).scheme in ("http", "https") and
                    urllib.parse.urlsplit(url).path.lower().endswith(IMAGE_SUFFIXES)
                    for url in (original, preview))):
                self.pairs[original] = preview

        def handle_endtag(self, tag):
            if tag == "a":
                self.anchor = None

    parser = Pairs()
    parser.feed(text)
    parser.close()
    return parser.pairs


def validate_image(data: bytes, min_width: int = 400,
                   min_height: int = 250) -> tuple[Image.Image, tuple[int, int]] | None:
    """Validate entirely in memory. Only valid bytes are ever written to disk."""
    try:
        im = Image.open(BytesIO(data))
        im.load()
        if im.width < min_width or im.height < min_height:
            return None
        # Pillow warns when a P-mode image carrying byte transparency is
        # converted straight to RGB; go through RGBA to keep CLI output clean.
        if im.mode == "P" and "transparency" in im.info:
            im = im.convert("RGBA")
        return im.convert("RGB"), (im.width, im.height)
    except Exception:  # noqa: BLE001 - a bad response is simply not a candidate
        return None


def archive_run(work: Path) -> Path | None:
    """Keep previous grab/frames outputs together, outside the active candidate set."""
    work.mkdir(parents=True, exist_ok=True)
    outputs = [p for p in work.iterdir() if p.name in ("manifest.json", "candidates", "review.json", "gallery.html")
               or re.fullmatch(r"page_[0-9]+\.html|(?:contact|shortlist)_[0-9]+\.jpg", p.name)]
    if not outputs:
        return None
    previous = Path(tempfile.mkdtemp(prefix="previous-", dir=work))
    for path in outputs:
        path.rename(previous / path.name)
    return previous


def _cache_index(previous: Path | None) -> dict:
    if previous is None:
        return {}
    try:
        data = json.loads((previous / "manifest.json").read_text(encoding="utf-8"))
        return {r["id"]: r for r in data["items"] if r.get("ok")}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def sina_original(url: str) -> str | None:
    """Only expand known Sina resize paths with an embedded original filename."""
    parts = urllib.parse.urlsplit(url)
    if parts.hostname != "k.sinaimg.cn" or parts.scheme not in ("https", "http"):
        return None
    match = re.fullmatch(
        r"/n/(sinakd\w*/\d+/w\d+h\d+/\d{8}/[\w-]+\.(?:jpg|jpeg|png))"
        r"/w\d+d\d+q\d+cms\.jpg", parts.path, re.I)
    if match:
        return f"{parts.scheme}://n.sinaimg.cn/{match[1]}"
    return None


def download_jobs(jobs: list[dict], outdir: Path, workers: int = 10,
                  timeout: float = 20, min_width: int = 400,
                  min_height: int = 250,
                  previous: Path | None = None,
                  preview_first: bool = False) -> list[dict]:
    """Concurrent download with in-memory validation. Only verified previous results are reused."""
    index = _cache_index(previous)
    outdir.mkdir(parents=True, exist_ok=True)

    def one(job: dict) -> dict:
        dest = outdir / f"{job['id']}.jpg"
        old = index.get(job["id"], {})
        if preview_first:
            original_url = sina_original(job["url"]) or job["url"]
            preview_url = job.get("preview_url") or (job["url"] if original_url != job["url"] else None)
            if (previous and old.get("file") == dest.name and old.get("sha256")
                    and old.get("source_page") == job.get("source_page")
                    and (old.get("original_url") or old.get("url")) == original_url
                    and (old.get("resolution") != "preview" or old.get("url") == preview_url)):
                try:
                    data = (previous / "candidates" / dest.name).read_bytes()
                    checked = validate_image(data, 120, 70) if old.get("resolution") == "preview" else validate_image(data, min_width, min_height)
                    if hashlib.sha256(data).hexdigest() == old["sha256"] and checked:
                        dest.write_bytes(data)
                        return {**job, **old}
                except OSError:
                    pass
            if preview_url and preview_url != original_url:
                try:
                    data = fetch(preview_url, referer=job.get("referer"), timeout=timeout, retries=0)
                    checked = validate_image(data, min_width=120, min_height=70)
                    if checked:
                        _, (w, h) = checked
                        dest.write_bytes(data)
                        return {**job, "ok": True, "url": preview_url, "preview_url": preview_url,
                                "original_url": original_url, "resolution": "preview",
                                "file": dest.name, "width": w, "height": h,
                                "sha256": hashlib.sha256(data).hexdigest()}
                except FetchError:
                    pass  # A missing preview falls back to the normal original download.
        original = sina_original(job["url"])
        if original:
            job = {**job, "page_image_url": job["url"]}
        for url in ([original, job["url"]] if original else [job["url"]]):
            checked = None
            if (previous and old.get("file") == dest.name and old.get("url") == url
                    and old.get("source_page") == job.get("source_page") and old.get("sha256")):
                try:
                    data = (previous / "candidates" / dest.name).read_bytes()
                    if hashlib.sha256(data).hexdigest() == old["sha256"]:
                        checked = validate_image(data, min_width, min_height)
                except OSError:
                    pass
            if checked is None:
                try:
                    data = fetch(url, referer=job.get("referer"), timeout=timeout,
                                 retries=0 if original else 1)
                    checked = validate_image(data, min_width, min_height)
                    error = "invalid image or below minimum size"
                except FetchError as exc:
                    error = str(exc)
                if checked is None:
                    if url == original:
                        job["original_error"] = error
                        continue
                    return {**job, "ok": False, "error": error}
            job = {**job, "url": url}
            break
        _, (w, h) = checked
        dest.write_bytes(data)
        result = {**job, "ok": True, "file": dest.name, "width": w, "height": h,
                  "sha256": hashlib.sha256(data).hexdigest()}
        if preview_first and original and job["url"] != original:
            result.update(resolution="preview", original_url=original)
        return result

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(one, jobs))


def promote_candidates(work: Path, ids: list[str], timeout: float = 20,
                       min_width: int = 400, min_height: int = 250) -> dict:
    """Replace shortlisted previews with validated originals and update their manifest."""
    work = Path(work)
    path = work / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(manifest, ensure_ascii=False, sort_keys=True)
    by_id = {str(row["id"]): row for row in manifest["items"]}
    promoted, failed = [], {}
    for cid in dict.fromkeys(str(cid) for cid in ids):
        row = by_id.get(cid)
        if row is None:
            failed[cid] = "Unknown candidate"
            continue
        if row.get("resolution") != "preview":
            continue
        if not row.get("original_url"):
            failed[cid] = "No verified original URL; try another source"
            continue
        try:
            candidate = (work / "candidates" / str(row.get("file", ""))).resolve()
            candidates = (work / "candidates").resolve()
            if (not re.fullmatch(r"[\w-]+", cid) or candidate.parent != candidates
                    or candidate.name != f"{cid}.jpg" or not candidate.is_file()):
                raise FetchError("Invalid candidate path")
            if not row.get("sha256") or _digest(candidate) != row["sha256"]:
                raise FetchError("Candidate bytes changed; download again before promotion")
            data = fetch(row["original_url"], referer=row.get("referer"), timeout=timeout, retries=0)
            checked = validate_image(data, min_width, min_height)
            if checked is None:
                raise FetchError("Original is invalid or below minimum size")
            _, (w, h) = checked
            candidate.write_bytes(data)
            row.update(url=row["original_url"], resolution="original", width=w, height=h,
                       sha256=hashlib.sha256(data).hexdigest())
            row.pop("promotion_error", None)
            promoted.append(cid)
        except FetchError as exc:
            row["promotion_error"] = str(exc)
            failed[cid] = str(exc)
    if json.dumps(manifest, ensure_ascii=False, sort_keys=True) != before:
        write_manifest(path, manifest)
    return {"promoted": promoted, "failed": failed}


# Per illustration: recommended picks, first-pass page size, default grab URL limit.
MODES = {
    "quick": {"target": 3, "per": 12, "limit": 18},
    "standard": {"target": 6, "per": 24, "limit": 40},
    "deep": {"target": 9, "per": 42, "limit": 84},
}


def mix_sources(rows: list[dict]) -> list[dict]:
    """Interleave pages so one large gallery cannot consume the whole budget."""
    from itertools import zip_longest
    groups = {}
    for row in rows:
        groups.setdefault(row["source_page"], []).append(row)
    return [r for group in zip_longest(*groups.values()) for r in group if r]


def _overview(rows: list[dict], per: int) -> list[dict]:
    """Spread the first page across each gallery, then retain the unseen frames."""
    mixed = mix_sources(rows)
    if len(mixed) <= per:
        return mixed
    from collections import Counter
    slots = Counter(r["source_page"] for r in mixed[:per])
    groups = {}
    for row in mixed:
        groups.setdefault(row["source_page"], []).append(row)
    first = []
    for page, count in slots.items():
        group = groups[page]
        for i in range(count):
            first.append(group[(2 * i + 1) * len(group) // (2 * count)])
    shown = {r["id"] for r in first}
    return mix_sources(first) + [r for r in mixed if r["id"] not in shown]


def preview_batch(rows: list[dict], out: Path, mode: str, per: int | None, cols: int):
    """All originals remain addressable. Suppress only byte-identical previews."""
    settings = MODES[mode]
    per = per or settings["per"]
    seen, duplicates, unique = {}, {}, []
    for row in rows:
        if not row["ok"]:
            continue
        key = row["sha256"]
        if key in seen:
            duplicates[row["id"]] = seen[key]
        else:
            seen[key] = row["id"]
            unique.append(row)

    # Keep full-size buffers out of the preview list, even for long galleries.
    cells = []
    for row in _overview(unique, per):
        with Image.open(out / "candidates" / row["file"]) as im:
            im.thumbnail((240, 150))
            cells.append((row["id"], im.convert("RGB")))
    # Defer similar frames without losing their IDs or hiding originals.
    first, later, signatures = [], [], []
    for cid, thumb in cells:
        if len(first) < per:
            sig = thumb.resize((12, 8)).tobytes()
            ratio = thumb.width / thumb.height
            if not any(abs(ratio - r) < 0.04 and
                       sum(abs(a - b) for a, b in zip(sig, other)) < 3 * len(sig)
                       for r, other in signatures):
                signatures.append((ratio, sig))
                first.append((cid, thumb))
                continue
        later.append((cid, thumb))
    cells = first + later
    paths = contact_sheet(cells, out, per=per, cols=min(cols, per, len(cells))) if cells else []
    pages = [[cid for cid, _ in cells[i:i + per]] for i in range(0, len(cells), per)]
    info = {"mode": mode, "target": settings["target"], "pages": pages,
            "unique": len(cells), "duplicates": duplicates}
    return [p.name for p in paths], info


def contact_sheet(items: list[tuple[str, Image.Image]], outdir: Path,
                  prefix: str = "contact", cell: tuple[int, int] = (240, 150),
                  cols: int = 6, per: int = 42, label_h: int = 20,
                  label_font=None) -> list[Path]:
    """Numbered sheets. Aspect ratio is preserved; nothing is cropped away."""
    outdir.mkdir(parents=True, exist_ok=True)
    W, H = cell
    paths: list[Path] = []
    for start in range(0, len(items), max(1, per)):
        chunk = items[start:start + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * W, rows * (H + label_h)), (238, 238, 238))
        draw = ImageDraw.Draw(sheet)
        for k, (label, im) in enumerate(chunk):
            x, y = (k % cols) * W, (k // cols) * (H + label_h)
            thumb = im.convert("RGB")
            thumb.thumbnail((W, H))
            sheet.paste(thumb, (x + (W - thumb.width) // 2, y + (H - thumb.height) // 2))
            draw.text((x + 4, y + H + 2), str(label), font=label_font, fill=(10, 10, 10))
        p = outdir / f"{prefix}_{start // per + 1}.jpg"
        sheet.save(p, quality=88)
        paths.append(p)
    return paths


def load_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont:
    candidates = ([font_path] if font_path else []) + list(FONT_CANDIDATES)
    for path in candidates:
        if path and Path(path).is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except Exception:  # noqa: BLE001
                continue
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:  # noqa: BLE001
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def crop_bottom(im: Image.Image, px: int) -> Image.Image:
    return im.convert("RGB").crop((0, 0, im.width, max(1, im.height - px)))


def crop_ratio(im: Image.Image, ratio: float = 2.35,
               anchor: float = 0.42) -> Image.Image:
    im = im.convert("RGB")
    w, h = im.size
    if w / h > ratio:
        nw = int(h * ratio)
        x = (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = int(w / ratio)
    y = int((h - nh) * anchor)
    return im.crop((0, y, w, min(h, y + nh)))


def _centered_text(draw: ImageDraw.ImageDraw, text: str, y: int, width: int,
                   font, size: int) -> None:
    box = draw.textbbox((0, 0), text, font=font)
    x = (width - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=font, fill=(255, 255, 255),
              stroke_width=max(1, size // 14), stroke_fill=(0, 0, 0))


def composite_subtitle(im: Image.Image, text: str, second_line: str | None = None,
                       font_path: str | None = None,
                       gradient: int = 105) -> Image.Image:
    """White outlined text over a bottom gradient. Never a solid black band."""
    base = im.convert("RGBA")
    W, H = base.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    band = max(1, int(H * 0.22))
    for y in range(H - band, H):
        od.line([(0, y), (W, y)],
                fill=(0, 0, 0, int(gradient * ((y - (H - band)) / band))))
    base = Image.alpha_composite(base, overlay).convert("RGB")
    draw = ImageDraw.Draw(base)
    size = max(24, int(W * 0.028))
    font = load_font(size, font_path)
    main_y = H - int(size * (3.0 if second_line else 2.0))
    _centered_text(draw, text, main_y, W, font, size)
    if second_line:
        small_size = max(14, int(size * 0.55))
        small = load_font(small_size, font_path)
        _centered_text(draw, second_line, H - int(size * 1.7), W, small, small_size)
    return base


def load_profile(path: str | Path | None = None) -> dict:
    p = Path(path) if path else DEFAULT_PROFILE
    if not p.is_absolute() and not p.is_file():
        p = ROOT / p
    data = json.loads(p.read_text(encoding="utf-8"))
    rules = data.get("rules")
    if not isinstance(rules, dict):
        raise ValueError(f"{p}: missing 'rules' object")
    for key in HARD_RULE_KEYS:
        if not rules.get(key):
            raise ValueError(f"{p}: hard rule {key!r} cannot be disabled")
    if rules.get("human_picks") and rules.get("auto_finalize"):
        raise ValueError(f"{p}: human_picks requires auto_finalize=false")
    return data


def write_manifest(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _find_candidate(cand_dir: Path, cid: str) -> Path | None:
    for suffix in IMAGE_SUFFIXES:
        p = cand_dir / f"{cid}{suffix}"
        if p.is_file():
            return p
    return None


def build_cover_compare(selected: list[tuple[Path, str]], cfg: dict, out: Path) -> Path:
    ratio = float(cfg.get("ratio", 2.35))
    anchor = float(cfg.get("anchor", 0.42))
    W = int(cfg.get("output_width", 900))
    H = int(W / ratio)
    bar, gap = 40, 12
    sheet = Image.new("RGB", (W, len(selected) * (H + bar + gap)), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    font = load_font(18)
    for i, (path, label) in enumerate(selected):
        y = i * (H + bar + gap)
        im = crop_ratio(Image.open(path), ratio, anchor).resize((W, H), Image.LANCZOS)
        sheet.paste(im, (0, y))
        draw.rectangle((0, y + H, W, y + H + bar), fill=(250, 250, 250))
        draw.text((10, y + H + 10), label[:110], font=font, fill=(25, 25, 25))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    return out


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _edit_record(path: Path) -> dict:
    record = path.with_name(path.name + ".edit.json")
    if not path.is_file() or not record.is_file():
        raise ValueError(f"Missing edited image or edit record: {path}. Re-run crop or subtitle.")
    data = json.loads(record.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("output_sha256") != _digest(path):
        raise ValueError(f"Edited image does not match its record: {path}")
    if not isinstance(data.get("steps"), list) or not all(isinstance(s, str) for s in data["steps"]):
        raise ValueError(f"Invalid edit steps: {path}")
    return data


SUBTITLE_COMPOSITED = "subtitle composited"


def save_edit(src: Path, dest: Path, image: Image.Image, step: str, **options) -> None:
    """Keep the original identity through a chain of edits."""
    if src.resolve() == dest.resolve() or (dest.exists() and src.samefile(dest)):
        raise ValueError("Choose a different output file to preserve the original.")
    if dest.parent.name == "candidates" and dest.exists() and not dest.with_name(dest.name + ".edit.json").exists():
        raise ValueError("Cannot overwrite an original candidate.")
    if src.with_name(src.name + ".edit.json").exists():
        record = _edit_record(src)
    else:
        record = {"original_sha256": _digest(src), "steps": []}
    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, **options)
    record["steps"].append(step)
    record["output_sha256"] = _digest(dest)
    write_manifest(dest.with_name(dest.name + ".edit.json"), record)


def _selected_version(work: Path, original: Path, pick: dict) -> tuple[Path, list]:
    if "edited_file" not in pick:
        if pick.get("processed") not in (None, "", "none", [], ["none"]):
            raise ValueError(f"{original.name}: specify edited_file for a processed pick")
        return original, ["none"]
    relative = Path(str(pick["edited_file"]))
    edited = (work / relative).resolve()
    if relative.is_absolute() or work.resolve() not in edited.parents or edited.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError("edited_file must point to an image inside the workspace")
    record = _edit_record(edited)
    if record.get("original_sha256") != _digest(original) or not record.get("steps"):
        raise ValueError(f"{edited.name} does not match candidate {original.name}")
    return edited, record["steps"]


def _review_snapshot(work: Path, picks: dict, include_edits: bool) -> dict:
    """Bind the decision to the batch, choices, placements and actual image bytes."""
    manifest = work / "manifest.json"
    rows = json.loads(manifest.read_text(encoding="utf-8"))["items"]
    available = {str(row["id"]): row for row in rows if row.get("ok")}
    if not picks.get("picks"):
        raise ValueError("Select at least one candidate")
    snapshot = {"batch": _digest(manifest), "picks": picks, "originals": [], "edits": []}
    for pick in picks["picks"]:
        cid = str(pick.get("id", ""))
        row = available.get(cid)
        if not row or not re.fullmatch(r"[\w-]+", cid):
            raise ValueError(f"Unknown candidate: {cid}")
        if row.get("resolution") == "preview":
            raise ValueError(f"Candidate {cid} is a preview; fetch its original before approval")
        src = _find_candidate(work / "candidates", cid)
        if not src:
            raise ValueError(f"Missing candidate: {cid}")
        digest = _digest(src)
        if row.get("sha256", digest) != digest:
            raise ValueError(f"Changed candidate: {cid}")
        snapshot["originals"].append(digest)
        if include_edits and "edited_file" in pick:
            edited, steps = _selected_version(work, src, pick)
            snapshot["edits"].append([_digest(edited), steps])
    return snapshot


def review(work: Path, picks: dict, stage: str, reply: str = "") -> None:
    """Record the editor's reply locally or validate it before any delivery writes."""
    path = work / "review.json"
    if stage == "reset":
        write_manifest(path, {})
        return
    if stage != "check" and not reply.strip():
        raise ValueError("Wait for an explicit editor reply")
    if stage == "select":
        write_manifest(path, {"selection": _review_snapshot(work, picks, False),
                              "selection_reply": reply.strip(), "selected_at": now_iso()})
        return
    record = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    snapshot = _review_snapshot(work, picks, True)
    edits, snapshot["edits"] = snapshot["edits"], []
    if not record.get("selection_reply") or record.get("selection") != snapshot:
        raise ValueError("Selection confirmation required for this batch and picks")
    if stage == "edits":
        if not edits:
            raise ValueError("No edits to confirm")
        record.update(edits=edits, edits_reply=reply.strip(), approved_at=now_iso())
        write_manifest(path, record)
    elif edits and (not record.get("edits_reply") or edits != record.get("edits")):
        raise ValueError("Show the current edits and wait for edit confirmation")


def deliver(work: Path, picks_path: Path, profile: dict, out: Path) -> dict:
    """Copy picks into a delivery. Every candidate is kept; nothing is removed."""
    work, out = Path(work), Path(out)
    rules = profile["rules"]
    picks_data = json.loads(Path(picks_path).read_text(encoding="utf-8"))
    work_manifest_path = work / "manifest.json"
    work_manifest = json.loads(work_manifest_path.read_text(encoding="utf-8"))
    if not picks_data.get("picks"):
        raise ValueError("Select at least one candidate")
    needs_review = rules.get("human_picks") or not rules.get("auto_finalize", True)
    required = work_manifest.get("profile")
    if required in ("manual", "editorial-wechat") and not needs_review:
        raise ValueError(f"Use the {required} profile for this workspace")
    if needs_review:
        review(work, picks_data, "check")
    by_id = {item["id"]: item for item in work_manifest.get("items", []) if item.get("ok")}
    cand_dir = work / "candidates"

    def checked_file(cid):
        row = by_id.get(cid)
        if not row or not re.fullmatch(r"[\w-]+", cid):
            raise ValueError(f"Unknown candidate: {cid}")
        src = _find_candidate(cand_dir, cid)
        if (not src or src.name != row.get("file") or src.is_symlink()
                or _digest(src) != row.get("sha256")):
            raise ValueError(f"Changed candidate: {cid}")
        return src

    if rules.get("keep_every_candidate"):
        for cid in by_id:
            checked_file(cid)
    selected_dir = out / "selected"
    planned = []
    names = set()

    items, chosen_paths, warnings = [], [], []
    for pick in picks_data.get("picks", []):
        cid = str(pick["id"])
        if by_id.get(cid, {}).get("resolution") == "preview":
            raise ValueError(f"Candidate {cid} is a preview; fetch its original before delivery")
        src = checked_file(cid)
        src, processed = _selected_version(work, src, pick)
        name = pick.get("as") or src.name
        if Path(name).name != name or name.casefold() in names:
            raise ValueError(f"Invalid or duplicate delivery filename: {name}")
        names.add(name.casefold())
        planned.append((pick, cid, src, processed, name))

    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a new empty delivery folder to preserve earlier files")
    selected_dir.mkdir(parents=True, exist_ok=True)
    for pick, cid, src, processed, name in planned:
        dst = selected_dir / name
        shutil.copy2(src, dst)
        src_meta = by_id.get(cid, {})
        with Image.open(dst) as im:
            w, h = im.size
        if w < int(rules.get("min_width", 0)):
            warnings.append(f"{name}: width {w}px is below min_width {rules.get('min_width')}")
        items.append({
            "id": cid,
            "file": f"selected/{name}",
            "placements": pick.get("placements", []),
            "source_page": src_meta.get("source_page", pick.get("source_page", "unknown")),
            "source_image": src_meta.get("url", pick.get("source_image", "unknown")),
            "film": pick.get("film", "unknown"),
            "width": w,
            "height": h,
            "processed": processed,
            "edited_file": pick.get("edited_file"),
            "subtitle_composited": SUBTITLE_COMPOSITED in processed,
            "note": pick.get("note", ""),
        })
        chosen_paths.append((dst, f"{name} | {pick.get('note', '')}"))

    all_count = 0
    preview_candidates = []
    if rules.get("keep_every_candidate") and cand_dir.is_dir():
        all_dir = out / "all-candidates"
        for cid, entry in sorted(by_id.items()):
            f = cand_dir / entry["file"]
            is_preview = by_id.get(f.stem, {}).get("resolution") == "preview"
            m = re.match(r"p(\d+)_", f.name)
            sub = (out / "previews" if is_preview else all_dir) / (f"source_{int(m.group(1)):02d}" if m else "other")
            sub.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, sub / f.name)
            if is_preview:
                preview_candidates.append({"id": f.stem, "file": (sub / f.name).relative_to(out).as_posix(),
                                           "resolution": "preview", "original_url": by_id[f.stem].get("original_url")})
            else:
                all_count += 1

    cfg = rules.get("cover_crop_preview")
    compare = None
    if cfg and chosen_paths:
        compare = build_cover_compare(chosen_paths, cfg, out / "cover_compare.jpg")

    if rules.get("avoid_duplicate_films"):
        films = [i["film"] for i in items if i["film"] != "unknown"]
        if len(films) != len(set(films)):
            warnings.append("multiple picks come from the same film")

    manifest = {
        "generated_at": now_iso(),
        "profile": profile.get("name", "unknown"),
        "request": picks_data.get("request", ""),
        "layout": rules.get("deliver_layout", "single-folder"),
        "sources": work_manifest.get("sources", []),
        "items": items,
        "all_candidates_count": all_count,
        "preview_candidates": preview_candidates,
        "cover_compare": compare.name if compare else None,
        "dead_ends": work_manifest.get("dead_ends", []),
        "warnings": warnings,
    }
    write_manifest(out / "manifest.json", manifest)
    return {"selected": len(items), "all_candidates": all_count,
            "warnings": warnings, "manifest": out / "manifest.json"}
