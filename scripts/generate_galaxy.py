"""Render a deterministic three-arm ASCII galaxy."""
from functools import lru_cache
from pathlib import Path
from itertools import combinations

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

OUTPUT = Path(__file__).resolve().parents[1] / "assets/galaxy.gif"
WIDTH, HEIGHT = 840, 480
FPS, SECONDS, TURNS = 15, 16, 1
COUNT, SEED = 2500, 713
INCLINATION, ROLL = 59, -15
LANGUAGES = ("C", "Python", "JS", "HTML", "C++", "CSS")
LABEL_SIZE, GLOW = 25, 1.7
GOLD, BG = "#FFF29A", "#0D1117"
COLORS = "FFFFFF FFF4C2 FFE066 FFBE3B FF9278 E597FF A385FF 8B5CF6 6A9FFF 60A5FA 57ECFF 67E8F9"
STOPS = [0, 35, 60, 91, 124, 158, 200, 226, 254, 288, 325, 380]
RGB = np.array([ImageColor.getrgb("#" + c) for c in COLORS.split()])
DARK = np.array(ImageColor.getrgb(BG))
SCALE = min(WIDTH / 840, HEIGHT / 480)
TAU = 2 * np.pi


@lru_cache(None)
def font(size):
    for path in ("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf",
                 "/System/Library/Fonts/Menlo.ttc", "/Library/Fonts/Courier New Bold.ttf"):
        try:
            return ImageFont.truetype(path, round(size * SCALE), index=int("Menlo" in path))
        except OSError:
            continue
    raise RuntimeError("Install DejaVu Sans Mono Bold or set a font path in font()")


@lru_cache(None)
def mask(text, size, stroke=0):
    face = font(size)
    a, b, c, d = face.getbbox(text, stroke_width=stroke)
    tile = Image.new("L", (c-a, d-b))
    ImageDraw.Draw(tile).text((-a, -b), text, 255, font=face, stroke_width=stroke)
    return tile


def spiral(r, arm):
    return arm * TAU / 3 + 2.85 * np.log((r + 45) / 333) + .32


def project(r, angle, z, t):
    # Periodic shear keeps inner orbits moving independently without winding up the arms.
    angle = angle + TURNS*t + .14*np.sin(2*t)*np.exp(-r/150)
    x, y = r*np.cos(angle), r*np.sin(angle)
    inc, roll = np.radians([INCLINATION, ROLL])
    depth = y*np.sin(inc) + z*np.cos(inc)
    y = y*np.cos(inc) - z*np.sin(inc)
    scale = SCALE / (1 - depth/4200)
    u = WIDTH/2 + scale*(x*np.cos(roll) - y*np.sin(roll))
    v = HEIGHT/2 + scale*(x*np.sin(roll) + y*np.cos(roll))
    return np.rint(u).astype(int), np.rint(v).astype(int), depth


def particles():
    rng = np.random.default_rng(SEED)
    r = rng.uniform(64, 386, COUNT)
    core = COUNT // 15
    r[:core] = 66*np.sqrt(rng.random(core))
    arm = rng.integers(3, size=COUNT)
    stream = rng.choice([-.32, 0, .34], COUNT, p=[.2, .64, .16])
    angle = spiral(r, arm) + stream + rng.normal(size=COUNT)*(.085 + 9/r)
    angle[:core] = rng.uniform(0, TAU, core)
    z = rng.normal(size=COUNT)*(7 + 5*np.exp(-r/65))
    hue = r + rng.normal(size=COUNT)*(.09*r)
    color = np.stack([np.interp(hue, STOPS, c) for c in RGB.T], axis=1)
    light = rng.uniform(.83, 1.35, COUNT)*np.clip((426-r)/92, .3, 1)
    tiles = []
    for radius in r:
        chars = "@#%&8" if radius < 57 else "*+=#x:" if radius < 142 else "...,:;**+-/<>{}[]|"
        tiles.append(mask(rng.choice(list(chars)), int(rng.integers(9, 12))))
    stars = [(int(rng.integers(WIDTH)), int(rng.integers(HEIGHT)),
              mask(rng.choice(list("........+*")), int(rng.integers(8, 13))),
              RGB[rng.choice([0, 2, 5, 8, 11])], rng.uniform(0, TAU)) for _ in range(220)]
    return r, angle, z, color, light, tiles, stars


def stamp(im, tile, x, y, color):
    im.paste(color, (x-tile.width//2, y-tile.height//2), tile)


@lru_cache(None)
def halo(name):
    tile = mask(name, LABEL_SIZE)
    pad = round(16*SCALE)
    glow = Image.new("L", (tile.width+2*pad, tile.height+2*pad))
    glow.paste(tile, (pad, pad))
    return glow.filter(ImageFilter.GaussianBlur(5*SCALE)).point(lambda p: p*GLOW)


def labels(im, t):
    boxes = []
    for i, name in enumerate(LANGUAGES):
        r = [169, 284, 177, 298, 185, 309][i]
        x, y, _ = project(r, spiral(r, i//2), 0, t)
        outline = mask(name, LABEL_SIZE, round(2*SCALE))
        w, h = outline.width//2+4, outline.height//2+4
        assert w < x < WIDTH-w and h < y < HEIGHT-h
        boxes.append((x, y, w, h))
        stamp(im, halo(name), x, y, "#FFBC42")
        stamp(im, outline, x, y, BG)
        stamp(im, mask(name, LABEL_SIZE), x, y, GOLD)
    for (x,y,w,h), (a,b,c,d) in combinations(boxes, 2):
        assert abs(x-a) > w+c or abs(y-b) > h+d


def render(scene, t):
    r, angle, z, color, light, tiles, stars = scene
    im = Image.new("RGB", (WIDTH, HEIGHT), BG)
    for u, v, tile, rgb, phase in stars:
        stamp(im, tile, u, v, tuple((rgb*(.74+.21*np.sin(3*t+phase))).astype(int)))
    x, y, depth = project(r, angle, z, t)
    intensity = light*(1 + depth/2100 + .12*np.cos(3*t)*np.exp(-r/70))
    ink = np.clip(color*intensity[:, None], 0, 255).astype(int).tolist()
    for i in depth.argsort():
        stamp(im, tiles[i], x[i], y[i], tuple(ink[i]))
    # Local bloom follows the central glyphs.
    box = (WIDTH//2-125, HEIGHT//2-80, WIDTH//2+125, HEIGHT//2+80)
    core = im.crop(box)
    blur = core.filter(ImageFilter.GaussianBlur(7))
    yy, xx = np.ogrid[-80:80, -125:125]
    strength = np.exp(-(xx/78)**2 - (yy/44)**2)
    lit = np.asarray(core) + (np.asarray(blur)-DARK)*strength[..., None]*.84
    im.paste(Image.fromarray(lit.clip(0, 255).astype("uint8")), box)
    labels(im, t)
    return im


def main():
    scene = particles()
    n = round(FPS*SECONDS)
    # Reuse one palette to avoid frame-to-frame color fluctuations.
    palette = render(scene, 0).quantize(34)
    palette.putpalette(palette.getpalette()[:34*3] + list(DARK) + list(ImageColor.getrgb(GOLD)))
    frames = [render(scene, TAU*i/n).quantize(palette=palette, dither=0) for i in range(n)]
    ticks = np.rint(np.linspace(0, SECONDS*100, n+1)).astype(int)
    OUTPUT.parent.mkdir(exist_ok=True)
    frames[0].save(OUTPUT, save_all=True, append_images=frames[1:], loop=0,
                   duration=(10*np.diff(ticks)).tolist(), optimize=False)
    print(OUTPUT, OUTPUT.stat().st_size)


if __name__ == "__main__":
    main()
