# Makes the family's addon icons, media/badge_<initials>.tga (64x64, 32-bit), from the painted
# art in art/<initials>.png (512 px copies of the 1254 px originals). The art is cropped a little
# toward its subject, scaled down in linear light and sharpened so it stays crisp at the 20 to
# 32 px the game shows it at.
# Run from the repo root: python3 tools/make-icons.py [preview.png]
# A new addon: add art/<initials>.png and a line in ICONS below, and its initials to BADGES in
# Settings.lua.
import sys
import numpy as np
from PIL import Image, ImageFilter

OUT = 64
# initials -> crop box in fractions of the art (left, top, right, bottom), always square
ICONS = {
    "BN": (0.01, 0.01, 0.97, 0.97),  # open backpack, coin
    "PYB": (0.00, 0.00, 1.00, 1.00),  # overstuffed bag, ring
    "PP": (0.06, 0.00, 0.94, 0.88),  # lightning totem
    "TR": (0.03, 0.05, 0.93, 0.95),  # flask and hourglass
    "GS": (0.13, 0.05, 0.99, 0.91),  # flying letter
    "GF": (0.09, 0.03, 0.91, 0.85),  # bobber
}


def shrink(im, size):
    """Area-averaged downscale in linear light (keeps glows and dark edges true)."""
    a = (np.asarray(im, np.float32) / 255) ** 2.2
    out = np.dstack([np.asarray(Image.fromarray(a[..., i], "F").resize((size, size), Image.BOX)) for i in range(3)])
    return Image.fromarray((np.clip(out, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8), "RGB")


def icon(name):
    box = ICONS[name]
    art = Image.open("art/%s.png" % name).convert("RGB")
    w, h = art.size
    art = art.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
    # down to twice the size first, sharpen there, then the last halving: crisp without halos
    mid = shrink(art.resize((OUT * 4, OUT * 4), Image.LANCZOS), OUT * 2)
    mid = mid.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=0))
    im = shrink(mid, OUT).filter(ImageFilter.UnsharpMask(radius=0.7, percent=60, threshold=0))
    # a darker outermost pixel, so the square holds its edge on any background
    a = np.asarray(im, np.float32)
    edge = np.ones((OUT, OUT), np.float32)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = 0.55
    a = a * edge[..., None]
    out = Image.fromarray((a + 0.5).astype(np.uint8), "RGB").convert("RGBA")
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
