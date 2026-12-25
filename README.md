# Movie Still Finder

**Know the feeling you want to capture, but can't name a film or TV show that captures it?**

Give your AI assistant a paragraph, a feeling, or a line of dialogue. Movie Still Finder finds real frames from films and TV shows and puts them on a numbered preview sheet. Choose a frame and get it together with its source.

[简体中文](README.zh-CN.md) · [Get started](#get-started) · [Skill guide](SKILL.md)

**Tell the assistant where the image will go.** For an article, it looks for a moment that fits the paragraph. For a social post, it checks whether the mood comes across on a phone. Ask for space beside a slide title, a strong face on a cover, or a lighting and composition reference for your next shoot.

## Try this

> I'm writing about making up after an argument. Find a film or TV still for the cover. They're both still angry, but neither has left. I'd like a wide shot with no subtitles. Use the editorial profile and let me choose.

**Example choices** · You get numbered images when you run the skill. These descriptions illustrate how three different shots could fit the same story.

| Pick | What you might see | Where it fits |
|---|---|---|
| 01 | Two people at opposite ends of a bench, looking away | Cover. The space between them leaves room for a headline and shows the distance between them. |
| 02 | One person turns away from the table. The other slides a bowl of hot soup over. | The turning point. A small gesture comes before the apology. |
| 03 | Two people walking half a step apart under one umbrella | Closing image. They're still walking home together. |

Reply **“Use 01 for the cover and 02 after the second paragraph.”** Or try **“Keep these and show me a few more indoor scenes.”**

In editorial mode, picking an original is enough. If you ask for a crop or new subtitles, you see the edited image before approving it. You get your picks, all the original candidates in case you change your mind, and a source list.

## What else can I ask for?

- **A feeling** · “Find a shot for an essay about writing a thesis alone. One desk lamp on late at night, with the writer small in the frame.”
- **A scene** · “Find Truman climbing the blue stairs in *The Truman Show*. Include the original page.”
- **A TV episode** · “Find the scene in *The Long Season* where Wang Xiang shouts “Look ahead.” Check which episode it's in first.”
- **A quote** · “Check who actually says this line before looking for the frame. Tell me if you can't find the original subtitles.”

For TV shows, the assistant looks for stills in episode recaps and reviews. A gallery may lack the exact frame. The assistant should identify nearby scenes and added subtitles explicitly. Source links help you check where a still came from. Check image permissions separately before publishing.

## How many choices?

Ask for **quick** (3), **standard** (6, the default) or **deep** (9) per illustration. Your assistant checks more previews if needed and can return fewer good matches. All originals remain available.

## Get started

Place the entire `movie-still-finder` folder in your assistant's skills directory or point it to [SKILL.md](SKILL.md). Send the example above to try it.

Your assistant needs web search and local command execution. You or a vision model can inspect the images. The default search workflow requires no gallery account or API key.

<details>
<summary>First-time setup and offline check</summary>

The scripts need Python 3.9+ and Pillow. From the project folder, run these commands or ask your assistant to run them.

```bash
python -m pip install -r requirements.txt
python scripts/still.py verify
```

Look for `PASS: offline pipeline`. Live searches require internet access.

The default profile allows the assistant to select images after visual inspection. Ask for the editorial profile to choose for yourself. See [section 5 of the skill guide](SKILL.md).

</details>

<details>
<summary>Browse the guides</summary>

- Finding a frame · [Workflow](references/workflow.md) · [Sources](references/sources.md) · [Troubleshooting](references/pitfalls.md)
- Checking a pick · [Fact-checking](references/fact-check.md) · [Image operations](references/image-ops.md) · [Delivery and provenance](references/delivery.md)
- Other uses · [Memes](references/meme-optional.md) · [Local video and other tools](references/optional-adapters.md)

</details>

[Contributing](CONTRIBUTING.md) · [MIT code license](LICENSE) · No film or TV stills are bundled.
