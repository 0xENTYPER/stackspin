---
name: stackspin
description: Turns a word, a logo, an icon or an avatar into a spinning fake-3D pixel object using sprite stacking, and exports a seamless GIF, an MP4, a still or a standalone viewer you can drag. Use when someone asks to "make my logo spin", for a "3D pixel logo", a "spinning 3D text" or "3D name", a "sprite stacked" or "voxel style" icon, a "spinning coin from my avatar", an "animated logo for my README or site", or wants a flat picture to look solid and rotate without a 3D engine.
---

# stackspin

One flat picture in, one solid spinning object out. The picture is extruded into voxels, cut into horizontal slices, and the slices are drawn bottom to top with a small lift per slice. Light stays fixed to the screen, so faces brighten and darken as the object turns.

Everything runs through `scripts/stackspin.py` (Python 3, Pillow, NumPy). No 3D engine, no image generator, no API key.

## Commands

```bash
python3 scripts/stackspin.py text  "ENTYPER" out.gif              # a word in chunky 3D letters
python3 scripts/stackspin.py image logo.png  out.gif out.html     # any PNG: logo, icon, avatar
python3 scripts/stackspin.py icon  heart     out.gif              # built-in: heart gem crown star potion bolt
```

Give one or more outputs after the input. The extension picks the format:

| Extension | Result |
| --- | --- |
| `.gif` | Seamless loop, one shared palette, real transparency with `--theme none` |
| `.mp4` | The loop three times over, through ffmpeg (for posting as video) |
| `.png` | One still frame |
| `.html` | One-file viewer: drag to turn and tilt, Spin / Rock / Hold, themes, Save PNG |

## Workflow

1. **Pick the command from what the user has.** A name or handle: `text`. A file: `image`. Nothing yet: `icon`, or draw a small pixel sprite with Pillow and pass it to `image`.
2. **Render a still first** (`out.png`) and look at it. Fix options before rendering the loop.
3. **Render the loop** and any other outputs in one call: `... out.gif out.mp4 out.html`.
4. **Look at the result** before handing it over (see "Checks").

## Options

| Option | Use |
| --- | --- |
| `--palette` | `text` only. `sunset` (default), `mint`, `ice`, `gold`, `candy`, `mono`. |
| `--theme` | Background. `ink` (dark, default), `paper` (cream), `none` (transparent, for READMEs and sites). |
| `--motion` | `spin` (full turn, default) or `rock` (swings side to side: text stays readable the whole time). |
| `--shape` | `slab` = flat faces with darker side walls (default for text and images). `puff` = swollen like a pillow (default for icons). |
| `--pose` | `stand` (upright, default) or `flat` (lying on the ground, seen from above: maps, badges, tiles). |
| `--depth` | Thickness in voxels. Leave it alone unless the object looks too thin or too fat. |
| `--grid` | `image` only. Longest side in voxels, default 48. Lower is chunkier, 64 keeps more detail. |
| `--round` | `image` only. Crop to a circle: turns an avatar into a coin. |
| `--solo` | `image` only. Keep only the largest connected shape: drops loose bits such as a signature, a stamp or a tagline. |
| `--elev` | Camera height in degrees. Default 24 standing, 52 flat. |
| `--seconds`, `--fps` | Length of one full turn or swing, default 4 seconds at 24 fps. Raise `--seconds` for a slower, calmer turn; a shorter loop means a smaller GIF. `--frames` sets an exact count instead. |
| `--size`, `--scale` | Render size before upscaling, and the integer upscale. Default 320x200 (text) or 240x240, times 2. |
| `--no-outline` | Drop the dark outline. |

## Choosing well

- **A word**: `text`, default slab. Use `--motion rock` when the word must stay readable (a logo on a site). Use `spin` for a showpiece. Short words look best: under about 10 characters. Lowercase is drawn as uppercase.
- **A logo with a transparent or flat background**: `image`. A flat background is removed automatically. Slab keeps the logo true; `--shape puff` makes it a soft sticker.
- **An avatar or photo**: `image --round` for a coin. Without `--round` it becomes a solid card. Photos are reduced to 16 colours, so expect a pixel-art look.
- **Tiny pixel art** (16 to 32 px): `image` keeps the pixels square and scales them up.
- **For a README or a site**: `--theme none` for a transparent GIF, or embed the `.html`.
- **For a video post**: write `.mp4` with `--scale 3`.

## Input rules for `image`

- PNG with transparency is best. Otherwise a single flat background colour that touches all four corners.
- Simple shapes and few colours. Thin lines under 2 voxels wide disappear; raise `--grid`.
- The silhouette is what becomes 3D. A logo that fills its whole square becomes a plain block: use `--round` or cut the background out first.

## Checks before you say it is done

- You rendered a still and looked at it: the picture is readable, nothing is clipped at the frame edge.
- The object reads as solid: side walls are visible and darker than the face.
- For `image`: the background is gone. If a pale box remains around the logo, the background was not flat; cut it out and rerun.
- The loop is seamless by construction: frames step by 1/frames of the cycle. Do not add a duplicate last frame.
- GIF size: the default 4 second loop at 480x480 is usually around 1 MB. If it is much larger, the input has too many colours.

## Limits

- The shape is an extrusion of one silhouette. It cannot make a car or a house with different front and side views.
- The back face is the mirrored front.
- Text uses one built-in 5x7 pixel font: Latin capitals, digits and `. ! ? - _ @ # : / +`. Other characters are drawn as a solid block. For any other typeface, render the word to a PNG and use `image`.
- The Python renderer is for stills and loops. For something interactive, use the `.html` viewer.
