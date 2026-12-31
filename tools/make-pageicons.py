#!/usr/bin/env python3
"""Draws the settings menu's page icons that show an addon's own things (a key cap, the popup) and writes them into the addon checkouts beside this one, as 64 px TGAs. Shapes are bold, with a dark
edge like the bag marks, because the menu's list shows them at about 20 px.
Usage: tools/make-pageicons.py            (needs Pillow and numpy)"""
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
N = 512
GOLD, GREEN, RED = ((255, 226, 110), (214, 140, 22)), ((150, 245, 110), (40, 150, 30)), ((255, 110, 90), (185, 20, 16))
WHITE, BROWN = ((255, 255, 255), (196, 190, 176)), ((92, 62, 36), (44, 28, 16))


def art(path):
    im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
    return im.crop(im.getbbox())


def mask(draw):
    m = Image.new("L", (N, N), 0)
    draw(ImageDraw.Draw(m))
    return m


def paint(im, m, colors, edge=16, rim=True):
    """Lays mask m on im: a dark edge, a top to bottom fade between colors, a light rim along the top."""
    top, low = colors
    if edge:
        dark = m.filter(ImageFilter.MaxFilter(edge * 2 + 1)).filter(ImageFilter.GaussianBlur(3))
        im.alpha_composite(Image.merge("RGBA", [Image.new("L", (N, N), 12)] * 3 + [dark]))
    box = m.getbbox()
    fade = Image.new("RGBA", (N, N))
    d = ImageDraw.Draw(fade)
    for y in range(box[1], box[3]):
        t = (y - box[1]) / max(1, box[3] - box[1])
        d.line([(0, y), (N, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, low)) + (255,))
    fade.putalpha(m)
    im.alpha_composite(fade)
    if rim:
        light = ImageChops.subtract(m, ImageChops.offset(m, 0, 12)).filter(ImageFilter.GaussianBlur(3))
        im.alpha_composite(Image.merge("RGBA", [Image.new("L", (N, N), 255)] * 3 + [light.point(lambda v: v * 0.55)]))


def put(im, picture, box):
    """Fits picture into box, keeping its shape."""
    x, y, w, h = box
    k = min(w / picture.width, h / picture.height)
    p = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
    im.alpha_composite(p, (round(x + (w - p.width) / 2), round(y + (h - p.height) / 2)))


def new():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def save(im, path):
    out = im.resize((64, 64), Image.LANCZOS)
    path = os.path.join(ROOT, path)
    out.save(path)
    print("wrote", os.path.relpath(path, ROOT))


def plate(im, box, r=44):
    """The dark plaque with a gold edge that popups and slots sit on."""
    x, y, w, h = box
    paint(im, mask(lambda d: d.rounded_rectangle((x, y, x + w, y + h), r, fill=255)), GOLD, 12)
    paint(im, mask(lambda d: d.rounded_rectangle((x + 20, y + 20, x + w - 20, y + h - 20), r - 16, fill=255)),
          ((58, 42, 30), (24, 17, 12)), 0, False)


def line(im, box, colors=WHITE):
    x, y, w, h = box
    paint(im, mask(lambda d: d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=255)), colors, 0, False)


def key(im, box):
    """The loot popup's key cap with its first letter."""
    x, y, w, _ = box
    put(im, art("bagsnasty/media/loot-cap.tga"), box)
    font = ImageFont.truetype(os.path.join(ROOT, "bagsnasty/media/fonts/AlegreyaSans-MediumItalic.ttf"), round(w * 0.78))
    m = mask(lambda d: d.text((x + w * 0.48, y + w * 0.5), "F", font=font, fill=255, anchor="mm", stroke_width=round(w * 0.035)))
    paint(im, m, GOLD, 6, False)


def arrow(d, y, right):
    pts = [(40, y - 42), (290, y - 42), (290, y - 108), (472, y), (290, y + 108), (290, y + 42), (40, y + 42)]
    d.polygon([(px if right else N - px, py) for px, py in pts], fill=255)


# BagsNasty, Verdicts: a judge's gavel.
WOOD, CREAM = ((214, 146, 84), (128, 72, 34)), ((255, 246, 220), (222, 196, 150))


def block(im, x, y, x2, y2, r, colors, edge=16):
    paint(im, mask(lambda d: d.rounded_rectangle((x, y, x2, y2), r, fill=255)), colors, edge)


im = new()
block(im, 60, 436, 330, 492, 20, WOOD)
gavel = new()
block(gavel, 236, 226, 276, 520, 18, WOOD)
block(gavel, 132, 96, 380, 236, 18, WOOD)
block(gavel, 96, 78, 158, 254, 20, GOLD, 14)
block(gavel, 354, 78, 416, 254, 20, GOLD, 14)
im.alpha_composite(ImageChops.offset(gavel.rotate(48, Image.BICUBIC, center=(256, 180)), -20, 20))
save(im, "bagsnasty/media/page-verdicts.tga")

# FullSend, Mail list: an envelope. It sits in the kit, because FullSend has no media folder inside BagsNasty.
im = new()
block(im, 22, 104, 490, 410, 36, CREAM)
paint(im, mask(lambda d: d.line([(44, 128), (256, 290), (468, 128)], fill=255, width=26, joint="curve")),
      ((150, 104, 62), (120, 76, 40)), 0, False)
save(im, "foreverkit/media/mail.tga")

# PackYerBags, Swap window: one goes, one comes.
im = new()
paint(im, mask(lambda d: arrow(d, 146, True)), GREEN)
paint(im, mask(lambda d: arrow(d, 366, False)), RED)
save(im, "packyerbags/media/page-swap.tga")

# LootScooper: the key, the light on the corpse, the popup, the sound.
im = new()
key(im, (16, 16, 480, 480))
save(im, "bagsnasty/media/loot-page-key.tga")

im = new()
beam = mask(lambda d: d.polygon([(196, 0), (316, 0), (356, 408), (156, 408)], fill=255)).filter(ImageFilter.GaussianBlur(14))
fade = Image.linear_gradient("L").resize((N, N)).point(lambda v: 70 + v * 185 // 255)
im.alpha_composite(Image.merge("RGBA", [Image.new("L", (N, N), c) for c in (255, 196, 60)] + [ImageChops.multiply(beam, fade)]))
core = mask(lambda d: d.polygon([(238, 0), (274, 0), (292, 408), (220, 408)], fill=255)).filter(ImageFilter.GaussianBlur(10))
im.alpha_composite(Image.merge("RGBA", [Image.new("L", (N, N), c) for c in (255, 250, 215)] + [ImageChops.multiply(core, fade)]))
ring = ImageChops.subtract(mask(lambda d: d.ellipse((36, 300, 476, 500), fill=255)), mask(lambda d: d.ellipse((104, 340, 408, 460), fill=255)))
paint(im, ring, GOLD, 12)
save(im, "bagsnasty/media/loot-page-marker.tga")

im = new()
plate(im, (8, 96, 496, 320), 56)
key(im, (48, 146, 220, 220))
line(im, (290, 186, 170, 44))
line(im, (290, 276, 118, 44), ((190, 180, 165), (150, 140, 126)))
save(im, "bagsnasty/media/loot-page-popup.tga")

im = new()
body = mask(lambda d: (d.rounded_rectangle((30, 178, 150, 334), 20, fill=255), d.polygon([(120, 190), (268, 62), (268, 450), (120, 322)], fill=255)))
paint(im, body, GOLD)
for r in (92, 176):
    m = mask(lambda d: d.arc((286 - r, 256 - r, 286 + r, 256 + r), -48, 48, fill=255, width=42))
    paint(im, m, WHITE, 12, False)
save(im, "bagsnasty/media/loot-page-sounds.tga")

# Commands: what you type in chat.
im = new()
paint(im, mask(lambda d: (d.rounded_rectangle((24, 40, 488, 372), 96, fill=255), d.polygon([(110, 340), (250, 340), (104, 484)], fill=255))), WHITE)
paint(im, mask(lambda d: d.polygon([(286, 96), (346, 96), (226, 316), (166, 316)], fill=255)), BROWN, 0, False)
save(im, "packyerbags/media/page-commands.tga")
save(im, "lootscooper/media/page-commands.tga")

# TransmuteReminder: a bell for Notifications.
im = new()
paint(im, mask(lambda d: d.ellipse((204, 384, 308, 488), fill=255)), GOLD)
bell = mask(lambda d: (d.ellipse((222, 24, 290, 92), fill=255), d.pieslice((128, 66, 384, 322), 180, 360, fill=255),
                       d.polygon([(128, 190), (384, 190), (408, 336), (104, 336)], fill=255),
                       d.rounded_rectangle((52, 328, 460, 408), 40, fill=255)))
paint(im, bell, GOLD)
save(im, "transmutereminder/media/page-bell.tga")

# The pages that are about settings more than about a thing: a tooltip, a book, a bag giving something up,
# a padlock, a painter's palette, the mouse pointer and a gear.
BLUE, STEEL = ((120, 190, 255), (25, 95, 200)), ((225, 228, 232), (135, 142, 152))
PURPLE = ((210, 130, 255), (120, 40, 190))


def shape(im, f, colors, edge=16, rim=True):
    paint(im, mask(f), colors, edge, rim)


def circle(x, y, r):
    return lambda d: d.ellipse((x - r, y - r, x + r, y + r), fill=255)


# BagsNasty, Display: a tooltip with its verdict.
im = new()
plate(im, (14, 66, 484, 380), 52)
put(im, art("bagsnasty/media/keep.tga"), (52, 112, 130, 120))
line(im, (206, 146, 240, 46), GOLD)
line(im, (64, 268, 384, 42))
line(im, (64, 344, 270, 42), ((190, 180, 165), (150, 140, 126)))
save(im, "bagsnasty/media/page-display.tga")

# Help, in the kit: several addons have the page.
im = new()
INK = ((160, 120, 80), (130, 90, 54))
shape(im, lambda d: (d.polygon([(256, 120), (40, 76), (40, 404), (256, 448)], fill=255),
                     d.polygon([(256, 120), (472, 76), (472, 404), (256, 448)], fill=255)), CREAM)
shape(im, lambda d: d.line([(256, 120), (256, 448)], fill=255, width=16), INK, 0, False)
for y in (176, 246, 316):
    shape(im, lambda d: (d.line([(86, y - 14), (212, y + 12)], fill=255, width=20),
                         d.line([(426, y - 14), (300, y + 12)], fill=255, width=20)), INK, 0, False)
save(im, "foreverkit/media/help.tga")

# PackYerBags, What can be offered.
bag = new()
shape(bag, lambda d: d.arc((166, 24, 346, 220), 180, 360, fill=255, width=36), WOOD)
block(bag, 60, 130, 452, 470, 84, WOOD)
block(bag, 60, 130, 452, 280, 70, ((236, 176, 112), (170, 104, 54)), 10)
block(bag, 222, 240, 290, 324, 16, GOLD, 10)
im = new()
put(im, bag, (0, 90, 420, 420))
shape(im, lambda d: d.polygon([(384, 6), (504, 150), (428, 150), (428, 300), (340, 300), (340, 150), (264, 150)], fill=255), GOLD)
save(im, "packyerbags/media/page-offer.tga")

# PackYerBags, Never offer.
im = new()
bow = mask(lambda d: (d.ellipse((132, 24, 380, 272), fill=255), d.rectangle((132, 148, 380, 260), fill=255)))
hole = mask(lambda d: (d.ellipse((190, 82, 322, 214), fill=255), d.rectangle((190, 148, 322, 270), fill=255)))
paint(im, ImageChops.subtract(bow, hole), WHITE)
block(im, 76, 226, 436, 488, 44, GOLD)
shape(im, lambda d: (d.ellipse((218, 294, 294, 370), fill=255), d.polygon([(242, 350), (270, 350), (286, 436), (226, 436)], fill=255)), BROWN, 0, False)
save(im, "packyerbags/media/page-never.tga")

# TransmuteReminder, Look.
im = new()
paint(im, ImageChops.subtract(mask(lambda d: d.ellipse((16, 64, 496, 452), fill=255)),
                              mask(lambda d: d.ellipse((300, 300, 392, 378), fill=255))), WOOD)
for (x, y), colors in zip([(120, 200), (214, 128), (330, 134), (410, 220), (130, 310)], [RED, GOLD, GREEN, BLUE, PURPLE]):
    shape(im, circle(x, y, 42), colors, 5)
save(im, "transmutereminder/media/page-look.tga")

# TransmuteReminder, Clicks and more.
im = new()
shape(im, lambda d: d.polygon([(110, 24), (110, 424), (206, 340), (268, 480), (338, 450), (276, 314), (400, 304)], fill=255), WHITE)
save(im, "transmutereminder/media/page-clicks.tga")


# LootScooper, Options.
def teeth(d):
    d.ellipse((92, 92, 420, 420), fill=255)
    for i in range(8):
        c, s = math.cos(math.pi / 4 * i), math.sin(math.pi / 4 * i)
        d.polygon([(256 + c * r - s * w, 256 + s * r + c * w) for r, w in ((140, 56), (236, 38), (236, -38), (140, -56))], fill=255)


im = new()
paint(im, ImageChops.subtract(mask(teeth), mask(circle(256, 256, 70))), STEEL)
save(im, "lootscooper/media/page-options.tga")
