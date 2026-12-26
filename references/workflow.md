# End-to-end workflow

Use minimal for visual auto-selection. “Let me pick” or “我自己选” means `--profile profiles/manual.json`. Reserve `--profile profiles/editorial-wechat.json` for explicit editorial delivery with all candidates and a 2.35:1 cover comparison. Choose before searching. Pass the same profile to grab/frames and deliver. Use an empty or new destination. Both human workflows require approval of selections and separate approval of edits.

Set top-level `placements` in brief.json from the request (article, cover, social, slide, reference). One use is preselected. Omit if unknown. Use `shortlist --zh` for Chinese. For copied gallery replies, split each use string on ` + ` into that pick’s `placements` array, preserving order and displayed wording, e.g. `["Slide", "Social post"]`. For free text, check IDs and uses against the current gallery. Never deliver a preview without its original.

[Simplified Chinese](workflow.zh-CN.md) · [Skill](../SKILL.md) · [Overview](../README.md)

Self-contained SOP. An agent that reads only this file and `SKILL.md` can run a
complete job. Other reference files add detail on demand.

## Local gallery

Write work/brief.json in the reader's language. Exclude wrong titles, conflicting
actions and near duplicates first. Use one card per real ID. Rate visible cues,
story fit and placement 0–2 (weak to strong). Weights are 5/3/2, ties keep input
order. Only for a unified article reuse a shared style and rate style_fit
(weight 2). Otherwise set unified to false and omit style and style_fit.
Keep scores internal. Include the visual or cultural group in the reason.

```json
{"title":"二十岁的迷茫","unified":true,"style":"低饱和，自然光",
 "cards":{"p1_02":{"film":"毕业生","context":"本杰明毕业后坐飞机回家。",
 "reason":"茫然的眼神适合放在被问起毕业打算的段落。",
 "visual":2,"context_fit":2,"use":2,"style_fit":1}}}
```

`python scripts/still.py shortlist ./work p1_02 --brief ./work/brief.json --tag p1_02=clean --zh`

Omit --zh for English. Use the same network options as grab. Check the
originals before linking gallery.html. Keep one folder per placement and
review the full sequence together before delivery.

## Comparing uses

For a young adult unsure about the future, compare a distracted gaze for an
article, a relatable gesture for social media, negative space for a slide,
a clear face for a cover and a figure dwarfed by a room for a shot reference.
Keep candidate IDs, links and visible marks. Check actual target dimensions
when given. State assumptions for layout previews. Search again only for
a missing fit. Keep originals separate from any layout mockups.

## One short clarification when needed

For “Find a still about rebellion”, offer a visible act of defiance, a
recognizable character such as Nezha, or both. Ask about origin and scope
(quick 3, standard 6, deep 9) together. Readers are optional for references.
Allow “Choose for me” or a partial reply.

- “Chinese, quick, visual only” means up to three readable acts of defiance.
  Skip audience questions. Ordinary disagreement alone may miss the brief.
- “Choose for me” with no constraints means general readers, any origin,
  three visual and three cultural picks. State this briefly and start.
- For an exact shot in deep mode, skip clarification and stop at a verified
  match. Nine is a target for open searches.

## Before you start: classify the request

| Type | First route | Fallback |
|---|---|---|
| Scene / mood | Editorial article with captioned stills, or curated frame gallery | Frame-by-frame library + visual page scanning |
| Quoted line | Public subtitle-seek endpoint -> timestamp -> frame library -> subtitle composite | Screenshot with native subtitle from an editorial article |
| Requires native burned-in subtitle | Editorial viewing screenshots | Clean frame + composited subtitle (label it) |
| Requires clean wide cover frame | Curated frame gallery | Crop bottom 95-100 px off a viewing screenshot |
| Local video files available | Optional local semantic index, see `optional-adapters.md` | — |

## Steps

**1. Align on the deliverable.** Real image files or links only? Native or
composited subtitles allowed? Are adjacent frames from the same scene OK?
Personal draft or public publication? How recognisable must the film be?
Do not assume — a wrong assumption here invalidates all later work.

**2. Fact-check.** For any specific line or scene, verify title, year,
episode/scene, original wording and speaker with 2-3 independent searches.
Widely repeated summaries are frequently wrong. See `fact-check.md`.

**3. Probe reachability.** `still.py probe` checks a configured subset of hosts with a short timeout. Record every non-200 result with a date.
A 403 is a decision to switch source, not a debugging challenge.

**4. Create a workspace.** `grab --out ./work` creates `candidates/`, keeps the
raw HTML, and writes `manifest.json`. Reuse of this directory archives prior candidates, HTML, sheets, manifest and review in `previous-*`. Keep intermediate files and use distinct names for edits. For editorial work pass `--profile profiles/editorial-wechat.json` to `grab` or `frames` and `deliver`.

**5. Search by meaning, not literal nouns.** Translate the paragraph's emotional
relationship into something a camera can show. Use several short queries in
parallel rather than one long sentence. Store result URLs as JSON so the run is
reproducible. Query templates: `sources.md`, `examples/sample-request.md`.

**6. Extract direct image URLs and download.** Use 10-12 workers with a 12-20 s
per-image timeout; 170 images downloaded serially will time out. **Validate in
memory** (`Image.open(BytesIO(data))`, check minimum dimensions) before writing
anything to disk — bad responses and decoration icons are common. Never invent
a URL; only download what a page actually returned.

**7. Build a numbered contact sheet.** 200-300 px cells, 12/24/42 cells per grab sheet by mode,
number printed under each cell, original aspect ratio preserved (do not crop
away subtitles in the preview). `still.py grab` and `still.py sheet` do this.

Start with the first page. Check the next only when needed. Use the current manifest's
`preview.pages` for IDs and `preview.duplicates` for repeated files. Run `shortlist`
on visually chosen IDs with the brief below for a local gallery. Never treat it as approval.
See [search budgets](../SKILL.md) for targets and stop rules.

**8. VISUAL PICK — cannot be skipped.** Inspect sheets internally and send the local gallery to the editor. Resolve "first row, second
column" against the actual sheet layout, never against filesystem order. In either human workflow, show reasons and wait for the user's selection.
Prepare picks with planned edit names. Use `review ./work select` with the actual reply.
For new options reset approval with `review ./work reset` and keep the old batch.

**9. Get the high-resolution original.** Find the full-size URL template in the
gallery page and substitute the frame number. Mind the `Referer` and CDN size
parameters. With curated galleries, adjacent numbers are often the same frame
at different resolutions — skip through the sheet rather than taking neighbours.

**10. Image processing** as needed: crop burned-in subtitles/watermarks, or
composite a subtitle. See `image-ops.md`. Always state in the output what was
done.

**11. Visual re-check of the single file.** People, orientation, residual text,
over-cropping, width >= 1000 px, file opens correctly.

If human approval is required, show changed files and wait for explicit approval
before `review ./work edits`. Originals need only the selection. See [delivery](delivery.md).

**12. Deliver + provenance + log.** `still.py deliver` writes selected images,
a manifest with source page / direct URL / film / processing steps, and — when
the active profile asks for it — the full candidate set and a cover comparison
sheet. Record dead hosts, workarounds and unresolved items with a date so the
next run starts smarter. See `delivery.md`.

## Acceptance checklist

- [ ] Line / scene fact-checked; no reliance on a secondary summary
- [ ] A numbered contact sheet was visually inspected
- [ ] Final image matches the *meaning* of the request, not just the query words
- [ ] Source page, direct URL, film title/year recorded
- [ ] Cropped / composited subtitles explicitly labelled
- [ ] Width >= 1000 px (or the deviation stated), file opens
- [ ] If several images: avoid two from the same film unless accepted
- [ ] Dead hosts, workarounds and unresolved items recorded
- [ ] Editorial selection and any changed previews confirmed where required
- [ ] No candidate deleted; intermediates retained

## Time-savers that are actually true

- Captions in editorial articles are a free, human-labelled "scene -> image"
  dataset. This is why the article route beats raw image search for mood requests.
- Curated frame galleries beat frame-by-frame libraries for covers: fewer,
  cleaner, wider frames.
- One retry is reasonable for a transient `502 Bad Gateway`. A `403` is not
  transient — switch source.
- If a source requires a signature, a token, or a logged-in browser, it is an
  optional adapter, not part of this pipeline.
