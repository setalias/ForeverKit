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
        dark = m
        for step in [9] * (edge // 4):  # several small steps: a large filter is slow
            dark = dark.filter(ImageFilter.MaxFilter(step))
        dark = dark.filter(ImageFilter.GaussianBlur(3))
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

# ---------------------------------------------------------------- pages of the other addons
# Every page shows what it is about. PP = PanicProtocol, and so on.
FLAME, SKY, EARTH = ((255, 176, 60), (214, 62, 16)), ((190, 226, 255), (92, 150, 214)), ((206, 160, 98), (122, 80, 38))
FEL = ((150, 236, 84), (44, 132, 24))
PAGES = {}  # name -> picture, saved below where it is used


def page(name):
    def wrap(f):
        im = new()
        PAGES[name] = f(im) or im
        return f
    return wrap


def poly(*points):
    return lambda d: d.polygon(points, fill=255)


def stroke(points, width):
    def f(d):
        d.line(points, fill=255, width=width, joint="curve")
        for x, y in (points[0], points[-1]):
            r = width / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return f


def turned(im, angle):
    return im.rotate(angle, Image.BICUBIC, center=(256, 256))


@page("options")
def _(im):
    paint(im, ImageChops.subtract(mask(teeth), mask(circle(256, 256, 70))), STEEL)


@page("commands")
def _(im):
    shape(im, lambda d: (d.rounded_rectangle((24, 40, 488, 372), 96, fill=255), d.polygon([(110, 340), (250, 340), (104, 484)], fill=255)), WHITE)
    shape(im, poly((286, 96), (346, 96), (226, 316), (166, 316)), BROWN, 0, False)


@page("preview")  # play a fight without one
def _(im):
    shape(im, circle(256, 256, 222), GREEN)
    shape(im, poly((196, 140), (196, 372), (388, 256)), WHITE, 0, False)


@page("hud")  # the panel: tiles in a row
def _(im):
    plate(im, (8, 136, 496, 240), 48)
    for i, c in enumerate((SKY, FLAME, GREEN)):
        block(im, 50 + i * 144, 186, 172 + i * 144, 326, 22, c, 8)


def blade(colors=STEEL, grip=WOOD):
    im = new()
    shape(im, poly((256, 6), (298, 62), (298, 336), (214, 336), (214, 62)), colors)
    shape(im, poly((256, 6), (298, 62), (298, 336), (256, 336)), ((180, 188, 200), (100, 108, 120)), 0, False)
    block(im, 142, 330, 370, 374, 20, GOLD, 14)
    block(im, 230, 372, 282, 472, 14, grip, 14)
    shape(im, circle(256, 480, 28), GOLD, 12)
    return im


@page("swords")
def _(im):
    im.alpha_composite(turned(blade(), 42))
    im.alpha_composite(turned(blade(), -42))


def fire(im, colors):
    shape(im, lambda d: (d.ellipse((92, 200, 420, 500), fill=255), d.polygon([(268, 4), (340, 150), (418, 330), (96, 330), (120, 200), (180, 240)], fill=255),
                         d.polygon([(408, 330), (420, 150), (330, 260)], fill=255)), colors)


@page("weapon")  # a blade with its buff
def _(im):
    fire(im, FLAME)
    im.alpha_composite(blade())


@page("totemgroup")  # the four elements, where they stand
def _(im):
    for (x, y), c in zip(((256, 100), (412, 256), (256, 412), (100, 256)), (FLAME, BLUE, EARTH, SKY)):
        shape(im, poly((x, y - 92), (x + 92, y), (x, y + 92), (x - 92, y)), c, 12)


def totem():
    im = new()
    block(im, 176, 380, 336, 500, 20, EARTH)
    block(im, 150, 216, 362, 392, 34, WOOD)
    shape(im, poly((150, 236), (30, 176), (30, 262), (150, 316)), GOLD, 14)
    shape(im, poly((362, 236), (482, 176), (482, 262), (362, 316)), GOLD, 14)
    block(im, 168, 40, 344, 226, 34, FLAME)
    for y, c in ((116, WHITE), (292, WHITE)):
        shape(im, circle(216, y, 24), c, 0, False)
        shape(im, circle(296, y, 24), c, 0, False)
    block(im, 200, 168, 312, 192, 10, BROWN, 0)
    block(im, 206, 342, 306, 364, 10, BROWN, 0)
    return im


@page("picker")
def _(im):
    im.alpha_composite(totem())


@page("totems")  # a slot with nothing standing in it
def _(im):
    plate(im, (14, 14, 484, 484), 60)
    ghost = totem().resize((360, 360), Image.LANCZOS)
    ghost.putalpha(ghost.getchannel("A").point(lambda v: v * 45 // 100))
    im.alpha_composite(ghost, (76, 76))
    shape(im, circle(398, 112, 92), RED, 12)
    block(im, 380, 56, 416, 124, 14, WHITE, 0)
    shape(im, circle(398, 152, 19), WHITE, 0, False)


@page("shield")
def _(im):
    def crest(k):
        return poly(*[(256 + (x - 256) * k, 250 + (y - 250) * k) for x, y in
                      ((256, 20), (330, 66), (456, 80), (448, 250), (400, 370), (256, 490), (112, 370), (64, 250), (56, 80), (182, 66))])
    shape(im, crest(1), GOLD)
    shape(im, crest(.78), BLUE, 0)


@page("health")
def _(im):
    shape(im, lambda d: (d.ellipse((24, 60, 280, 316), fill=255), d.ellipse((232, 60, 488, 316), fill=255),
                         d.polygon([(46, 248), (466, 248), (256, 484)], fill=255), d.rectangle((140, 180, 372, 260), fill=255)), RED)
    shape(im, circle(136, 148, 34), ((255, 214, 206), (255, 170, 160)), 0, False)


@page("mana")
def _(im):
    shape(im, lambda d: (d.ellipse((92, 172, 420, 500), fill=255), d.polygon([(256, 8), (398, 260), (114, 260)], fill=255)), BLUE)
    shape(im, circle(190, 352, 36), ((220, 240, 255), (170, 210, 250)), 0, False)


@page("alerts")
def _(im):
    shape(im, lambda d: d.line([(256, 60), (468, 440), (44, 440), (256, 60), (468, 440)], fill=255, width=72, joint="curve"), RED)
    shape(im, poly((256, 60), (468, 440), (44, 440)), RED, 0, False)
    block(im, 230, 180, 282, 330, 20, WHITE, 0)
    shape(im, circle(256, 384, 30), WHITE, 0, False)


@page("food")  # a drumstick
def _(im):
    leg = new()
    block(leg, 228, 300, 284, 456, 22, CREAM)
    shape(leg, lambda d: (d.ellipse((190, 420, 266, 496), fill=255), d.ellipse((246, 420, 322, 496), fill=255)), CREAM)
    shape(leg, lambda d: (d.ellipse((126, 10, 386, 280), fill=255), d.polygon([(136, 190), (376, 190), (300, 350), (212, 350)], fill=255)), WOOD)
    shape(leg, lambda d: d.ellipse((176, 54, 236, 130), fill=255), ((255, 206, 150), (238, 176, 112)), 0, False)
    return turned(leg, -42)


@page("tracking")  # an herb
def _(im):
    leaf = new()
    shape(leaf, lambda d: d.line([(256, 300), (256, 500)], fill=255, width=30), FEL)
    paint(leaf, ImageChops.multiply(mask(circle(406, 200, 250)), mask(circle(106, 200, 250))), GREEN)
    shape(leaf, lambda d: (d.line([(256, 60), (256, 400)], fill=255, width=14), d.line([(256, 190), (200, 130)], fill=255, width=12),
                           d.line([(256, 190), (312, 130)], fill=255, width=12), d.line([(256, 290), (190, 220)], fill=255, width=12),
                           d.line([(256, 290), (322, 220)], fill=255, width=12)), ((24, 92, 14), (16, 66, 10)), 0, False)
    for a in (58, -58, 0):
        im.alpha_composite(leaf.resize((400, 400), Image.LANCZOS).rotate(a, Image.BICUBIC, center=(200, 392)), (56, 20) if a == 0 else (56, 64))


@page("target")  # focus: rings and a dot
def _(im):
    for r, c in ((228, RED), (164, WHITE), (102, RED), (42, WHITE)):
        shape(im, circle(256, 256, r), c, 16 if r == 228 else 0, r == 228)


@page("ankh")
def _(im):
    ring = ImageChops.subtract(mask(lambda d: d.ellipse((142, 14, 370, 272), fill=255)), mask(lambda d: d.ellipse((202, 78, 310, 218), fill=255)))
    arms = mask(lambda d: (d.polygon([(226, 250), (286, 250), (308, 496), (204, 496)], fill=255),
                           d.polygon([(256, 268), (440, 240), (440, 346), (256, 318), (72, 346), (72, 240)], fill=255)))
    paint(im, ImageChops.lighter(ring, arms), GOLD)


@page("bolt")
def _(im):
    shape(im, poly((310, 8), (92, 292), (236, 292), (186, 504), (422, 196), (276, 196)), ((190, 232, 255), (54, 132, 236)))


@page("seal")  # a glowing seal
def _(im):
    def rays(d):
        for i in range(12):
            a = math.pi / 6 * i
            c, s = math.cos(a), math.sin(a)
            d.polygon([(256 + c * r - s * w, 256 + s * r + c * w) for r, w in ((130, 40), (244, 0), (130, -40))], fill=255)
        d.ellipse((96, 96, 416, 416), fill=255)
    shape(im, rays, GOLD)
    shape(im, circle(256, 256, 118), CREAM, 8)
    shape(im, lambda d: (d.rounded_rectangle((232, 166, 280, 346), 10, fill=255), d.rounded_rectangle((184, 206, 328, 254), 10, fill=255)), ((230, 150, 30), (190, 100, 10)), 0, False)


@page("upkeep")  # an aura around you
def _(im):
    halo = ImageChops.subtract(mask(lambda d: d.ellipse((24, 20, 488, 484), fill=255)), mask(lambda d: d.ellipse((74, 70, 438, 434), fill=255)))
    paint(im, halo, GOLD)
    shape(im, lambda d: (d.ellipse((186, 104, 326, 244), fill=255), d.pieslice((118, 256, 394, 560), 180, 360, fill=255)), CREAM)


@page("strikes")
def _(im):
    t = new()
    block(t, 230, 180, 282, 508, 18, WOOD)
    block(t, 96, 40, 416, 216, 26, STEEL)
    block(t, 196, 30, 316, 226, 18, GOLD, 14)
    return turned(t, -38)


@page("sleep")
def _(im):
    moon = ImageChops.subtract(mask(circle(236, 268, 218)), mask(circle(330, 190, 188)))
    paint(im, moon, ((255, 236, 160), (226, 176, 70)))
    for x, y, s in ((306, 96, 130), (410, 26, 80)):
        shape(im, lambda d: d.line([(x, y), (x + s, y), (x, y + s), (x + s, y + s)], fill=255, width=max(22, s // 4), joint="curve"), WHITE, 10)


@page("bobber")
def _(im):
    shape(im, lambda d: d.line([(256, 10), (256, 120)], fill=255, width=26), STEEL)
    ball = mask(circle(256, 270, 170))
    paint(im, ball, WHITE)
    paint(im, ImageChops.multiply(ball, mask(lambda d: d.rectangle((0, 0, 512, 262), fill=255))), RED, 0)
    shape(im, lambda d: d.ellipse((160, 146, 226, 204), fill=255), ((255, 200, 190), (250, 150, 140)), 0, False)
    shape(im, lambda d: [d.arc((-60 + i * 160, 392, 100 + i * 160, 500), 180, 360, fill=255, width=34) for i in range(5)], BLUE, 12)


@page("paw")
def _(im):
    shape(im, lambda d: (d.ellipse((134, 240, 378, 440), fill=255), d.ellipse((92, 320, 250, 478), fill=255), d.ellipse((262, 320, 420, 478), fill=255)), WOOD)
    for box in ((26, 176, 134, 316), (128, 40, 242, 206), (270, 40, 384, 206), (378, 176, 486, 316)):
        shape(im, lambda d: d.ellipse(box, fill=255), WOOD)


@page("flame")  # fel fire
def _(im):
    fire(im, FEL)
    shape(im, lambda d: (d.ellipse((172, 320, 340, 482), fill=255), d.polygon([(262, 210), (336, 390), (176, 390)], fill=255)), ((244, 255, 170), (190, 240, 90)), 0, False)


@page("bow")
def _(im):
    t = new()
    shape(t, lambda d: d.line([(176, 26), (176, 486)], fill=255, width=12), CREAM, 8)
    shape(t, lambda d: d.arc((-10, 16, 380, 496), -68, 68, fill=255, width=46), WOOD)
    shape(t, lambda d: d.line([(60, 256), (440, 256)], fill=255, width=24), CREAM, 12)
    shape(t, poly((416, 196), (508, 256), (416, 316)), STEEL, 12)
    shape(t, poly((14, 206), (84, 206), (122, 256), (84, 306), (14, 306), (52, 256)), RED, 12)
    return turned(t, 45)


@page("chat")  # words, one of them struck out
def _(im):
    shape(im, lambda d: (d.rounded_rectangle((24, 40, 488, 372), 96, fill=255), d.polygon([(110, 340), (250, 340), (104, 484)], fill=255)), WHITE)
    for box, c in (((104, 116, 408, 160), BROWN), ((104, 250, 330, 294), BROWN), ((104, 184, 408, 228), RED)):
        block(im, *box, 20, c, 0)


@page("groups")  # people
def _(im):
    for x, y, k, c in ((130, 60, .8, SKY), (382, 60, .8, SKY), (256, 96, 1, BLUE)):
        shape(im, lambda d: (d.ellipse((x - 78 * k, y, x + 78 * k, y + 156 * k), fill=255), d.pieslice((x - 140 * k, y + 172 * k, x + 140 * k, y + 560 * k), 180, 360, fill=255)), c)


@page("bars")  # buttons on a bar
def _(im):
    plate(im, (6, 150, 500, 212), 40)
    for i, c in enumerate((FLAME, BLUE, FEL)):
        block(im, 44 + i * 148, 190, 172 + i * 148, 322, 18, c, 8)


@page("chains")  # first, second, third
def _(im):
    for i, c in enumerate((GOLD, STEEL, ((222, 150, 92), (142, 80, 40)))):
        y = 92 + i * 164
        shape(im, circle(84, y, 62), c, 12)
        block(im, 176, y - 32, 492 - i * 56, y + 32, 28, WHITE, 12)


@page("macros")  # a page you wrote, with a pen
def _(im):
    block(im, 50, 30, 372, 486, 30, CREAM)
    for y, x2 in ((116, 316), (196, 316), (276, 240)):
        block(im, 104, y, x2, y + 34, 14, ((160, 120, 80), (130, 90, 54)), 0)
    pen = new()
    block(pen, 224, 40, 288, 370, 14, GOLD)
    shape(pen, poly((224, 366), (288, 366), (256, 456)), BROWN, 12)
    im.alpha_composite(turned(pen, -38).crop((0, 0, N - 96, N - 60)), (96, 60))


USED = {
    "panicprotocol": ("options", "preview", "commands", "hud", "swords", "totemgroup", "picker", "shield", "health", "mana", "alerts",
                      "food", "tracking", "target", "ankh", "bolt", "weapon", "totems", "seal", "upkeep", "strikes", "sleep"),
    "gofish": ("bobber", "swords", "commands"),
    "permapet": ("paw", "flame", "bow"),
    "baleen": ("chat", "groups"),
    "macrostack": ("bars", "chains", "macros", "options", "commands"),
}
for addon, names in USED.items():
    for name in names:
        os.makedirs(os.path.join(ROOT, addon, "media"), exist_ok=True)
        save(PAGES[name], "%s/media/page-%s.tga" % (addon, name))
