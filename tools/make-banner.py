"""Builds an addon's media/banner.tga, the picture in its settings window header, from the painted
banner sandy made (media/banner.png).

Every banner is cut the same way, so each one sits in the header like TransmuteReminder's: no box
around it, the header showing between the letters, glows that light the header instead of
smudging it, and nothing ending in a hard line.

  dark   art painted on a near-black ground (BagsNasty, PackYerBags, PermaPet): the ground
         goes clear, the swirls keep their light, the art itself stays solid.
  scene  a full painting (GoFish): the name stays solid, the painting thins out by its light
         toward every edge.
  clear  art that already has a clear ground (FullSend, PanicProtocol's logo): cropped and scaled only.

The result is as tall as the texture (256) in the top-left corner of a 1024x256 file. The size it
uses is printed for the addon's Settings.lua (BANNER_W, BANNER_H).

Usage, from the ForeverKit folder with the addon checked out beside it:
  python3 tools/make-banner.py ../bagsnasty [more addon folders]
  python3 tools/make-banner.py --sheet out.png ../bagsnasty ...   (also a preview of each header)
Needs Pillow and numpy.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX_W, TEX_H = 1024, 256

# Per addon folder name: how its banner.png is cut.
#   lo, hi   brightness where a glow is fully clear / fully there
#   floor    the ground's own color, taken off before the glow is measured (a ground that is not black)
#   core     brightness that counts as the solid art
#   subject  share of the width, from the left, that holds the painted subject (the bag, the pet): there
#            the art is solid down to `deep`, shadows and all; past it, pure black between letters is clear
#   air      clear rows added over and under the art, as a share of its height
#   src, out the painting and the texture, when they are not media/banner.png and media/banner.tga
#   feather  share of the width or height that fades out at the left, top, right, bottom
BANNERS = {
    "bagsnasty": dict(mode="dark", lo=0.10, hi=0.42, core=0.26, subject=0.345, deep=0.17, feather=(0.02, 0.03, 0.03, 0.03)),
    "packyerbags": dict(mode="dark", lo=0.08, hi=0.38, core=0.26, subject=0.30, deep=0.11, feather=(0.02, 0.03, 0.03, 0.03)),
    "permapet": dict(mode="dark", lo=0.09, hi=0.38, core=0.34, floor=(0.03, 0.06, 0.10),
                         feather=(0.02, 0.03, 0.03, 0.12)),
    "baleen": dict(mode="dark", lo=0.10, hi=0.42, core=0.26, subject=0.37, deep=0.12, feather=(0.02, 0.03, 0.03, 0.03)),
    "gofish": dict(mode="scene", lo=0.16, hi=0.60, feather=(0.04, 0.08, 0.02, 0.07)),
    "fullsend": dict(mode="clear", air=0.04),
    "panicprotocol": dict(mode="clear", air=0.03, src="media/art/logo.png", out="media/logo.tga"),
}


def as_image(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def as_array(im):
    return np.asarray(im, np.float32) / 255


def blur(a, radius):
    return as_array(as_image(a).filter(ImageFilter.GaussianBlur(radius)))


def grow(a, size):
    return as_array(as_image(a).filter(ImageFilter.MaxFilter(size)))


def shrink(a, size):
    return as_array(as_image(a).filter(ImageFilter.MinFilter(size)))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ramp(n, start, end):
    """1 inside; falls to 0 along a soft curve over `start` pixels at one end and `end` at the other."""
    x = np.arange(n, dtype=np.float32)
    a = np.ones(n, np.float32)
    if start > 0:
        a = np.minimum(a, smooth(x / start))
    if end > 0:
        a = np.minimum(a, smooth((n - 1 - x) / end))
    return a


def filled(mask, close):
    """mask with its gaps closed and every hole inside it filled (anything the outside can't reach)."""
    m = shrink(grow(mask, close), close) > 0.5
    im = Image.fromarray((m * 255).astype(np.uint8))
    wide = Image.new("L", (im.width + 2, im.height + 2), 0)
    wide.paste(im, (1, 1))
    ImageDraw.floodfill(wide, (0, 0), 128)
    outside = np.asarray(wide)[1:-1, 1:-1] == 128
    return (~outside).astype(np.float32)


def solid_art(rgb, spec, close=25):
    """Where the art is solid: its bright parts, joined over their own dark lines and shadows.
    Pure black between and inside the letters stays clear; the painted subject is solid throughout."""
    v = rgb.max(-1)
    core = filled((v > spec["core"]).astype(np.float32), close)
    core = smooth(blur(shrink(core, 5), 2.5) * 1.5 - 0.25) * smooth((v - 0.025) / 0.07)
    if spec.get("subject"):
        w = v.shape[1]
        zone = np.zeros_like(v)
        zone[:, : int(w * spec["subject"])] = 1
        deep = filled((v > spec["deep"]).astype(np.float32) * zone, 31)
        deep = smooth(blur(shrink(deep, 7), 3) * 1.5 - 0.25)
        core = np.maximum(core, deep)
    return core


def lit(rgb, glow):
    """A glow's own color at the strength of its light, so that over the header it reads as light."""
    v = np.maximum(rgb.max(-1, keepdims=True), 1e-3)
    return np.clip(rgb / v * np.maximum(v, np.minimum(1.0, glow[..., None] + 0.25)), 0, 1)


def cut_dark(rgb, spec):
    lifted = rgb
    if spec.get("floor"):
        lifted = np.clip(rgb - np.asarray(spec["floor"], np.float32), 0, 1)
    glow = smooth((lifted.max(-1) - spec["lo"]) / (spec["hi"] - spec["lo"]))
    core = solid_art(rgb, spec)
    alpha = np.maximum(glow, core)
    color = rgb * core[..., None] + lit(rgb, glow) * (1 - core[..., None])
    return color, alpha


def cut_scene(rgb, spec):
    h, w = rgb.shape[:2]
    v = rgb.max(-1)
    # The name: gold letters, with their dark outline.
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gold = ((r > 0.62) & (g > 0.38) & (r > b * 2.2) & (g > b * 1.25)).astype(np.float32)
    gold = shrink(grow(gold, 9), 9)  # drop specks (the sunset has gold too)
    big = filled(shrink(gold, 15), 3)
    name = filled(np.minimum(gold, grow(big, 61)), 13)
    name = smooth(blur(grow(name, 9), 3) * 1.4 - 0.2)
    # The painting: all there in the middle, only its light toward the edges.
    middle = ramp(w, 0.08 * w, 0.20 * w)[None, :] * ramp(h, 0.34 * h, 0.34 * h)[:, None]
    glow = smooth((v - spec["lo"]) / (spec["hi"] - spec["lo"]))
    paint = middle + (1 - middle) * glow * 0.9
    return rgb, np.maximum(paint, name), name


def build(folder, spec):
    src = os.path.join(folder, spec.get("src", "media/banner.png"))
    out = os.path.join(folder, spec.get("out", "media/banner.tga"))
    im = as_array(Image.open(src).convert("RGBA"))
    rgb, given = im[..., :3], im[..., 3]
    keep = None
    if spec["mode"] == "dark":
        color, alpha = cut_dark(rgb, spec)
    elif spec["mode"] == "scene":
        color, alpha, keep = cut_scene(rgb, spec)
    else:
        color, alpha = rgb, given
    alpha = alpha * given
    # Crop to what is left, with a little air.
    ys, xs = np.where(alpha > 0.35)
    h, w = alpha.shape
    left, right = max(0, xs.min() - 36), min(w, xs.max() + 36)
    top, bottom = max(0, ys.min() - 10), min(h, ys.max() + 10)
    color, alpha = color[top:bottom, left:right], alpha[top:bottom, left:right]
    h, w = alpha.shape
    if spec.get("feather"):
        fl, ft, fr, fb = spec["feather"]
        edge = ramp(w, fl * w, fr * w)[None, :] * ramp(h, ft * h, fb * h)[:, None]
        if keep is not None:
            edge = np.maximum(edge, keep[top:bottom, left:right])
        alpha = alpha * edge
    cut = Image.fromarray((np.dstack([color, alpha]) * 255 + 0.5).astype(np.uint8), "RGBA")
    if spec.get("air"):
        air = round(h * spec["air"])
        roomy = Image.new("RGBA", (w, h + 2 * air), (0, 0, 0, 0))
        roomy.paste(cut, (0, air))
        cut, h = roomy, h + 2 * air
    out_h = TEX_H
    out_w = min(TEX_W, round(w * out_h / h))
    # Scaled with premultiplied alpha: no dark fringe on the soft edges.
    small = cut.convert("RGBa").resize((out_w, out_h), Image.LANCZOS).convert("RGBA")
    canvas = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    canvas.paste(small, (0, 0))
    canvas.save(out)  # uncompressed, as the game reads it
    print("%s: %s uses %dx%d of %dx%d" % (os.path.basename(folder), spec.get("out", "media/banner.tga"), out_w, out_h,
                                          TEX_W, TEX_H))
    return small


def header(banner, world, panel=(0.098, 0.082, 0.137), height=192, width=1240):
    """The banner as the settings window draws it (twice the size): the header 70% there at the far
    left and solid from the banner's right edge on, a gold line under it."""
    bw = round(banner.width * height / banner.height)
    art = banner.resize((bw, height), Image.LANCZOS)
    solid = Image.new("RGBA", (width, height), tuple(int(c * 255) for c in panel) + (255,))
    mask = np.ones((height, width), np.float32)
    mask[:, :bw] = np.linspace(0.7, 1.0, bw)[None, :]
    solid.putalpha(as_image(mask))
    out = world.resize((width, height)).convert("RGBA")
    out.alpha_composite(solid)
    out.alpha_composite(art)
    line = np.zeros((2, width, 4), np.float32)
    line[..., :3] = (1, 0.80, 0.30)
    line[..., 3] = np.linspace(0.75, 0.08, width)[None, :]
    out.alpha_composite(Image.fromarray((line * 255).astype(np.uint8), "RGBA"), (0, height - 2))
    return out.convert("RGB")


def main(args):
    sheet = None
    if args and args[0] == "--sheet":
        sheet, args = args[1], args[2:]
    rows = []
    for folder in args:
        folder = folder.rstrip("/")
        spec = BANNERS.get(os.path.basename(os.path.abspath(folder)).lower())
        if not spec:
            sys.exit("no banner recipe for " + folder)
        rows.append(build(folder, spec))
    if sheet and rows:
        # Over a busy backdrop, so anything see-through shows.
        rng = np.random.default_rng(7)
        noise = blur(rng.random((48, 310)).astype(np.float32), 3)
        world = Image.merge("RGB", [as_image(0.20 + noise * c) for c in (0.5, 0.35, 0.6)])
        out = Image.new("RGB", (1240, 200 * len(rows)), (0, 0, 0))
        for i, row in enumerate(rows):
            out.paste(header(row, world), (0, i * 200))
        out.save(sheet)


if __name__ == "__main__":
    main(sys.argv[1:])
