# Makes the family's addon icons, media/badge_<initials>.tga (64x64, 32-bit), from the painted
# art in art/<initials>.png (512 px copies of the 1254 px originals, each on a black background).
# The art is cropped to its subject with a little black around it, scaled down in linear light
# and sharpened so it stays crisp at the 20 to 32 px the game shows it at.
# Run from the repo root: python3 tools/make-icons.py [preview.png]
# A new addon: add art/<initials>.png and its initials to ICONS below and to BADGES in
# Settings.lua.
import sys
import numpy as np
from PIL import Image, ImageFilter

OUT = 64
ICONS = ("BN", "PYB", "PP", "TR", "FS", "GS", "GF", "PET", "BL", "MS", "LS")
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


def main():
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
