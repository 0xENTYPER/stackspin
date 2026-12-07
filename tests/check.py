#!/usr/bin/env python3
"""Self-check for the stackspin skill. Prints "ok" when everything holds.

    python3 tests/check.py
"""
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "stackspin", "scripts"))
import stackspin as s  # noqa: E402


def quiet(argv):
    out, sys.stdout = sys.stdout, open(os.devnull, "w")
    try:
        s.main(argv)
    finally:
        sys.stdout.close()
        sys.stdout = out


# 1. every glyph is 5x7 and draws something; unknown characters still give a block
for ch, g in s.FONT.items():
    assert len(g) == 35 and "#" in g, f"bad glyph {ch!r}"
assert s.text_sprite("~")[..., 3].any()
sp = s.text_sprite("Ab 9")
assert sp.shape[0] == 21 and sp[..., 3].any()

# 2. the volume matches the picture: seen face-on, every sprite pixel is a filled column
for shape in ("slab", "puff"):
    sprite = s.icon_sprite("heart")
    m = s.build_model(sprite, None, shape, "stand")
    assert np.array_equal(m["occ"].any(axis=1)[::-1], sprite[..., 3] > 127), shape
    flat = s.build_model(sprite, None, shape, "flat")
    assert np.array_equal(flat["occ"].any(axis=0)[::-1], sprite[..., 3] > 127), shape
    o = np.pad(m["occ"], 1)
    inner = o.copy()
    for ax in range(3):
        inner &= np.roll(o, 1, ax) & np.roll(o, -1, ax)
    surface = m["occ"] & ~inner[1:-1, 1:-1, 1:-1]           # only surface voxels are ever seen
    n = m["nrm"][surface]
    assert np.isfinite(m["nrm"]).all() and (np.linalg.norm(n, axis=1) > 0.5).mean() > 0.95, "normals"
puff = s.build_model(s.icon_sprite("heart"), None, "puff", "stand")["occ"].sum(axis=1)
assert puff.max() > puff[puff > 0].min(), "puff should be thicker in the middle than at the rim"

# 3. rendering: object lands inside the frame at every angle, face-on view shows the sprite colours
model = s.build_model(s.text_sprite("OK"), None, "slab", "stand")
for th in range(0, 360, 15):
    fr = s.render_frame(model, th, (240, 160), 24, "none")
    a = fr[..., 3] > 0
    assert a.any() and not (a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any()), f"clipped at {th}"
front = s.render_frame(model, 0, (240, 160), 24, "none", outline=False)
back = s.render_frame(model, 180, (240, 160), 24, "none", outline=False)
assert abs(int((front[..., 3] > 0).sum()) - int((back[..., 3] > 0).sum())) < 0.05 * (front[..., 3] > 0).sum()
lit = [s.render_frame(model, th, (240, 160), 24, "none", outline=False)[..., :3].sum() for th in (0, 180)]
assert lit[0] != lit[1], "light should be fixed to the screen, not to the object"

# 4. loops are seamless: one more step would land on frame 0 again
for motion in ("spin", "rock"):
    ang = s.angles(motion, 24)
    nxt = s.angles(motion, 24 * 2)[::2]
    assert np.allclose(ang, nxt)
    f0 = s.render_frame(model, ang[0], (240, 160), 24, "ink")
    f24 = s.render_frame(model, ang[0] + (360 if motion == "spin" else 0), (240, 160), 24, "ink")
    assert np.array_equal(f0, f24), motion

with tempfile.TemporaryDirectory() as tmp:
    # 5. image input: flat background is keyed out, photos survive, avatars can be cut round
    logo = Image.new("RGB", (300, 200), (255, 255, 255))
    d = ImageDraw.Draw(logo)
    d.ellipse([70, 20, 230, 180], fill=(60, 110, 240))
    d.rectangle([130, 60, 170, 140], fill=(255, 220, 90))
    logo.save(os.path.join(tmp, "logo.png"))
    spr = s.image_sprite(os.path.join(tmp, "logo.png"), 48)
    assert max(spr.shape[:2]) == 48 and 0.6 < (spr[..., 3] > 0).mean() < 0.9, "background not keyed"
    assert not spr[0, 0, 3] and spr[spr.shape[0] // 2, spr.shape[1] // 2, 3]
    noise = (np.random.default_rng(1).random((90, 140, 3)) * 255).astype(np.uint8)
    Image.fromarray(noise).save(os.path.join(tmp, "photo.png"))
    assert (s.image_sprite(os.path.join(tmp, "photo.png"), 40)[..., 3] > 0).all(), "a photo should stay a full card"
    coin = s.image_sprite(os.path.join(tmp, "photo.png"), 40, round_=True)
    assert coin.shape[0] == coin.shape[1] and not coin[0, 0, 3] and coin[20, 20, 3]
    tiny = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    tiny.putpixel((3, 3), (255, 0, 0, 255))
    tiny.putpixel((4, 4), (0, 255, 0, 255))
    tiny.save(os.path.join(tmp, "tiny.png"))
    assert s.image_sprite(os.path.join(tmp, "tiny.png"), 48)[..., 3].any()

    two = np.zeros((20, 30, 4), dtype=np.uint8)
    two[2:18, 2:14] = (200, 40, 40, 255)
    two[8:11, 24:27] = (40, 40, 200, 255)
    assert s.largest_piece(two).shape[:2] == (16, 12), "solo should keep the big piece only"

    # 6. every output type, from every command
    j = lambda n: os.path.join(tmp, n)
    quiet(["text", "Hi!", j("t.gif"), j("t.png"), j("t.html"), "--frames", "8", "--palette", "mint"])
    quiet(["icon", "gem", j("i.gif"), "--frames", "8", "--theme", "none", "--motion", "rock"])
    quiet(["image", j("logo.png"), j("l.gif"), "--frames", "8", "--pose", "flat", "--shape", "puff", "--theme", "paper"])
    quiet(["image", j("photo.png"), j("p.png"), "--round", "--scale", "1"])
    g = Image.open(j("t.gif"))
    assert g.n_frames == 8 and g.size == (640, 400) and g.info.get("loop") == 0
    clear = Image.open(j("i.gif"))
    for i in range(clear.n_frames):
        clear.seek(i)
        al = np.asarray(clear.convert("RGBA"))[..., 3]
        assert al[0, 0] == 0 and 0.05 < (al > 0).mean() < 0.6, "theme none must be transparent"
    assert Image.open(j("l.gif")).n_frames == 8 and Image.open(j("p.png")).size == (240, 240)
    html = open(j("t.html")).read()
    assert "/*__MODEL__*/" not in html and '"rgba"' in html
    assert "http://" not in html and "https://" not in html, "viewer must not load anything from the network"

print("ok")
