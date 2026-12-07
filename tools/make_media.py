#!/usr/bin/env python3
"""Rebuild media/showcase.gif and media/pipeline.png.

    python3 tools/make_media.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "stackspin", "scripts"))
import stackspin as s  # noqa: E402

BG, HOT, DIM = (17, 16, 26), (255, 214, 102), (138, 135, 156)


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/System/Library/Fonts/Menlo.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def showcase(out, frames=96, fps=24):
    word = s.render_loop(s.build_model(s.text_sprite("STACKSPIN", "sunset"), None, "slab", "stand"),
                         (480, 128), 22, "ink", "spin", frames, scale=1)
    cells = []
    for i, name in enumerate(("heart", "gem", "crown", "star", "potion", "bolt")):
        model = s.build_model(s.icon_sprite(name), None, "puff", "stand")
        cells.append(s.render_loop(model, (160, 144), 24, "ink", "spin", frames, scale=1, start=-28 + i * 50))
    seq = []
    for f in range(frames):
        rows = [word[f]] + [np.concatenate([c[f] for c in cells[r * 3:r * 3 + 3]], axis=1) for r in range(2)]
        fr = np.concatenate(rows, axis=0)
        seq.append(np.repeat(np.repeat(fr, 2, axis=0), 2, axis=1))
    s.save_gif(seq, out, fps)


def pipeline(out):
    sprite = s.icon_sprite("heart")
    model = s.build_model(sprite, None, "puff", "stand")
    side, pad, head = 320, 36, 64
    # 1: the flat input
    k = side // max(sprite.shape[:2]) - 1
    flat = Image.new("RGB", (side, side), BG)
    big = Image.fromarray(sprite).resize((sprite.shape[1] * k, sprite.shape[0] * k), Image.NEAREST)
    flat.paste(big, ((side - big.width) // 2, (side - big.height) // 2), big)
    # 2: the slices, pulled apart
    Z, D, W = model["occ"].shape
    sl = Image.new("RGB", (side, side), BG)
    dr = ImageDraw.Draw(sl)
    picks = list(range(1, Z, 4))
    for n, z in enumerate(picks):
        y = side - 30 - n * ((side - 60) // len(picks))
        for d in range(D):
            for x in range(W):
                if model["occ"][z, d, x]:
                    c = tuple(int(v) for v in model["rgb"][z, d, x])
                    px, py = 40 + x * 5 + d * 2, y - d * 2
                    dr.rectangle([px, py, px + 4, py + 1], fill=c)
    # 3: stacked and lit
    fr = s.render_frame(model, -28, (160, 160), 24, "ink")
    lit = Image.fromarray(fr[..., :3]).resize((side, side), Image.NEAREST)
    panels = [("1  ONE FLAT PICTURE", "a word, a logo, an icon", flat),
              ("2  CUT INTO SLICES", "each image row becomes a layer", sl),
              ("3  STACK, TURN, LIGHT", "layers drawn bottom to top", lit)]
    im = Image.new("RGB", (pad + 3 * (side + pad) + 80, head + side + 56), BG)
    dr = ImageDraw.Draw(im)
    x = pad
    for i, (title, sub, p) in enumerate(panels):
        im.paste(p, (x, head))
        dr.rectangle([x - 1, head - 1, x + side, head + side], outline=(44, 42, 64))
        dr.text((x, 22), title, font=font(20), fill=HOT)
        dr.text((x, head + side + 16), sub, font=font(15), fill=DIM)
        x += side + pad
        if i < 2:
            cy = head + side // 2
            dr.polygon([(x - 8, cy - 14), (x + 22, cy), (x - 8, cy + 14)], fill=HOT)
            x += 40
    im.save(out)


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "media"), exist_ok=True)
    showcase(os.path.join(ROOT, "media", "showcase.gif"))
    pipeline(os.path.join(ROOT, "media", "pipeline.png"))
    print("wrote media/showcase.gif and media/pipeline.png")
