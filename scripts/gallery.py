"""Local, self-contained selection page. Only the editor can send a decision."""
import base64
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def rank(ids, path, rows):
    """Use the agent's visual assessment, never URL or filename keywords."""
    brief = json.loads(Path(path).read_text(encoding="utf-8-sig")) if path else {}
    if not isinstance(brief, dict) or not isinstance(brief.get("cards", {}), dict):
        raise ValueError("Expected a brief object with cards keyed by candidate ID")
    placements = brief.get("placements", [])
    if (not isinstance(placements, list) or any(v not in
            ("article", "cover", "social", "slide", "reference") for v in placements)
            or len(set(placements)) != len(placements)):
        raise ValueError("Invalid requested placements")
    cards = brief.get("cards", {})
    if path and set(cards) != set(ids):
        raise ValueError("Provide visual notes for exactly the shortlisted IDs")
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated shortlist ID")
    unified = brief.get("unified", False)
    if not isinstance(unified, bool) or (unified and not brief.get("style")):
        raise ValueError("Specify a shared style when unified is true")
    for key in ("title", "style"):
        if key in brief and not isinstance(brief[key], str):
            raise ValueError("Invalid brief text")
    scores = {}
    for cid, card in cards.items():
        if not isinstance(card, dict) or not all(
                isinstance(card.get(k), str) and card[k].strip() for k in ("film", "context", "reason")):
            raise ValueError(f"Missing film, context or reason for {cid}")
        if card.get("sha256", rows[cid]["sha256"]) != rows[cid]["sha256"]:
            raise ValueError(f"Outdated notes for {cid}")
        weights = {"visual": 5, "context_fit": 3, "use": 2}
        if unified:
            weights["style_fit"] = 2
        if any(type(card.get(k)) is not int or not 0 <= card[k] <= 2 for k in weights):
            raise ValueError(f"Expected 0, 1 or 2 for each rating of {cid}")
        scores[cid] = sum(card[k] * w for k, w in weights.items())
    ids = sorted(ids, key=lambda cid: -scores.get(cid, 0))
    return ids, brief


def render(work, ids, rows, brief, tags, zh):
    cards = []
    for cid in ids:
        row = rows[cid]
        path = work / "candidates" / row["file"]
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != row["sha256"]:
            raise ValueError(f"Changed candidate: {cid}")
        page = row.get("source_page", "")
        if urlsplit(page).scheme not in ("https", "http"):
            page = ""
        note = brief.get("cards", {}).get(cid, {})
        cards.append(dict(id=cid, film=note.get("film", cid), reason=note.get("reason", ""),
                          context=note.get("context", ""), tag=tags.get(cid, ""), source=page,
                          size=f"{row['width']} × {row['height']}",
                          image=base64.b64encode(content).decode("ascii")))
    batch = hashlib.sha256((work / "manifest.json").read_bytes()).hexdigest()[:12]
    payload = dict(cards=cards, placements=brief.get("placements", []), zh=zh, title=brief.get("title"), batch=batch,
                   style=brief.get("style") if brief.get("unified") else "")
    template = Path(__file__).with_name("gallery.html").read_text(encoding="utf-8")
    dest = work / "gallery.html"
    dest.write_text(template.replace("__DATA__", json.dumps(payload, ensure_ascii=False)
                                     .replace("<", r"\u003c")), encoding="utf-8")
    return dest, batch


def check_reply(work, reply, picks):
    """Keep existing free-form chat approvals. Check structured replies when pasted."""
    lines = reply.strip().splitlines()
    if not lines or not lines[0].startswith(("选图批次 ", "Batch ")):
        return
    batch = hashlib.sha256((work / "manifest.json").read_bytes()).hexdigest()[:12]
    if lines[0].split()[-1] != batch:
        raise ValueError("Selection is from a different batch")
    ids = [re.search(r"\[([\w-]+)\] → ", line) for line in lines[1:]]
    if not ids or any(m is None for m in ids) or sorted(m[1] for m in ids) != sorted(
            str(p.get("id")) for p in picks.get("picks", [])):
        raise ValueError("Selection does not match the requested IDs")
    requested = {str(p["id"]): p.get("placements") for p in picks["picks"]}
    if len(requested) != len(ids):
        raise ValueError("Use one record per image")
    for match, line in zip(ids, lines[1:]):
        uses = line[match.end():].strip().split(" + ")
        if not all(uses) or requested[match[1]] != uses:
            raise ValueError("Copy the exact placements into each pick, in order")
