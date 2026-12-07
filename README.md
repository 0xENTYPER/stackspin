# stackspin

An agent skill that turns a word, a logo or any picture into a spinning fake-3D pixel object. By [ENTYPER](https://entyper.dev) · [@entyper on X](https://x.com/entyper).

![The word STACKSPIN and six pixel icons spinning as solid 3D objects](media/showcase.gif)

One flat input, one command, one loop. No 3D engine, no image generator, no API key.

Works with Claude Code, Codex, Cursor, OpenCode, Gemini CLI and any agent that reads `SKILL.md`.

## Install

```bash
npx skills add 0xENTYPER/stackspin
```

Add `-g` to install for every project, or `-a claude-code` (or `codex`, `cursor`, ...) to pick an agent. Uses the [skills CLI](https://github.com/vercel-labs/skills).

Or copy `skills/stackspin` into your agent's skills folder (`~/.claude/skills/` for Claude Code, `~/.agents/skills/` for most others).

Needs Python 3 with Pillow and NumPy.

## Use

Ask your agent:

- "Make my name spin in 3D."
- "Turn logo.png into a spinning pixel logo with a transparent background for my README."
- "Make a spinning coin from my avatar."

## Made with it

<img src="media/entyper.gif" width="320" alt="A pixel-art bust in a cap and sunglasses turning as a solid 3D object">

My own avatar, cut out of its background and run through one command:

```bash
python3 skills/stackspin/scripts/stackspin.py image avatar.png bust.gif --grid 96 --size 320x320 --theme paper
```

Made something with it? Show me on [X](https://x.com/entyper).

## How it works

![One flat picture, cut into slices, stacked and lit](media/pipeline.png)

1. **One flat picture.** A word, a logo, an icon, an avatar.
2. **Cut into slices.** The picture is given thickness and cut into horizontal layers, one per image row.
3. **Stack, turn, light.** Layers are drawn bottom to top, each a little higher than the last. The light stays fixed to the screen, so faces brighten and darken as the object turns.

This is sprite stacking, the trick behind fake-3D pixel games, applied to a single input instead of a hand-made model.

## Run it yourself

```bash
S=skills/stackspin/scripts/stackspin.py

python3 $S text  "ENTYPER" name.gif                       # a word
python3 $S image logo.png  logo.gif --theme none          # transparent, for a README
python3 $S image me.png    coin.gif --round               # avatar to coin
python3 $S icon  heart     heart.gif heart.mp4 heart.html # several outputs at once
```

The output extension picks the format:

| Extension | Result |
| --- | --- |
| `.gif` | Seamless loop, real transparency with `--theme none` |
| `.mp4` | The loop as video, through ffmpeg |
| `.png` | One still frame |
| `.html` | One-file viewer, no dependencies, no network |

Main options: `--palette` (sunset, mint, ice, gold, candy, mono), `--theme` (ink, paper, none), `--motion` (spin, rock), `--shape` (slab, puff), `--pose` (stand, flat), `--round`, `--seconds` (length of one turn, default 4). The full list is in [`skills/stackspin/SKILL.md`](skills/stackspin/SKILL.md).

## The viewer

Any `.html` output is a single file. Open it from disk.

- Drag to turn and tilt.
- **Spin**, **Rock**, **Hold**.
- **Ink**, **Paper**, **Clear** backgrounds.
- **Save PNG** exports the frame, with transparency on Clear.

The browser and Python renderers use the same math.

## Limits

- The shape is one silhouette given thickness. It cannot make a car or a house with different front and side views.
- The back face is the mirrored front.
- Text uses one built-in pixel font: Latin capitals, digits and a few symbols. For another typeface, render the word to a PNG and use `image`.

## Test

```bash
python3 tests/check.py        # prints ok
python3 tools/make_media.py   # rebuilds the GIF and diagram above
```

## Related

[sprite-stacking](https://github.com/danielwh2/sprite-stacking) builds full models from four pixel-art views. stackspin is the one-input version: no model to draw.

## License

MIT
