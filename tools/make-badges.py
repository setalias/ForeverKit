# Paints the family's lettered badges: media/badge_<initials>.tga (64x64, 32-bit).
# One shared look: beveled gold ring, heavy gold letters, and the same enamel on every badge,
# half Alliance blue and half Horde red.
# Font: Bevan (SIL OFL 1.1, only the painted letters ship, not the font):
#   curl -sSL -o /tmp/fonts/Bevan.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/bevan/Bevan-Regular.ttf"
# Run: python3 tools/make-badges.py [out dir]   (default /tmp/badge/; copy the .tga files to media/)
# A new addon: add its initials to BADGES below, and to BADGES in Settings.lua.
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = os.environ.get("BADGE_FONT", "/tmp/fonts/Bevan.ttf")
SQUEEZE = {2: 0.82, 3: 0.66}  # letter width by count (1 = as the font draws them): narrower letters stand taller
OUT = 64  # final size
S = 8  # supersampling
N = OUT * S

BADGES = ("BN", "PYB", "PP", "TR", "GS")
ALLIANCE = (28, 92, 230)  # left half
HORDE = (226, 36, 26)  # right half
TILT = 18  # degrees the dividing line leans from upright
SEED = 7  # the painted clouds are the same on every badge

LIGHT = np.array([-0.45, -0.65, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def blur(a, radius):
    """Gaussian blur of a float array (0..1)."""
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def clouds(seed):
    """Soft painted cloud texture, 0..1, with a slow swirl."""
    rng = np.random.default_rng(seed)
    total = np.zeros((N, N), np.float32)
    weight = 0
    for cells, w in ((5, 1.0), (10, 0.6), (20, 0.35), (40, 0.18)):
        small = rng.random((cells, cells)).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((N, N), Image.BICUBIC)
        total += w * np.asarray(im, np.float32) / 255
        weight += w
    c = total / weight
    return (c - c.min()) / (c.max() - c.min())


def letters(text, width, height):
    """Mask (0..1) of the text, as large as fits width x height, centred."""
    squeeze = SQUEEZE.get(len(text), 1)
    size = int(N * 0.7)
    while True:
        f = ImageFont.truetype(FONT, size)
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        spacing = -size * (0.035 if len(text) < 3 else 0.02)
        # lay the letters out one by one, so the tracking can be tightened
        xs, x = [], 0
        for ch in text:
            l, t, r, b = d.textbbox((0, 0), ch, font=f)
            xs.append((x - l, ch))
            x += (r - l) + spacing
        w = x - spacing
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        h = b - t
        if w * squeeze <= width and h <= height:
            break
        size -= 2
    im = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(im)
    x0 = (N - w) / 2
    y0 = (N - h) / 2 - t
    for dx, ch in xs:
        d.text((x0 + dx, y0), ch, font=f, fill=255)
    if squeeze != 1:
        narrow = im.resize((int(N * squeeze), N), Image.LANCZOS)
        im = Image.new("L", (N, N), 0)
        im.paste(narrow, ((N - narrow.width) // 2, 0))
    return np.asarray(im, np.float32) / 255


def grow(mask, px):
    """The mask widened by px (supersampled pixels), still antialiased."""
    return smooth(0.5 - 0.25, 0.5 + 0.25, blur(mask, px) * (1 + px * 0.9))


def badge(text):
    seed = SEED
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    c = (N - 1) / 2
    dx, dy = xx - c, yy - c
    r = np.sqrt(dx * dx + dy * dy)
    ux, uy = dx / np.maximum(r, 1e-3), dy / np.maximum(r, 1e-3)
    aa = 0.75  # edge softness in supersampled pixels

    Ro = 31.0 * S  # outer edge of the ring
    Ri = Ro - 5.6 * S  # inner edge of the ring
    # which side of the dividing line: 0 = Alliance blue, 1 = Horde red, blended over a soft edge
    slant = np.tan(np.radians(TILT))
    side = smooth(-1.1 * S, 1.1 * S, dx + dy * slant)[..., None]
    col = (np.array(ALLIANCE, np.float32) * (1 - side) + np.array(HORDE, np.float32) * side) / 255

    rgb = np.zeros((N, N, 3), np.float32)

    # --- enamel -------------------------------------------------------------------------
    cl = clouds(seed)
    # glow sits a little below centre, behind the letters
    g = np.sqrt(dx * dx + (dy - 2 * S) ** 2) / Ri
    glow = np.clip(1 - g, 0, 1) ** 1.25
    tone = 0.30 + 0.74 * glow
    tone = tone * (0.55 + 0.90 * cl)  # painted, uneven
    deep = col * np.array([0.55, 0.5, 0.6], np.float32)  # edges lean darker and cooler
    enamel = deep * 0.35 + (col - deep * 0.35) * tone[..., None]
    # hot core: pushes toward a lighter tint of the colour at the very centre
    core = (np.clip(1 - g * 1.5, 0, 1) ** 2 * (0.6 + 0.4 * cl))[..., None]
    enamel = enamel + (1 - enamel) * core * 0.22
    # the ring's shadow falls on the enamel from the top left
    sh = np.sqrt((dx - LIGHT[0] * 3.0 * S) ** 2 + (dy - LIGHT[1] * 3.0 * S) ** 2)
    shadow = smooth(Ri - 6.5 * S, Ri + 0.5 * S, sh)
    enamel = enamel * (1 - 0.58 * shadow[..., None])
    # and a faint bounce of light along the bottom right rim
    bounce = smooth(Ri - 3.5 * S, Ri, r) * np.clip(-(ux * LIGHT[0] + uy * LIGHT[1]), 0, 1)
    enamel = enamel + col * (0.28 * bounce[..., None])
    # the two paints meet in a slightly darker line
    meet = smooth(2.2 * S, 0.0, np.abs(dx + dy * slant))[..., None]
    enamel = enamel * (1 - 0.30 * meet)
    rgb[:] = enamel

    # --- gold ring ----------------------------------------------------------------------
    t = np.clip((r - Ri) / (Ro - Ri), 0, 1)
    # rounded profile with a flat-ish top: normal leans out at the rim, in at the bore
    lean = -np.cos(np.pi * t) * 0.92
    nz = np.sqrt(np.clip(1 - lean * lean, 0, 1))
    nx, ny = ux * lean, uy * lean
    diff = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    half = LIGHT + np.array([0, 0, 1.0])
    half = half / np.linalg.norm(half)
    spec = np.clip(nx * half[0] + ny * half[1] + nz * half[2], 0, 1) ** 28
    rng = np.random.default_rng(seed + 99)
    ang = np.arctan2(dy, dx)
    # hand-hammered: brightness wanders slowly around the ring
    waves = sum(a * np.sin(k * ang + p) for a, k, p in zip((0.07, 0.05, 0.04), (3, 7, 13), rng.random(3) * 6.28))
    gold_dark = np.array([0.30, 0.17, 0.04], np.float32)
    gold_mid = np.array([0.86, 0.62, 0.20], np.float32)
    gold_hot = np.array([1.0, 0.95, 0.70], np.float32)
    shade = np.clip(0.12 + 1.05 * diff + waves, 0, 1.2)[..., None]
    ring = gold_dark + (gold_mid - gold_dark) * shade
    ring = ring + (gold_hot - ring) * np.clip(spec * 0.95, 0, 1)[..., None]
    # the enamel colour reflects faintly in the bore of the ring
    ring = ring + col * (0.22 * smooth(0.45, 0.0, t) * (1 - diff))[..., None]
    # dark seams at both edges
    seam = np.maximum(smooth(1.4 * S, 0.2 * S, np.abs(r - Ri)), smooth(1.3 * S, 0.2 * S, np.abs(r - Ro)))
    ring = ring * (1 - 0.72 * seam[..., None])
    ring_a = smooth(Ri - aa, Ri + aa, r)
    rgb = rgb * (1 - ring_a[..., None]) + ring * ring_a[..., None]

    # --- letters ------------------------------------------------------------------------
    inner = 2 * Ri
    mask = letters(text, inner * (0.80 if len(text) < 3 else 0.86), inner * 0.52)
    outline = grow(mask, 1.45 * S)
    inside = smooth(Ri + aa, Ri - aa, r)
    # coloured halo, then a soft drop shadow, both only on the enamel
    halo = blur(outline, 3.2 * S) * inside
    rgb = rgb + (col * 0.5 + 0.5) * (halo * 0.34)[..., None]
    drop = np.roll(np.roll(blur(outline, 1.6 * S), int(1.3 * S), axis=0), int(0.8 * S), axis=1) * inside
    rgb = rgb * (1 - 0.82 * drop[..., None])
    edge = np.array([0.085, 0.045, 0.012], np.float32)
    oa = (outline * inside)[..., None]
    rgb = rgb * (1 - oa) + edge * oa
    # face: cream at the top to deep amber at the bottom, chiselled by a top-left light
    ys = np.where(mask.max(axis=1) > 0.5)[0]
    top, bot = ys.min(), ys.max()
    v = np.clip((yy - top) / max(1, bot - top), 0, 1)
    face_top = np.array([1.0, 0.95, 0.72], np.float32)
    face_mid = np.array([0.99, 0.78, 0.30], np.float32)
    face_bot = np.array([0.80, 0.50, 0.13], np.float32)
    v3 = v[..., None]
    face = np.where(v3 < 0.5, face_top + (face_mid - face_top) * (v3 * 2), face_mid + (face_bot - face_mid) * (v3 * 2 - 1))
    hmap = blur(mask, 1.5 * S)
    gy, gx = np.gradient(hmap)
    k = 1.5 * S * 2.2
    lit = -(gx * LIGHT[0] + gy * LIGHT[1]) * k  # + on edges facing the light
    face = face + (1 - face) * np.clip(lit, 0, 1)[..., None] * 0.85
    face = face * (1 - np.clip(-lit, 0, 1)[..., None] * 0.62)
    # a thin sheen line across the upper third, like polished metal
    sheen = np.exp(-(((v - 0.30) / 0.10) ** 2)) * 0.16
    face = face + (1 - face) * sheen[..., None]
    ma = mask[..., None]
    rgb = rgb * (1 - ma) + face * ma

    # --- alpha, with a thin dark keyline so it holds on any background -------------------
    alpha = smooth(Ro + 0.9 * S + aa, Ro + 0.9 * S - aa, r)
    key = smooth(Ro - 0.2 * S, Ro + 0.5 * S, r)[..., None]
    rgb = rgb * (1 - key) + np.array([0.05, 0.03, 0.01], np.float32) * key

    rgb = np.clip(rgb, 0, 1)
    # downsample premultiplied, then un-premultiply and bleed colour under the clear pixels
    pm = np.dstack([rgb * alpha[..., None], alpha])
    im = Image.fromarray((pm * 255 + 0.5).astype(np.uint8), "RGBA").resize((OUT, OUT), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    al = a[..., 3:4]
    out = np.where(al > 0.004, a[..., :3] / np.maximum(al, 0.004), np.array([0.05, 0.03, 0.01], np.float32))
    res = np.dstack([np.clip(out, 0, 1), al])
    return Image.fromarray((res * 255 + 0.5).astype(np.uint8), "RGBA")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/badge"
    os.makedirs(out, exist_ok=True)
    ims = []
    for name in BADGES:
        im = badge(name)
        im.save(os.path.join(out, "badge_%s.png" % name))
        im.save(os.path.join(out, "badge_%s.tga" % name))
        ims.append(im)
    # preview: full size, then the sizes the game shows them at, on a dark tile
    sizes = (64, 32, 24, 20)
    pv = Image.new("RGBA", (len(ims) * 84 + 16, 190), (22, 18, 14, 255))
    for i, im in enumerate(ims):
        y = 10
        for s in sizes:
            pv.alpha_composite(im.resize((s, s), Image.LANCZOS), (16 + i * 84 + (64 - s) // 2, y))
            y += s + 12
    pv.resize((pv.width * 3, pv.height * 3), Image.NEAREST).save(os.path.join(out, "preview.png"))


main()
