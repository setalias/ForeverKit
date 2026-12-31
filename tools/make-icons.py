# Makes the family's addon icons, media/badge_<initials>.tga (64x64, 32-bit), from the painted
# art in art/<initials>.png (512 px copies of the 1254 px originals, each on a black background).
# The art is cropped to its subject with a little black around it, scaled down in linear light
# and sharpened so it stays crisp at the 20 to 32 px the game shows it at.
# Run from the repo root: python3 tools/make-icons.py [preview.png]
# A new addon: add art/<initials>.png and its initials to ICONS below and to BADGES in
# Settings.lua.
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = 64
ICONS = ("BN", "PYB", "PP", "TR", "FS", "GS", "GF", "PET", "BL", "MS", "LS")
# The addons that sit inside another one's menu, each with points in black the subject closes in.
CUT = {"PYB": (), "FS": (), "LS": ((141, 365), (330, 370))}
PAD = 0.045  # black kept around the subject, as a fraction of the cropped square


def subject(art):
    """The square around everything that is not background black, padded and kept inside the art."""
    lum = np.asarray(art.convert("L").filter(ImageFilter.GaussianBlur(2)), np.float32)
    ys, xs = np.where(lum > 26)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    w, h = art.size
    side = min(max(x1 - x0, y1 - y0) / (1 - 2 * PAD), w, h)
    cx = min(max((x0 + x1) / 2, side / 2), w - side / 2)
    cy = min(max((y0 + y1) / 2, side / 2), h - side / 2)
    return tuple(int(round(v)) for v in (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2))


def shrink(im, size):
    """Area-averaged downscale in linear light (keeps glows and dark edges true)."""
    a = (np.asarray(im, np.float32) / 255) ** 2.2
    out = np.dstack([np.asarray(Image.fromarray(a[..., i], "F").resize((size, size), Image.BOX)) for i in range(3)])
    return Image.fromarray((np.clip(out, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8), "RGB")


def icon(name):
    art = Image.open("art/%s.png" % name).convert("RGB")
    art = art.crop(subject(art))
    # down to twice the size first, sharpen there, then the last halving: crisp without halos
    mid = shrink(art.resize((OUT * 4, OUT * 4), Image.LANCZOS), OUT * 2)
    mid = mid.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=0))
    im = shrink(mid, OUT).filter(ImageFilter.UnsharpMask(radius=0.7, percent=60, threshold=0))
    out = im.convert("RGBA")
    out.save("media/badge_%s.tga" % name)
    return out


def cutout(name):
    """The art without its black background, for the menu: media/cut_<initials>.tga."""
    art = Image.open("art/%s.png" % name).convert("RGB")
    bright = Image.fromarray(np.asarray(art).max(axis=2))
    # the black that reaches in from the edges; dark spots inside the subject stay
    dark = bright.filter(ImageFilter.GaussianBlur(1)).point(lambda v: 0 if v < 30 else 255)
    dark = dark.crop((-1, -1, dark.width + 1, dark.height + 1))
    for x, y in ((-1, -1),) + CUT[name]:
        if dark.getpixel((x + 1, y + 1)) == 0:
            ImageDraw.floodfill(dark, (x + 1, y + 1), 128)
    solid = dark.crop((1, 1, dark.width - 1, dark.height - 1)).point(lambda v: 0 if v == 128 else 255)
    solid = solid.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    # sparks and glows fade with their own light, so no black rim is left
    light = np.clip((np.asarray(bright, np.float32) - 24) / 80, 0, 1)
    alpha = np.maximum(np.asarray(solid, np.float32) / 255, light)
    box = Image.fromarray((alpha * 255).astype(np.uint8)).point(lambda v: 255 if v > 90 else 0).getbbox()
    side = max(box[2] - box[0], box[3] - box[1]) * 1.02
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    area = tuple(int(round(v)) for v in (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2))
    # shrink the color times its alpha, so the black around it does not bleed in
    rgb = np.asarray(art, np.float32) / 255 * alpha[..., None]
    small = [np.asarray(Image.fromarray(c, "F").crop(area).resize((OUT, OUT), Image.BOX))
             for c in (rgb[..., 0], rgb[..., 1], rgb[..., 2], alpha.astype(np.float32))]
    a = np.maximum(small[3], 1e-3)
    # brighter than on black, where the dark paint had the contrast to itself
    out = np.dstack([np.clip(c / a, 0, 1) ** 0.75 for c in small[:3]] + [np.clip(small[3], 0, 1)])
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")
    im.save("media/cut_%s.tga" % name)
    return im


def main():
    for name in CUT:
        cutout(name)
    ims = [icon(n) for n in ICONS]
    if len(sys.argv) > 1:
        # the sizes the game shows them at, on a dark tile
        sizes = (64, 36, 32, 24, 20)
        pv = Image.new("RGBA", (len(ims) * 84 + 16, 240), (22, 18, 14, 255))
        for i, im in enumerate(ims):
            y = 10
            for s in sizes:
                pv.alpha_composite(im.resize((s, s), Image.BILINEAR), (16 + i * 84 + (64 - s) // 2, y))
                y += s + 12
        pv.resize((pv.width * 3, pv.height * 3), Image.NEAREST).save(sys.argv[1])


main()
