# Movie Still Finder

**What does it feel like to be twenty and unsure what comes next?**

Give your AI assistant a paragraph, a mood or a line of dialogue. It searches films and TV shows for real frames, shows you a numbered shortlist and explains how each image fits. You can start without a title in mind.

[简体中文](README.zh-CN.md) · [Search choices](#search-choices) · [Get started](#get-started)

## One idea, five uses

> Find an image for college students who feel unsure about their future. It should work even for readers who have never seen the film.

For an essay, a young man staring through a fish tank captures the pause before answering a difficult question. For a slide, moving the subject to the right leaves room for a headline.

![Chinese layout study showing an essay, a social post, an opening slide, a cover and a short film reference](examples/five-uses.png)

These mockups use one candidate pool. The skill supplies frames, recommendations and sources. The layouts show how a writer or designer might use them.

## Search choices

For an open request like “Find a still about rebellion”, the assistant asks about missing details together. If you already know the shot, it goes straight to the search.

| Choice | Options |
|---|---|
| How should the image read? | An immediately readable action, a reference to a familiar story, or both. For references, tell the assistant who will see it. |
| Any preferences? | Any region, Chinese or international titles, a particular film, series or animation. |
| How many picks? | Quick aims for 3, standard for 6 and deep for 9. Fewer if the remaining matches are weak. |
| Where will it go? | Article, social post, slide, cover or filmmaking reference. Asked only when it changes the shortlist. |

Say **“Choose for me”** to keep your stated preferences and fill in the rest. The default is a general audience, any region and six picks split roughly evenly between visual matches and cultural references.

**Want the final say?** Ask for the editorial profile. The assistant waits for your selection and shows any crops or added subtitles for approval. In the default profile it can choose after visual review.

## From a graduation essay to six choices

> Find a still about feeling lost around age twenty for an article aimed at college students. Prioritize well-known international films. Use standard mode and make the feeling obvious.

The request is specific enough to start. Click any still to see the source gallery.

| 01 · The Graduate | 02 · The Graduate |
|---|---|
| [![Behind the aquarium](examples/stills/aquarium.jpg)](https://film-grab.com/2011/02/22/the-graduate/) | [![On the way home](examples/stills/homecoming.jpg)](https://film-grab.com/2011/02/22/the-graduate/) |
| Behind the aquarium | On the way home |

| 03 · Good Will Hunting | 04 · The Graduate |
|---|---|
| [![Alone among books](examples/stills/room.jpg)](https://film-grab.com/2017/01/11/good-will-hunting/) | [![A suit and a blank wall](examples/stills/wall.jpg)](https://film-grab.com/2011/02/22/the-graduate/) |
| Alone among books | A suit and a blank wall |

| 05 · Lady Bird | 06 · The Graduate |
|---|---|
| [![Two friends on the floor](examples/stills/friends.jpg)](https://film-grab.com/2019/03/08/lady-bird/) | [![Watching the crowd](examples/stills/window.jpg)](https://film-grab.com/2011/02/22/the-graduate/) |
| Two friends on the floor | Watching the crowd |

**For a paragraph about being asked what comes next, choose the aquarium shot from The Graduate.** Benjamin has come home from college. Everyone around him is interested in his future, but his gaze settles on the fish tank.

> Use the first shot in the essay. Try the fourth as a wide cover with room for a title on the left.

You can also ask for a more contemporary campus setting. Earlier candidates stay available.

## Rebellion in a confrontation or a staircase?

| Visible conflict · Rebel Without a Cause | Shared reference · The Truman Show |
|---|---|
| [![Staircase confrontation](examples/stills/confrontation.jpg)](https://film-grab.com/2015/03/06/rebel-without-a-cause/) | [![Steps at the horizon](examples/stills/stairs.jpg)](https://film-grab.com/2013/10/31/the-truman-show/) |
| A young man turns toward his father, arm outstretched. The tension reads without dialogue. | Knowing Truman grew up on a set turns the walk toward the exit into a refusal to live by a script. |

For family conflict, the gestures in the first image carry the idea. For an essay about choosing your own future, try the second. A short caption helps readers unfamiliar with the film.

> The world he grew up in was a television set. Now he has found the exit.

## Three placements in a published WeChat essay

An essay about living without a reset button begins with game characters trapped in a loop and ends with the way memories soften pain. In an earlier editorial workflow the author chose three of nine candidates.

### Cover · Everything Everywhere All at Once

[![Cover · Everything Everywhere All at Once](examples/stills/rock.jpg)](https://film-grab.com/2022/11/11/everything-everywhere-all-at-once/)

A single rock on a cliff raises the question of what life would be like without choices. The original frame appears here. The delivered cover used a 2.35:1 crop.

### After paragraph five · The Truman Show

> As I passed them, I could hardly bear to look.

[![After paragraph five · The Truman Show](examples/stills/stairs.jpg)](https://film-grab.com/2013/10/31/the-truman-show/)

Truman reaches the edge of the set just as the essay moves from repeating game events to the question of living life over again.

### Closing image · The Turin Horse

> In the end, everything heavy will grow light.

[![Ending · The Turin Horse](examples/stills/tree.jpg)](https://film-grab.com/2015/05/14/the-turin-horse/)

The distant carriage and solitary tree leave space for the last line to linger.

## Looking for an episode or a line?

Ask for the speaker, episode and original subtitles to be checked. If the exact frame is unavailable, the assistant explains what it found and asks before substituting. Added subtitles are labeled.

You receive selected images and a source list with page links, image URLs and processing records. The editorial profile also includes the candidate set and a cover crop comparison.

## Get started

Place the entire `movie-still-finder` folder in your assistant's skills directory or ask it to read the folder's `SKILL.md`. Your assistant needs web search and local command execution. You or a vision model can inspect the images. The default workflow requires no gallery account or API key.

Ask your assistant to install dependencies and run the offline check, or use Python 3.9+ in the project folder.

```bash
python -m pip install -r requirements.txt
python scripts/still.py verify
```

Look for `PASS: offline pipeline`. Live searches require internet access.

Click individual frames to visit the FilmGrab source galleries. Check usage rights before publishing. The [MIT code license](LICENSE) excludes film stills.
