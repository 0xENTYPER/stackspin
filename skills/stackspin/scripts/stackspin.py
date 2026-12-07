#!/usr/bin/env python3
"""stackspin: turn a word, a logo or any picture into a spinning fake-3D object.

Sprite stacking from a single input. One file, Pillow + NumPy only.

    stackspin.py text  "ENTYPER" out.gif              a word in chunky 3D letters
    stackspin.py image logo.png  out.gif out.html     any PNG: logo, icon, avatar
    stackspin.py icon  heart     out.gif              built-in pixel icons

Give one or more outputs; the extension picks the format:
    .gif  seamless loop      .mp4  same, through ffmpeg
    .png  one still frame    .html standalone viewer you can drag
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------- look

THEMES = {
    "ink":   {"bg": (17, 16, 26),    "dot": (36, 34, 54),    "shadow": (9, 8, 15),      "outline": (8, 7, 14)},
    "paper": {"bg": (243, 236, 220), "dot": (224, 214, 194), "shadow": (212, 200, 178), "outline": (36, 28, 44)},
    "none":  {"bg": None,            "dot": None,            "shadow": None,            "outline": (20, 16, 30)},
}
PALETTES = {  # top to bottom of the letters
    "sunset": [(255, 214, 102), (255, 138, 76), (232, 62, 116)],
    "mint":   [(214, 255, 170), (72, 222, 150), (22, 150, 170)],
    "ice":    [(236, 250, 255), (120, 200, 255), (76, 110, 240)],
    "gold":   [(255, 244, 170), (255, 196, 60), (214, 120, 30)],
    "candy":  [(255, 170, 220), (200, 110, 255), (90, 90, 240)],
    "mono":   [(250, 250, 244), (206, 206, 214), (150, 150, 168)],
}
SHADOW_TINT = np.array([46, 26, 94], dtype=np.float32)
SKIN = 2
LIGHT = np.array([-0.45, -0.55, 0.70])   # toward the light: screen right, away from viewer, up
LIGHT = LIGHT / np.linalg.norm(LIGHT)

FONT = {
    "A": ".###.#...##...#######...##...##...#", "B": "####.#...##...#####.#...##...#####.",
    "C": ".###.#...##....#....#....#...#.###.", "D": "####.#...##...##...##...##...#####.",
    "E": "######....#....####.#....#....#####", "F": "######....#....####.#....#....#....",
    "G": ".###.#...##....#.####...##...#.###.", "H": "#...##...##...#######...##...##...#",
    "I": "#####..#....#....#....#....#..#####", "J": "..###...#....#....#....#.#..#..##..",
    "K": "#...##..#.#.#..##...#.#..#..#.#...#", "L": "#....#....#....#....#....#....#####",
    "M": "#...###.###.#.##.#.##...##...##...#", "N": "#...###..##.#.##..###...##...##...#",
    "O": ".###.#...##...##...##...##...#.###.", "P": "####.#...##...#####.#....#....#....",
    "Q": ".###.#...##...##...##.#.##..#..##.#", "R": "####.#...##...#####.#.#..#..#.#...#",
    "S": ".#####....#.....###.....#....#####.", "T": "#####..#....#....#....#....#....#..",
    "U": "#...##...##...##...##...##...#.###.", "V": "#...##...##...##...##...#.#.#...#..",
    "W": "#...##...##...##.#.##.#.###.###...#", "X": "#...##...#.#.#...#...#.#.#...##...#",
    "Y": "#...##...#.#.#...#....#....#....#..", "Z": "#####....#...#...#...#...#....#####",
    "0": ".###.#...##..###.#.###..##...#.###.", "1": "..#...##....#....#....#....#...###.",
    "2": ".###.#...#....#...#...#...#...#####", "3": "####.....#....#.###.....#....#####.",
    "4": "...#...##..#.#.#..#.#####...#....#.", "5": "######....####.....#....##...#.###.",
    "6": ".###.#....#....####.#...##...#.###.", "7": "#####....#...#...#...#....#....#...",
    "8": ".###.#...##...#.###.#...##...#.###.", "9": ".###.#...##...#.####....#....#.###.",
    ".": ".........................##...##...", "!": "..#....#....#....#....#.........#..",
    "?": ".###.#...#....#...#...#.........#..", "-": "...............#####...............",
    "_": "..............................#####", "@": ".###.#...##.####.#.##.####.....###.",
    "#": ".#.#..#.#.#####.#.#.#####.#.#..#.#.", ":": "......##...##.........##...##......",
    "/": "....#....#...#...#...#...#....#....", "+": ".......#....#..#####..#....#.......",
}

ICONS = {
    "heart": (["..###.....###..", ".#####...#####.", "#######.#######", "###############", "###############",
               "###############", ".#############.", "..###########..", "...#########...", "....#######....",
               ".....#####.....", "......###......", ".......#......."], {"#": (238, 66, 102)}),
    "star": ([".......#.......", ".......#.......", "......###......", "......###......", ".....#####.....",
              "###############", ".#############.", "..###########..", "...#########...", "...#########...",
              "..#####.#####..", "..####...####..", ".####.....####.", ".###.......###.", ".#...........#."],
             {"#": (255, 206, 72)}),
    "bolt": (["......#####.", ".....#####..", "....#####...", "...#####....", "..#####.....", ".#########..",
              "....#####...", "...#####....", "...####.....", "..####......", "..###.......", ".###........",
              ".##.........", "##.........."], {"#": (120, 220, 255)}),
    "gem": (["...lllllllll...", "..lllmmmmmlll..", ".lllmmmmmmmlll.", "lllmmmmmmmmmlll", "ddddmmmmmmmdddd",
             ".ddddmmmmmdddd.", "..ddddmmmdddd..", "...ddddmdddd...", "....ddddddd....", ".....ddddd.....",
             "......ddd......", ".......d......."], {"l": (150, 255, 214), "m": (72, 222, 170), "d": (30, 160, 150)}),
    "crown": (["y......y......y", "yy....yyy....yy", "yyy..yyyyy..yyy", "yyyy.yyyyy.yyyy", "yyyyyyyyyyyyyyy",
               "yyyyyyyyyyyyyyy", "ooooooooooooooo", "orrooobbbooorro", "orrooobbbooorro", "ooooooooooooooo"],
              {"y": (255, 210, 80), "o": (240, 160, 50), "r": (238, 66, 102), "b": (90, 150, 255)}),
    "potion": (["...ccccc...", "....ccc....", "....ggg....", "....ggg....", "...ggggg...", "..ggggggg..",
                ".ggggggggg.", "gggggwggggg", "ppppppppppp", "ppppppppppp", "ppwpppppppp", "ppppppppppp",
                ".ppppppppp.", "..ppppppp.."],
               {"c": (170, 120, 80), "g": (200, 236, 255), "p": (190, 100, 255), "w": (255, 255, 255)}),
}


# --------------------------------------------------------------------------- sprites (flat RGBA input)

def shift(mask, dy, dx):
    out = np.zeros_like(mask)
    h, w = mask.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = mask[ys, xs]
    return out


def edge_paint(rgba, light=1.22, dark=0.74, width=1):
    """Pixel-art bevel: lighten the upper-left rim, darken the lower-right rim."""
    mask = rgba[..., 3] > 127
    hi, lo = np.zeros_like(mask), np.zeros_like(mask)
    for k in range(1, width + 1):
        hi |= mask & ~(shift(mask, k, 0) & shift(mask, 0, k))
        lo |= mask & ~(shift(mask, -k, 0) & shift(mask, 0, -k))
    rgb = rgba[..., :3].astype(np.float32)
    rgb[hi & ~lo] = np.clip(rgb[hi & ~lo] * light + 12, 0, 255)
    rgb[lo & ~hi] *= dark
    out = rgba.copy()
    out[..., :3] = rgb.astype(np.uint8)
    return out


def text_sprite(text, palette="sunset", k=3):
    """A word as an RGBA sprite: 5x7 pixel font, each font pixel k by k."""
    text = text.upper()
    cols = []
    for ch in text:
        if ch == " ":
            cols.append(np.zeros((7, 3), dtype=bool))
        else:
            g = FONT.get(ch, "#" * 35)
            cols.append(np.array([c == "#" for c in g]).reshape(7, 5))
        cols.append(np.zeros((7, 1), dtype=bool))
    mask = np.concatenate(cols[:-1], axis=1) if cols else np.zeros((7, 1), dtype=bool)
    if not mask.any():
        raise SystemExit("nothing to draw: the text has no printable characters")
    stops = np.array(PALETTES[palette], dtype=np.float32)
    rows = []
    for r in range(7):
        t = r / 6 * (len(stops) - 1)
        i = min(int(t), len(stops) - 2)
        rows.append(stops[i] + (stops[i + 1] - stops[i]) * (t - i))
    rgba = np.zeros((7, mask.shape[1], 4), dtype=np.uint8)
    rgba[..., :3] = np.array(rows, dtype=np.uint8)[:, None, :]
    rgba[..., 3] = mask * 255
    rgba = np.repeat(np.repeat(rgba, k, axis=0), k, axis=1)
    return edge_paint(rgba, width=1) if k >= 3 else rgba


def icon_sprite(name, k=3):
    if name not in ICONS:
        raise SystemExit(f"unknown icon {name!r}: pick one of {', '.join(ICONS)}")
    rows, pal = ICONS[name]
    w = max(len(r) for r in rows)
    rgba = np.zeros((len(rows), w, 4), dtype=np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                rgba[y, x] = (*pal[ch], 255)
    rgba = np.repeat(np.repeat(rgba, k, axis=0), k, axis=1)
    return edge_paint(rgba, width=max(1, k - 1))


def largest_piece(rgba):
    """Keep only the biggest connected shape: drops loose bits such as a signature or a stamp."""
    todo = rgba[..., 3] > 127
    best = None
    while todo.any():
        y, x = np.argwhere(todo)[0]
        piece = np.zeros_like(todo)
        piece[y, x] = True
        while True:
            grow = piece.copy()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                grow |= shift(piece, dy, dx)
            grow &= todo
            if grow.sum() == piece.sum():
                break
            piece = grow
        todo &= ~piece
        if best is None or piece.sum() > best.sum():
            best = piece
    out = rgba.copy()
    out[~best] = 0
    ys, xs = np.nonzero(best)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def image_sprite(path, grid=48, round_=False, colours=16):
    """Any picture to a small clean RGBA sprite: key the background, crop, shrink, limit colours."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)
    if (a[..., 3] > 250).all():                       # no transparency: try to key a flat background
        h, w = a.shape[:2]
        corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
        c0 = a[0, 0, :3].astype(int)
        if all(np.abs(a[y, x, :3].astype(int) - c0).sum() < 60 for x, y in corners) and not round_:
            # flood from every border pixel that looks like the background, so pockets cut off by a
            # line or a band are reached too
            border = [(x, y) for x in range(0, w, 4) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]
            for xy in corners + border:
                px = im.getpixel(xy)
                if px[3] > 0 and sum(abs(int(px[i]) - int(c0[i])) for i in range(3)) < 60:
                    ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=60)
            a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 127)
    if len(ys) == 0:
        raise SystemExit("the image is fully transparent")
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    if round_:
        s = min(im.size)
        l, t = (im.width - s) // 2, (im.height - s) // 2
        im = im.crop((l, t, l + s, t + s))
    scale = grid / max(im.size)
    if scale >= 2:                                    # tiny pixel art: keep the pixels square
        im = im.resize((im.width * int(scale), im.height * int(scale)), Image.NEAREST)
    elif scale < 1:
        tw, th = max(1, round(im.width * scale)), max(1, round(im.height * scale))
        pm = np.asarray(im).astype(np.float32)
        pm[..., :3] *= pm[..., 3:4] / 255.0           # premultiply so edges do not pick up hidden colours
        small = np.asarray(Image.fromarray(pm.astype(np.uint8), "RGBA").resize((tw, th), Image.BOX)).astype(np.float32)
        al = small[..., 3:4]
        small[..., :3] = np.where(al > 0, small[..., :3] * 255.0 / np.maximum(al, 1), 0)
        im = Image.fromarray(np.clip(small, 0, 255).astype(np.uint8), "RGBA")
    a = np.asarray(im).copy()
    q = np.asarray(Image.fromarray(a[..., :3]).quantize(colors=colours, method=Image.Quantize.MEDIANCUT,
                                                         dither=Image.Dither.NONE).convert("RGB"))
    a[..., :3] = q
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    if round_:
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        a[((xx + 0.5 - w / 2) ** 2 + (yy + 0.5 - h / 2) ** 2) > (min(w, h) / 2) ** 2, 3] = 0
    a[a[..., 3] == 0] = 0
    return a


# --------------------------------------------------------------------------- volume

def edge_distance(mask):
    """Steps to the outside of the shape: 1 on the rim, growing inward (octagonal metric)."""
    dist = np.zeros(mask.shape, dtype=np.int32)
    cur = mask.copy()
    step = 0
    while cur.any():
        step += 1
        dist[cur] = step
        n = shift(cur, 1, 0) & shift(cur, -1, 0) & shift(cur, 0, 1) & shift(cur, 0, -1)
        if step % 2 == 0:
            n &= shift(cur, 1, 1) & shift(cur, -1, -1) & shift(cur, 1, -1) & shift(cur, -1, 1)
        cur = cur & n
    return dist


def side_colour(rgb):
    """Colour of the extruded walls: darker and pushed toward red-violet, so yellow turns amber, not olive."""
    return np.clip(rgb.astype(np.float32) * (0.64, 0.50, 0.62) + SHADOW_TINT * 0.10, 0, 255).astype(np.uint8)


def build_model(sprite, depth=None, shape="slab", pose="stand"):
    """Extrude a flat sprite into voxels. Returns rgb [Z, D, W, 3], occ [Z, D, W], normals [Z, D, W, 3]."""
    mask = sprite[..., 3] > 127
    h, w = mask.shape
    if depth is None:
        depth = min(14, max(4, round(0.3 * min(h, w))))
    depth = int(max(1, depth))
    if shape == "puff":                               # thickness swells away from the rim, like a pillow
        dist = edge_distance(mask).astype(np.float32)
        R = max(1.0, min(depth / 2, dist.max()))
        u = np.clip(dist / R, 0, 1)
        thick = np.where(mask, np.maximum(1, np.round(depth * np.sqrt(1 - (1 - u) ** 2))), 0).astype(int)
    else:
        thick = np.where(mask, depth, 0)
    rgb2 = sprite[..., :3]
    side2 = rgb2 if shape == "puff" else side_colour(rgb2)
    lay = np.arange(depth)
    if pose == "stand":                               # image rows become layers, the picture faces the viewer
        y0 = (depth - thick) // 2
        occ = (lay[None, :, None] >= y0[:, None, :]) & (lay[None, :, None] < (y0 + thick)[:, None, :])
        # the picture is a skin two voxels deep on both faces, so a slanted slice never cuts through it
        face = (lay[None, :, None] < (y0 + SKIN)[:, None, :]) | (lay[None, :, None] >= (y0 + thick - SKIN)[:, None, :])
        rgb = np.where(face[..., None], rgb2[:, None, :, :], side2[:, None, :, :])
        occ, rgb = occ[::-1], rgb[::-1]               # row 0 of the image is the top layer
    else:                                             # lying flat: the picture is the top surface
        occ = lay[:, None, None] < thick[None, :, :]
        face = lay[:, None, None] >= (thick - SKIN)[None, :, :]
        rgb = np.where(face[..., None], rgb2[None, :, :, :], side2[None, :, :, :])
        occ, rgb = occ[:, ::-1], rgb[:, ::-1]         # image bottom edge toward the viewer
    rgb = np.where(occ[..., None], rgb, 0).astype(np.uint8)
    # smooth normals from a blurred occupancy field
    f = np.pad(occ.astype(np.float32), 2)
    for _ in range(2):
        for ax in range(3):
            f = (np.roll(f, 1, ax) + f + np.roll(f, -1, ax)) / 3.0
    g = np.stack([np.roll(f, -1, 2) - np.roll(f, 1, 2), np.roll(f, -1, 1) - np.roll(f, 1, 1),
                  np.roll(f, -1, 0) - np.roll(f, 1, 0)], axis=-1)[2:-2, 2:-2, 2:-2]
    n = -g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
    return {"rgb": rgb, "occ": occ, "nrm": n.astype(np.float32), "pose": pose}


# --------------------------------------------------------------------------- renderer

def fit(model, size, elev):
    Z, D, W = model["occ"].shape
    e = math.radians(elev)
    diam = math.hypot(W, D)
    s = min(0.86 * size[0] / diam, 0.80 * size[1] / (Z * math.cos(e) + diam * math.sin(e)))
    cy = size[1] / 2 + Z * s * math.cos(e) / 2
    return s, cy


def render_frame(model, theta, size, elev, theme="ink", outline=True, bands=5, view=None):
    """One RGBA frame. theta in degrees; 0 shows the picture face-on."""
    Wf, Hf = size
    occ, base, nrm = model["occ"], model["rgb"], model["nrm"]
    Z, D, W = occ.shape
    s, cy = view or fit(model, size, elev)
    e, a = math.radians(elev), math.radians(theta)
    c, sn = math.cos(a), math.sin(a)
    se, lift = math.sin(e), s * math.cos(e)
    cx = Wf / 2
    # light is fixed to the screen, so faces brighten and darken as the object turns
    L = (LIGHT[0] * c + LIGHT[1] * sn, -LIGHT[0] * sn + LIGHT[1] * c, LIGHT[2])
    shade = np.clip(0.30 + 0.80 * np.clip(nrm[..., 0] * L[0] + nrm[..., 1] * L[1] + nrm[..., 2] * L[2], 0, 1), 0, 1)
    q = np.round(shade * (bands - 1)) / (bands - 1) if bands > 1 else shade
    q = q[..., None].astype(np.float32)
    m = 0.50 + 0.56 * q                                       # 0.50 in full shade, 1.06 in full light
    dark = np.minimum(m, 1.0)
    col = base.astype(np.float32) / 255.0
    col = col * np.concatenate([dark, dark ** 1.35, dark ** 1.08], axis=-1) * 255.0   # shade loses green first
    t = (1 - q) * 0.10
    col = col * (1 - t) + SHADOW_TINT * t                     # deepest shade drifts toward violet
    col = col + (255 - col) * np.clip(q - 0.75, 0, 1) * 0.6   # brightest band catches a little white
    col = np.clip(col, 0, 255).astype(np.uint8)

    out = np.zeros((Hf, Wf, 4), dtype=np.uint8)
    hx, hy = W / 2, D / 2
    corners = [(mx * c - my * sn, mx * sn + my * c) for mx in (-hx, hx) for my in (-hy, hy)]
    x0 = max(0, int(math.floor(cx + min(p[0] for p in corners) * s)) - 1)
    x1 = min(Wf, int(math.ceil(cx + max(p[0] for p in corners) * s)) + 1)
    dv0, dv1 = min(p[1] for p in corners), max(p[1] for p in corners)
    X = (np.arange(x0, x1) + 0.5 - cx) / s

    def sheet(base_y):
        """Inverse-map one horizontal slice onto the screen. Returns rows, model indices and hit mask."""
        y0 = max(0, int(math.floor(base_y - dv1 * s * se)) - 1)
        y1 = min(Hf, int(math.ceil(base_y - dv0 * s * se)) + 1)
        if y0 >= y1 or x0 >= x1:
            return None
        dv = -(np.arange(y0, y1) + 0.5 - base_y) / (s * se)
        ix = np.floor(X[None, :] * c + dv[:, None] * sn + hx).astype(int)
        iy = np.floor(-X[None, :] * sn + dv[:, None] * c + hy).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < D)
        return y0, y1, np.clip(ix, 0, W - 1), np.clip(iy, 0, D - 1), ok

    steps = max(1, int(math.ceil(lift)))
    for z in range(Z):                                        # bottom layer first, each drawn `steps` px thick
        if not occ[z].any():
            continue
        m = sheet(cy - z * lift)
        if m is None:
            continue
        y0, y1, ix, iy, ok = m
        hit = ok & occ[z][iy, ix]
        if not hit.any():
            continue
        rgb = col[z][iy, ix]
        for k in range(steps):
            a0, a1 = y0 - k, y1 - k
            if a1 <= 0:
                break
            cut = max(0, -a0)
            view_ = out[a0 + cut:a1, x0:x1]
            hh = hit[cut:]
            view_[..., :3][hh] = rgb[cut:][hh]
            view_[..., 3][hh] = 255

    th = THEMES[theme]
    alpha = out[..., 3] > 0
    if outline:
        grown = alpha.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                grown |= shift(alpha, dy, dx)
        ring = grown & ~alpha
        out[ring] = (*th["outline"], 255)
        alpha = grown
    if th["bg"] is None:
        return out
    bg = np.empty((Hf, Wf, 3), dtype=np.uint8)
    bg[:] = th["bg"]
    bg[8::16, 8::16] = th["dot"]
    foot = occ.any(axis=0)                                    # ground shadow: the footprint, pushed right and back
    m = sheet(cy + 2)
    if m is not None:
        y0, y1, ix, iy, ok = m
        sh = ok & foot[iy, ix]
        off = max(2, int(round(s * 1.2)))
        dst = bg[y0:y1, min(Wf, x0 + off):min(Wf, x1 + off)]
        dst[sh[:, :dst.shape[1]]] = th["shadow"]
    bg[alpha] = out[..., :3][alpha]
    return np.dstack([bg, np.full((Hf, Wf), 255, dtype=np.uint8)])


def angles(motion, frames, start=-28.0, swing=42.0):
    if motion == "rock":
        return [swing * math.sin(2 * math.pi * i / frames) for i in range(frames)]
    return [start + 360.0 * i / frames for i in range(frames)]


def render_loop(model, size, elev, theme, motion="spin", frames=60, outline=True, scale=2, start=-28.0):
    view = fit(model, size, elev)
    out = []
    for th in angles(motion, frames, start):
        fr = render_frame(model, th, size, elev, theme, outline, view=view)
        out.append(np.repeat(np.repeat(fr, scale, axis=0), scale, axis=1) if scale > 1 else fr)
    return out


# --------------------------------------------------------------------------- output

def save_gif(frames, path, fps):
    """One shared palette for every frame; real transparency when the frames have it."""
    transparent = any((f[..., 3] == 0).any() for f in frames)
    step = max(1, len(frames) // 10)
    sample = np.concatenate([f[..., :3] for f in frames[::step]], axis=1)
    pal = Image.fromarray(sample).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    ims = []
    for f in frames:
        im = Image.fromarray(f[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE)
        if transparent:
            idx = np.asarray(im).copy()
            idx[f[..., 3] == 0] = 255
            im2 = Image.fromarray(idx, "P")
            im2.putpalette(im.getpalette())
            im = im2
        ims.append(im)
    extra = {"transparency": 255, "disposal": 2} if transparent else {"disposal": 1}
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=round(1000 / fps), loop=0, **extra)


def save_mp4(frames, path, fps, loops=3):
    ff = shutil.which("ffmpeg")
    if not ff:
        raise SystemExit("ffmpeg not found: write a .gif instead")
    bg = np.array(THEMES["ink"]["bg"], dtype=np.float32)
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for _ in range(loops):
            for f in frames:
                al = f[..., 3:4].astype(np.float32) / 255
                rgb = (f[..., :3] * al + bg * (1 - al)).astype(np.uint8)
                Image.fromarray(rgb).save(os.path.join(tmp, f"{n:05d}.png"))
                n += 1
        subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "%05d.png"),
                        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", "-crf", "14", path], check=True)


def save_html(model, path, opts):
    occ = model["occ"]
    rgba = np.concatenate([model["rgb"].reshape(-1, 3), (occ.reshape(-1, 1) * 255).astype(np.uint8)], axis=1)
    nrm = np.clip(np.round(model["nrm"] * 127), -127, 127).astype(np.int8)
    data = {"Z": occ.shape[0], "D": occ.shape[1], "W": occ.shape[2],
            "rgba": base64.b64encode(rgba.astype(np.uint8).tobytes()).decode(),
            "nrm": base64.b64encode(nrm.tobytes()).decode(), **opts}
    with open(os.path.join(HERE, "viewer.html")) as f:
        html = f.read()
    marker = "/*__MODEL__*/null"
    if marker not in html:
        raise SystemExit("viewer.html has no model marker")
    with open(path, "w") as f:
        f.write(html.replace(marker, json.dumps(data), 1))


# --------------------------------------------------------------------------- cli

def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def run(a):
    if a.cmd == "text":
        sprite = text_sprite(a.input, a.palette)
        shape, size = a.shape or "slab", a.size or "320x200"
    elif a.cmd == "icon":
        sprite = icon_sprite(a.input)
        shape, size = a.shape or "puff", a.size or "240x240"
    else:
        sprite = image_sprite(a.input, a.grid, a.round)
        if a.solo:
            sprite = largest_piece(sprite)
        shape, size = a.shape or "slab", a.size or "240x240"
    size = parse_size(size)
    elev = a.elev if a.elev is not None else (24.0 if a.pose == "stand" else 52.0)
    if a.frames is None:
        a.frames = max(2, round(a.seconds * a.fps))
    model = build_model(sprite, a.depth, shape, a.pose)
    Z, D, W = model["occ"].shape
    loop = None
    for out in a.out:
        ext = os.path.splitext(out)[1].lower()
        if ext == ".html":
            save_html(model, out, {"elev": elev, "theme": a.theme, "motion": a.motion, "outline": not a.no_outline,
                                   "size": list(size), "title": a.input if a.cmd != "image" else os.path.basename(a.input)})
        elif ext == ".png":
            fr = render_frame(model, angles(a.motion, a.frames)[0] if a.motion == "spin" else 0.0, size, elev,
                              a.theme, not a.no_outline)
            Image.fromarray(np.repeat(np.repeat(fr, a.scale, axis=0), a.scale, axis=1)).save(out)
        elif ext in (".gif", ".mp4"):
            if loop is None:
                loop = render_loop(model, size, elev, a.theme, a.motion, a.frames, not a.no_outline, a.scale)
            save_gif(loop, out, a.fps) if ext == ".gif" else save_mp4(loop, out, a.fps)
        else:
            raise SystemExit(f"unknown output type {ext!r}: use .gif, .mp4, .png or .html")
        print(f"wrote {out}")
    print(f"model {W}x{D}x{Z} voxels, {int(model['occ'].sum())} filled, {shape}, {a.pose}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Spin a word, logo or picture as a fake-3D sprite stack.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, helptext in (("text", "a word or short phrase"), ("image", "a PNG: logo, icon, avatar"),
                           ("icon", "built-in icon: " + ", ".join(ICONS))):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("input")
        p.add_argument("out", nargs="+", help=".gif .mp4 .png .html, any mix")
        p.add_argument("--theme", choices=list(THEMES), default="ink", help="background; none = transparent")
        p.add_argument("--motion", choices=["spin", "rock"], default="spin")
        p.add_argument("--shape", choices=["slab", "puff"], help="flat faces, or swollen like a pillow")
        p.add_argument("--pose", choices=["stand", "flat"], default="stand")
        p.add_argument("--depth", type=int, help="thickness in voxels")
        p.add_argument("--elev", type=float, help="camera height in degrees")
        p.add_argument("--seconds", type=float, default=4.0, help="length of one full turn or swing")
        p.add_argument("--fps", type=int, default=24)
        p.add_argument("--frames", type=int, help="override: exact frame count instead of seconds * fps")
        p.add_argument("--size", help="render size before upscaling, e.g. 320x200")
        p.add_argument("--scale", type=int, default=2)
        p.add_argument("--no-outline", action="store_true")
        if name == "text":
            p.add_argument("--palette", choices=list(PALETTES), default="sunset")
        if name == "image":
            p.add_argument("--grid", type=int, default=48, help="longest side in voxels")
            p.add_argument("--round", action="store_true", help="crop to a circle (coin from an avatar)")
            p.add_argument("--solo", action="store_true", help="keep only the largest connected shape")
    run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
