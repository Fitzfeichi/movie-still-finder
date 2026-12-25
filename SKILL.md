---
name: movie-still-finder
description: >-
  Find film and TV stills from a scene description, a feeling, or a line
  of dialogue, and deliver clean, sourced, numbered candidates for editorial use.
  Use when the user asks for 剧照 / 电影剧照 / 电视剧剧照 / 剧集截图 / 电影截图 / 影视截图 / 影片帧 / 文章配图 / 封面 /
  movie still / TV still / episode screenshot / film frame / screencap / "find a frame where ..." / "illustrate this
  paragraph", or wants to verify whether a quoted line really occurs in a film or TV series. Covers
  fact-checking, source scouting, batch download, numbered contact sheets,
  visual frame picking, cropping burned-in subtitles, and subtitle compositing.
  Agent-agnostic: no account, no API key, no browser login, no paid service.
  Requires Python 3.9+ and Pillow only. Meme lookup is an optional appendix.
license: MIT
metadata:
  version: "1.1.0"
  displayName: "Movie Still Finder"
  scope: agent-agnostic
  category: media
  author: Fitzfeichi
  tags:
    - movie-stills
    - film-screenshots
    - film-frames
    - screencaps
    - image-search
    - article-illustration
    - cover-art
    - agent-skill
    - claude-code
    - cursor
    - codex
  default_profile: profiles/minimal.json
---

# Movie Still Finder

[Chinese reading guide](SKILL.zh-CN.md) · [Getting started](README.md)

Turn "I need a still of two people sitting in silence after an argument" into a
real, sourced image file. Use an agent with access to the relevant tools.

## 1. Who does what

The agent interprets the request, checks the facts and finds actual pages.
The scripts fetch and process files. A person or vision model inspects the
images. The editorial profile reserves the final choice for the human.

```
request -> fact-check -> choose source -> batch-download candidates
        -> numbered contact sheet -> VISUAL frame picking -> high-res original
        -> crop subtitles / composite subtitle -> visual re-check
        -> delivery + source manifest
```

Two non-negotiable consequences:

- **The vision step cannot be skipped.** Guessing a frame from filenames or text
  alone fails. Show the contact sheet to a vision-capable model (or the human).
- **Fact-check first.** Widely repeated "facts" about films are often wrong (see
  `references/fact-check.md`). Verify the line / scene / episode before searching.

## 2. Quick start (minimal profile, the default)

```bash
python -m pip install -r requirements.txt
python scripts/still.py probe
python scripts/still.py grab --out ./work --page "https://movie-screencaps.com/avatar-2009/page/114" --image-referer "https://movie-screencaps.com/" --limit 40
```

Inspect `work/contact_1.jpg` and the other sheets. Rebuild if needed with
`python scripts/still.py sheet ./work/candidates --out ./work`.
Prepare `picks.json` from [the template](examples/sample-picks.json), replacing
the sample IDs and films. The following example assumes the editor wants
to crop 100 pixels from the bottom of `p1_02`. Inspect the crop before delivery.

```bash
python scripts/still.py crop ./work/candidates/p1_02.jpg --bottom 100 --for-subtitle-removal -o ./work/clean.jpg
python scripts/still.py deliver ./work --picks picks.json --profile profiles/minimal.json --out ./delivery
```

For an edited pick, set `edited_file` in picks.json relative to the work directory
(e.g. `clean.jpg` for `p1_02` above). Keep its .edit.json file. Omit the field for originals.

Always run `probe` first: source availability drifts. For a fully offline run,
see section D of `examples/quickstart.md`. `--image-referer` is normally the
site root, not the article URL.

For a line of dialogue, `quote` gives film + millisecond timestamp:

```bash
python scripts/still.py quote "I see you" --title Avatar
```

See [quickstart](examples/quickstart.md) for a walkthrough and `python scripts/still.py --help` for commands.

## 3. Decide the route before touching the network

| Request | First choice | Fallback |
|---|---|---|
| TV episode | Check the series, season and episode. Search illustrated recaps or reviews, then use `grab` on verified pages. | If the exact frame is unavailable, explain the gap and ask before substituting. |
| Scene / mood ("silence after a fight", "two people facing away") | Editorial article with captioned stills, or FilmGrab curated frames (`grab`) | Frame-by-frame gallery + visual picking |
| A quoted line / "the frame where X says Y" | `quote` → timestamp → frame gallery → `subtitle` (label as composited) | Screenshot with native subtitles from an editorial article |
| Needs wide, clean, subtitle-free cover art | FilmGrab curated frames | `crop` the bottom 95-100 px off a viewing screenshot |
| User has local video files | Optional local semantic search, see `references/optional-adapters.md` | — |
| Meme | Optional appendix, `references/meme-optional.md` | — |

Run `probe` first. It is free, needs no login, and tells you which sources are
403 / unreachable in your environment so you do not retry a dead host.

## 4. Rules that hold for every agent

1. **No credentials.** Do not ask for API keys, do not log in on the user's
   behalf, do not bypass paywalls or anti-bot protections. A 403 means "switch
   source", recorded in the run log.
2. **Download only URLs that were actually returned.** Never invent an image URL.
   A reachable page does not mean its image CDN is reachable: verify one image
   before trusting a whole gallery. If images 403 after one Referer correction,
   switch source — do not keep varying headers.
3. **Record provenance.** Every delivered image needs source page, direct image
   URL, film title/year, and whether any subtitle was cropped or composited.
   `grab` records URLs and dimensions. Supply verified film details in the pick list and check the final `manifest.json`.
4. **Mark composited subtitles.** If you add a subtitle that was not in the
   original frame, say so in the caption. Never present it as a native frame.
5. **Verify, don't assume, resolution** (>= 1000 px wide by default) and open the
   final file with a viewer before delivering.
6. **Respect the profile.** Behaviour beyond the above (human-in-the-loop
   selection, dual-folder delivery, mandatory fact-check, cover-crop preview) is
   controlled by `profiles/*.json`. Do not silently enable extra rules.

## 5. Profiles and human approval

Use `profiles/minimal.json` by default. It permits automatic selection after visual inspection. Use `profiles/editorial-wechat.json` for numbered previews, human decisions, fact-checking, subtitle and source annotations, all candidates and a 2.35:1 comparison sheet. See [profile fields](profiles/README.md).

1. Pass `--profile profiles/editorial-wechat.json` to `grab` or `frames` and `deliver`. Show numbered candidates and brief reasons. **Stop for the editor.** Resolve numbers against the actual sheet and clarify ambiguous placements.
2. If the editor wants more options or changes the brief, run `python scripts/still.py review ./work reset`. Keep the earlier candidates. Show more options or the full set and wait again.
3. Once the editor chooses, prepare `picks.json` with IDs, placements and any planned `edited_file` paths. Record the actual selection. Originals need only this confirmation.
4. For edits, create and show the final files. **Stop again.** Only record approval after a new, explicit reply. Reconfirm changed choices or changed previews before delivery.

These Bash examples use `$SELECTION_REPLY` and `$EDIT_REPLY` for the editor's actual replies. The agent transcribes those replies. The CLI checks consistency with the batch, choices and image files. Keep `review.json` private. Never invent approval.

```bash
python scripts/still.py rules --profile profiles/editorial-wechat.json
python scripts/still.py review ./work select --picks picks.json --reply "$SELECTION_REPLY"
# Only for edited files, after showing them and receiving approval
python scripts/still.py review ./work edits --picks picks.json --reply "$EDIT_REPLY"
python scripts/still.py deliver ./work --picks picks.json --profile profiles/editorial-wechat.json --out ./delivery
```

## 6. Reference index

Open only the guide needed for the current step.

| Guide | When to read it |
|---|---|
| [Workflow and acceptance](references/workflow.md) | Run all 12 steps and check the result |
| [Sources and queries](references/sources.md) | Select a gallery, check parameters or change sources |
| [Troubleshooting](references/pitfalls.md) | Look up failures by ID and symptom |
| [Image operations](references/image-ops.md) | Build previews, crop, set type and add subtitles |
| [Fact-checking](references/fact-check.md) | Verify dialogue, speakers, scenes and promotional images |
| [Delivery and provenance](references/delivery.md) | Understand picks, approvals, records and image permissions |
| [Memes](references/meme-optional.md) | Find an image for a joke or a turn in the text |
| [Optional adapters](references/optional-adapters.md) | Use a local video index or an authorised service |

## 7. Acceptance checklist

- [ ] The line / scene was fact-checked before searching
- [ ] A numbered contact sheet was looked at by a vision model or the human
- [ ] The final image opens correctly and matches the request, not just the query
- [ ] Source page + direct URL + film/year recorded in `manifest.json`
- [ ] Cropped / composited subtitles explicitly labelled
- [ ] Width >= 1000 px (or the deviation is stated)
- [ ] Dead hosts and workarounds recorded rather than silently retried
- [ ] Required selection and edit approvals recorded
- [ ] No candidate was deleted; intermediates retained

## 8. Scope limits

This skill finds and prepares images. It never publishes or edits the manuscript.
The editor chooses the final cover. See [delivery](references/delivery.md) for image rights.
