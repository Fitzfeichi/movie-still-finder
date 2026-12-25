---
name: movie-still-finder
description: >-
  Find film and TV stills from a scene description, a feeling, or a line
  of dialogue, and deliver sourced, numbered candidates for articles, social posts,
  presentations, covers and filmmaking references.
  Use when the user asks for 剧照 / 电影剧照 / 电视剧剧照 / 剧集截图 / 电影截图 / 影视截图 / 影片帧 / 文章配图 / 朋友圈剧照 / PPT 剧照配图 / 封面 / 影视创作参考 /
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

## 1. Start from the request

Read only the relevant guide below, in one language. Reuse verified facts and
existing previews for the same request. Recheck changed sources or uncertain claims.
Infer the intended use from the brief. Only ask about it in the same
clarification round if it would change the shortlist. Otherwise favor the
clearest match. Keep the user's subject, audience and explicit constraints
first. Rank suitable frames by use:

- Article: reinforce the paragraph's specific point or emotional turn.
- Social post: check whether the feeling reads at phone size without plot context.
- Presentation: identify a quiet area for text and check contrast from a distance.
- Cover: prioritize one recognizable focal point at thumbnail size. Check title
  placement and edge loss in the intended aspect ratio.
- Filmmaking reference: explain one visible choice in framing, lighting or
  color and how to recreate its effect. Avoid guessing equipment or intent.

For multiple uses, reuse the same verified pool and budget. Explain the best
fit and trade-off per use. Reuse a frame if appropriate. See [workflow](references/workflow.md)
for comparisons. Usage does not change the approval profile or authorize edits.

Before searching, use the brief and earlier answers. For a clear request
(such as a specific shot), start directly. For an open theme, ask once in
the user's language, only about missing choices that affect the search.
Wait for their reply before probing or downloading. Accept partial answers.

- Offer a visible action anyone can read, a reference that relies on knowing
  a story or character, or both (default). Offer unrestricted origin (default),
  Chinese, international or named works and formats.
- Include quick (3, fastest), standard (6, balanced) and deep (9, more variety)
  in the same prompt if unspecified. Never interrupt just to ask about mode.
  Ask optionally about readers only when cultural references are in scope.
- Offer “你直接帮我决定” / “Choose for me”. Fill unspecified choices with
  defaults, assume general readers and proceed. Keep explicit constraints and
  editorial approvals. Apply the chosen mode to grab, frames and shortlist.
- In mixed searches, aim for 3 of each in standard, split other targets
  roughly evenly, and adjust for quality without double-counting. Label each
  group. An obscure title can work visually. For references prefer stories
  familiar to the audience and explain the connection without assuming
  everyone knows it. See [examples](references/workflow.md).

Translate feelings into visible cues. For a named scene, speaker or line verify
the title, year, episode and wording first. Follow [fact-check](references/fact-check.md).

## 2. Search budget per illustration

| Mode | First sources | URLs per grab | Cells per sheet | Recommend |
|---|---|---:|---:|---:|
| quick | Best available source | 18 | 12 | 3 |
| standard (default) | Compare relevant sources | 40 | 24 | 6 |
| deep | Multiple sources and visual interpretations | 84 | 42 | 9 |

Use `--mode quick|standard|deep` on `grab` or `frames`. Modes are independent of
approval profiles. Explicit `--limit` (grab only) and `--per` override defaults.
Check only relevant pages with `python scripts/still.py probe --only --host URL`
(repeat `--host`). Test one image before a batch. A homepage can be misleading.
Run `python scripts/still.py grab --out ./work --page URL --mode standard`
with a real URL. Repeat `--page` for more sources. See [setup](README.md).

## 3. Search and preview

- Honor region, film/TV and animation constraints. Otherwise rank by audience
  and scene fit regardless of origin. Start with the local title plus 剧照 or the original title plus stills.
  Verify the year and version. Filter visually for the requested character
  and action. Add one term at a time only if needed. Drop it if results drift.
  Find a relevant alternative page for the same work (Sina, CCTV, The Paper
  or Douban photos). Pass it as `--fallback URL` on grab when available.
  See [sources](references/sources.md) for limits and quality checks.
- Quick favors a fast first match, standard compares independent sources,
  deep checks alternate titles and several scenes. Prefer actual frames.
  Read the nearby caption and context for each pick: reviews may show another
  film. Label promotional material separately as backup. Exclude posters,
  interviews and behind-the-scenes shots from frame counts. Never infer a
  specific episode or frame from the page title alone.

- Mood or TV episode: try captioned reviews or episode recaps. For covers try
  curated galleries. For dialogue use `quote`, verify hits, then locate the frame.
  Tell the user when an exact frame is unavailable. Ask before substituting.
- Look at `contact_1.jpg` first. It samples across pages and positions, excluding
  byte-identical repeats and moving similar shots later. Inspect subsequent sheets only if quality, diversity
  or coverage is insufficient. Try another source when necessary. For a precise
  scene, verify the match or exhaust relevant leads before reporting failure.
- Visually choose up to the target. Never pad weak results. Run e.g.
  `python scripts/still.py shortlist ./work p1_02 p2_03` with real IDs.
  After visual review add `--tag p1_02=clean --tag p2_03=subtitles,logo`
  using real IDs. Use clean only for an unobstructed shot, promo for publicity,
  collage for multiple panels, uncertain if unclear. Add `--zh` for Chinese.
  Use its URLs and `shortlist_1.jpg` instead of reading every manifest item.
  Show tags, size, source, scene context and relevance for each recommendation.
  Preserve visible marks in the notes. Separate promotional backups.
  Describe only these picks. Inspect full sizes for finalists or ambiguous details.
  Stop searching when enough verified choices fit. For all originals use
  `python scripts/still.py sheet ./work/candidates --out ./all-previews`.

## 4. Quality rules in every mode

No credentials, logins, paywall bypass or invented URLs. On a 403 switch source.
For an image check its Referer once. Record failed sources and workarounds.
Keep every candidate. Verify film/year, source page and image URL. Mark cropped
or composited subtitles. See [image operations](references/image-ops.md).
Reopen final images and check width (default 1000 px minimum).

## 5. Selection and delivery

Default `minimal.json` allows visual auto-selection. For editorial work pass
`--profile profiles/editorial-wechat.json` to grab/frames and deliver.
It adds human approval, all originals and a 2.35:1 comparison sheet.

1. Show numbered picks with reasons. **Wait for the editor.** Clarify ambiguous
   IDs and placements. For changed requests or more options, run
   `python scripts/still.py review ./work reset`, retain candidates and wait again.
2. Prepare [picks.json](examples/sample-picks.json) with real IDs, titles, placements
   and planned work-relative `edited_file` paths. Omit that field for originals.
   Record only actual selections via `review select`. Originals need no second reply.
3. For edits, keep the adjacent `.edit.json`, show results and **wait again**.
   Record explicit approval via `review edits`. Reconfirm changed selections or
   previews. Never invent replies. Keep `review.json` private. Commands and checks
   are in [delivery](references/delivery.md) and [quickstart](examples/quickstart.md).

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
