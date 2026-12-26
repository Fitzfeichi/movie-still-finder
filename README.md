# Movie Still Finder

[简体中文](README.zh-CN.md) · [Search choices](#search-choices) · [Get started](#get-started)

[![CI](https://github.com/Fitzfeichi/movie-still-finder/actions/workflows/ci.yml/badge.svg)](https://github.com/Fitzfeichi/movie-still-finder/actions/workflows/ci.yml) ![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB) [![MIT](https://img.shields.io/badge/Code-MIT-blue)](LICENSE) [![Stars](https://img.shields.io/github/stars/Fitzfeichi/movie-still-finder)](https://github.com/Fitzfeichi/movie-still-finder/stargazers)

This project is free and open source. If it helps you find just the right still, [a ⭐ on GitHub](https://github.com/Fitzfeichi/movie-still-finder) is the best encouragement you can give its creator.

**What would you put under the line “So, what are you doing after graduation?”**

Give your AI assistant a paragraph, a feeling or a line of dialogue. Movie Still Finder finds real film and TV stills, explains why each one fits and links back to the source. No title needed.

> Find six stills for an article about feeling lost at twenty, written for college students. Favor well-known films from around the world. Make the feeling clear at a glance. Let me pick.

![Local gallery with the first three frames, scene notes, sources and placement controls](examples/gallery-en.png)

**I’d put the aquarium shot right below the question.** Benjamin is home from college. Everyone wants to know his plans. He stares through the glass at the fish. Even if you’ve never seen *The Graduate*, you can feel the silence.

Zoom in, choose one or more uses per frame and copy your choices back to chat. Or just say “Use the first shot in the essay and try the fourth as a cover with room for a title on the left.”

## One idea, five uses

> Find an image for college students who feel unsure about their future. It should work even for readers who have never seen the film.

For an essay, a young man staring through a fish tank captures the pause before answering a difficult question. For a slide, moving the subject to the right leaves room for a headline.

![Layout study showing an essay, a social post, an opening slide, a cover and a short film reference](examples/five-uses-en.png)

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

For multiple placements in one article, the assistant asks whether to keep a shared look or follow each section. One image with multiple alternatives skips this question.

**Who makes the call?** Say “Let me pick” to get a local gallery. It waits for your reply and sends nothing automatically. Review crops or added subtitles before delivery. You can also let the assistant choose after inspecting the images.

### Six frames for the graduation essay

The gallery above opens with three shots from *The Graduate* — the aquarium, the journey home and the view through a window. The next three take the essay in different directions.

| 04 · The Graduate | 05 · Good Will Hunting | 06 · Lady Bird |
|---|---|---|
| [![A suit and a blank wall](examples/stills/wall.jpg)](https://film-grab.com/2011/02/22/the-graduate/) | [![Alone among books](examples/stills/room.jpg)](https://film-grab.com/2017/01/11/good-will-hunting/) | [![Two friends on the floor](examples/stills/friends.jpg)](https://film-grab.com/2019/03/08/lady-bird/) |
| Space for a headline | Alone with your thoughts | Lost together |

<a id="rebellion"></a>

## Rebellion in a confrontation or a staircase?

| Visible conflict · Rebel Without a Cause | Shared reference · The Truman Show |
|---|---|
| [![Staircase confrontation](examples/stills/confrontation.jpg)](https://film-grab.com/2015/03/06/rebel-without-a-cause/) | [![Steps at the horizon](examples/stills/stairs.jpg)](https://film-grab.com/2013/10/31/the-truman-show/) |
| A young man turns toward his father, arm outstretched. The tension reads without dialogue. | Knowing Truman grew up on a set turns the walk toward the exit into a refusal to live by a script. |

For family conflict, the gestures in the first image carry the idea. For an essay about choosing your own future, try the second. A short caption helps readers unfamiliar with the film.

> The world he grew up in was a television set. Now he has found the exit.

<a id="story"></a>

## How three stills tell one story

What if life had a reset button? For a published personal essay, the writer chose three of nine stills. The cover poses the question, the second image marks a turning point, and the last gives the reader a moment to sit with the ending.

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

**Using Codex?** Run this in PowerShell or your terminal to install the skill for all your projects.

```bash
git clone https://github.com/Fitzfeichi/movie-still-finder.git "$HOME/.agents/skills/movie-still-finder"
```

With Git and Python 3.9+ installed, try this first prompt.

> Use movie-still-finder. Check and install any missing dependencies, then find a still for an article about graduation. Let me pick.

Using another assistant with web search and local tools? Ask it to read `SKILL.md` in the cloned folder.

Click individual frames to visit the FilmGrab source galleries. Check usage rights before publishing. The [MIT code license](LICENSE) excludes film stills.

Still looking for the right shot? [Share a public example](https://github.com/Fitzfeichi/movie-still-finder/issues) with the line you wanted to illustrate and what the results missed.
