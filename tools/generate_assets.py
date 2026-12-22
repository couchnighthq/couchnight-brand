#!/usr/bin/env python3
"""Generate every CouchNight platform asset (icons, wordmarks, banners) from the brand art.

Inputs:  art/source/mark-projectionist-head-original.jpg (1024 render on indigo, with glow),
         art/source/mark-projectionist-head-cutout.png (same render, camera body only, transparent),
         art/figma/lockup-horizontal.png, art/figma/lockup-stacked.png,
         fonts/Nunito-Variable.ttf, colours from tokens/tokens.json
Output:  dist/assets/{common,android,apple,web}/
Re-run whenever the art or brand colours change:  make assets
Output is deterministic for a given Pillow/fontTools version (see requirements.txt).
"""
import json, os, shutil, statistics
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

BRAND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BRAND, "art")
OUT = os.path.join(BRAND, "dist", "assets")
hexc = lambda c: "#%02X%02X%02X" % c[:3]
with open(os.path.join(BRAND, "tokens", "tokens.json"), encoding="utf-8") as _f:
    _brand = json.load(_f)["color"]["brand"]
rgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
INDIGO, CREAM, AMBER = (rgb(_brand[k]["$value"]) for k in ("indigo", "cream", "amber"))
VELVET, RUST = (rgb(_brand[k]["$value"]) for k in ("velvetOrange", "rust"))
# Start clean so assets dropped from this script do not linger in dist/.
if os.path.isdir(OUT):
    shutil.rmtree(OUT)


def _w(path, text):
    with open(path, "w", newline="\n") as f:
        f.write(text)


def out(*parts):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def save(img, *parts, **kw):
    img.save(out(*parts), **kw)


# ---------------------------------------------------------------- sources
# The "Projectionist head" mark comes from Figma as two pixel-aligned 1024px images of the same
# render: the full-bleed original on indigo (with its warm glow) and a transparent cut-out of
# the camera body alone (the image fill Figma uses in the lockups).
render = Image.open(os.path.join(ART, "source", "mark-projectionist-head-original.jpg")).convert("RGB")
cutout = Image.open(os.path.join(ART, "source", "mark-projectionist-head-cutout.png")).convert("RGBA")
W = render.width
assert render.size == cutout.size == (W, W), "render and cut-out must be the same square size"
corners = [render.getpixel(p) for p in [(2, 2), (W - 3, 2), (2, W - 3), (W - 3, W - 3)]]
RENDER_BG = tuple(int(statistics.median(c[i] for c in corners)) for i in range(3))

alpha = cutout.getchannel("A")
sil_box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()  # camera body + ears; sizes/centres the render

# Lens ring, measured on the 1024 render: centre (512, 511), amber ring outer radius ~214, inner ~186.
LENS_C, LENS_R_IN, LENS_GLASS_R = (512 / 1024, 511 / 1024), 186 / 1024, 118 / 1024


def mark_shape(size=1024):
    """Single-colour icon shape: the camera body's outline with the lens cut out as a ring, so the
    mark still reads as a lens at notification/monochrome sizes."""
    S = size * 4
    m = alpha.resize((S, S), Image.LANCZOS).point(lambda v: 255 if v > 128 else 0)
    d = ImageDraw.Draw(m)
    cx, cy = LENS_C[0] * S, LENS_C[1] * S
    for r, fill in ((LENS_R_IN * S, 0), (LENS_GLASS_R * S, 255)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    m = m.resize((size, size), Image.LANCZOS)
    return m.crop(m.getbbox())


SHAPE = mark_shape()


def silhouette(colour=(255, 255, 255)):
    s = Image.new("RGBA", SHAPE.size, colour + (0,))
    s.putalpha(SHAPE)
    return s


def fit_on(canvas_size, art, fraction, bg=None, centre_y=0.5):
    """Place `art` (RGBA) so its larger side is `fraction` of the canvas, centred."""
    cw, ch = canvas_size
    scale = fraction * min(cw / art.width, ch / art.height)
    a = art.resize((max(1, round(art.width * scale)), max(1, round(art.height * scale))), Image.LANCZOS)
    c = Image.new("RGBA", canvas_size, (bg + (255,)) if bg else (0, 0, 0, 0))
    c.alpha_composite(a, ((cw - a.width) // 2, round(ch * centre_y - a.height / 2)))
    return c


def square_render(size, mark_fraction):
    """Full-bleed square: the render scaled so the camera body spans `mark_fraction`, padded with
    render bg. The render's edges are feathered so a padded edge never shows a seam."""
    box = sil_box
    mark_w = box[2] - box[0]
    scale = (mark_fraction * size) / mark_w
    r = render.resize((round(W * scale),) * 2, Image.LANCZOS)
    c = Image.new("RGB", (size, size), RENDER_BG)
    cx = (box[0] + box[2]) / 2 * scale
    cy = (box[1] + box[3]) / 2 * scale
    feather = Image.new("L", r.size, 0)
    e = max(1, round(r.width * 0.04))
    ImageDraw.Draw(feather).rectangle((e, e, r.width - 1 - e, r.height - 1 - e), fill=255)
    c.paste(r, (round(size / 2 - cx), round(size / 2 - cy)), feather.filter(ImageFilter.GaussianBlur(e / 2)))
    return c


def rounded_mask(size, radius_frac):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), round(size * radius_frac), fill=255)
    return m


lockup_h = Image.open(os.path.join(ART, "figma", "lockup-horizontal.png")).convert("RGBA")
lockup_s = Image.open(os.path.join(ART, "figma", "lockup-stacked.png")).convert("RGBA")


def lockup_canvas(size, fraction=0.86, stacked=False):
    art = lockup_s if stacked else lockup_h
    bg = art.getpixel((2, 2))[:3]
    return fit_on(size, art, fraction, bg=bg).convert("RGB")


# ---------------------------------------------------------------- wordmark (vector + raster)
FONT = os.path.join(BRAND, "fonts", "Nunito-Variable.ttf")
xb = instancer.instantiateVariableFont(TTFont(FONT), {"wght": 800})
cmap, gs, hmtx = xb.getBestCmap(), xb.getGlyphSet(), xb["hmtx"]
UPM, ASC, DESC = xb["head"].unitsPerEm, xb["hhea"].ascent, xb["hhea"].descent


def wordmark_svg(fill_couch, fill_night, path):
    x, parts = 0, []
    for word, fill in (("Couch", fill_couch), ("Night", fill_night)):
        d = []
        for ch in word:
            g = cmap[ord(ch)]
            pen = SVGPathPen(gs)
            gs[g].draw(TransformPen(pen, (1, 0, 0, -1, x, ASC)))
            d.append(pen.getCommands())
            x += hmtx[g][0]
        parts.append(f'<path fill="{fill}" d="{" ".join(d)}"/>')
    h = ASC - DESC
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x} {h}" '
           f'role="img" aria-label="CouchNight">{"".join(parts)}</svg>\n')
    with open(path, "w", newline="\n") as f:
        f.write(svg)


# The wordmark is one colour (cream on indigo, indigo on cream). wordmark.svg / wordmark-on-light.svg
# keep their names for existing consumers.
wordmark_svg(hexc(CREAM), hexc(CREAM), out("common", "wordmark.svg"))
wordmark_svg(hexc(CREAM), hexc(CREAM), out("common", "wordmark-cream.svg"))
wordmark_svg(hexc(INDIGO), hexc(INDIGO), out("common", "wordmark-indigo.svg"))
wordmark_svg(hexc(INDIGO), hexc(INDIGO), out("common", "wordmark-on-light.svg"))  # for light backgrounds


def wordmark_png(width, colours=(CREAM, CREAM)):
    f = ImageFont.truetype(FONT, 400)
    f.set_variation_by_name("ExtraBold")
    w1 = f.getlength("Couch")
    total = f.getlength("CouchNight")
    asc, desc = f.getmetrics()
    img = Image.new("RGBA", (int(total) + 20, asc + desc + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((10, 10), "Couch", font=f, fill=colours[0])
    d.text((10 + w1, 10), "Night", font=f, fill=colours[1])
    img = img.crop(img.getbbox())
    return img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)


save(wordmark_png(2000), "common", "wordmark-2000.png")
save(wordmark_png(2000, (CREAM, CREAM)), "common", "wordmark-cream-2000.png")
save(wordmark_png(2000, (INDIGO, INDIGO)), "common", "wordmark-indigo-2000.png")

# ---------------------------------------------------------------- common masters
# Camera body width as a fraction of a square icon (matches the Figma app icon, node 5:3).
ICON = 0.68
MASTER = square_render(1024, ICON)
save(MASTER, "common", "icon-master-1024.png")                 # full bleed, no alpha
save(cutout.crop(cutout.getbbox()), "common", "mark-cutout.png")  # transparent, no glow
save(silhouette(), "common", "mark-silhouette-white.png")
save(silhouette(INDIGO), "common", "mark-silhouette-indigo.png")

# ---------------------------------------------------------------- Android
DPI = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
for q, s in DPI.items():
    n = round(48 * s)
    sq = square_render(n * 4, ICON).resize((n, n), Image.LANCZOS)
    legacy = sq.convert("RGBA"); legacy.putalpha(rounded_mask(n, 0.18))
    save(legacy, "android", f"mipmap-{q}", "ic_launcher.png")
    rnd = sq.convert("RGBA"); m = Image.new("L", (n, n), 0); ImageDraw.Draw(m).ellipse((0, 0, n - 1, n - 1), fill=255)
    rnd.putalpha(m)
    save(rnd, "android", f"mipmap-{q}", "ic_launcher_round.png")
    a = round(108 * s)
    # adaptive foreground: body ~56dp of the 108dp canvas; its farthest pixel (the ears, ~0.5 x width
    # from centre) sits ~28dp out, inside the 33dp-radius safe zone
    fg = square_render(a * 4, 56 / 108).resize((a, a), Image.LANCZOS)
    save(fg, "android", f"mipmap-{q}", "ic_launcher_foreground.png")
    mono = fit_on((a, a), silhouette(), 50 / 108)
    save(mono, "android", f"mipmap-{q}", "ic_launcher_monochrome.png")
    st = round(24 * s)
    save(fit_on((st, st), silhouette(), 20 / 24), "android", f"drawable-{q}", "ic_stat_couchnight.png")
_w(out("android", "values", "ic_launcher_background.xml"),
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    f'    <color name="ic_launcher_background">{hexc(RENDER_BG)}</color>\n'
    f'    <color name="couchnight_indigo">{hexc(INDIGO)}</color>\n'
    f'    <color name="couchnight_cream">{hexc(CREAM)}</color>\n'
    f'    <color name="couchnight_amber">{hexc(AMBER)}</color>\n</resources>\n')
_w(out("android", "mipmap-anydpi-v26", "ic_launcher.xml"),
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
    '    <background android:drawable="@color/ic_launcher_background"/>\n'
    '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
    '    <monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>\n'
    '</adaptive-icon>\n')
for q, s in (("xhdpi", 1), ("xxhdpi", 1.5), ("xxxhdpi", 2)):
    save(lockup_canvas((round(320 * s), round(180 * s)), 0.9), "android", f"drawable-{q}", "tv_banner.png")
save(square_render(512, ICON), "android", "play-store", "icon-512.png")
save(lockup_canvas((1024, 500), 0.8), "android", "play-store", "feature-graphic-1024x500.png")
save(lockup_canvas((1280, 720), 0.7), "android", "play-store", "tv-banner-1280x720.png")

# ---------------------------------------------------------------- Apple
save(MASTER, "apple", "AppIcon-1024.png")                            # iOS/iPadOS: no alpha, square
# macOS: rounded rect with shadow inside a transparent 1024 canvas (Big Sur grid: 824 body)
body = square_render(824 * 2, ICON).resize((824, 824), Image.LANCZOS).convert("RGBA")
body.putalpha(rounded_mask(824, 0.225))
mac = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
shadow = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
sh = Image.new("L", (824, 824), 0); sh.paste(rounded_mask(824, 0.225))
shadow.paste((0, 0, 0, 110), (100, 112), sh)
mac.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
mac.alpha_composite(body, (100, 100))
save(mac, "apple", "macOS-AppIcon-1024.png")
for w, h, tag in ((400, 240, "@1x"), (800, 480, "@2x"), (1280, 768, "AppStore")):
    back = Image.new("RGB", (w, h), RENDER_BG)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((w * 0.25, h * 0.55, w * 0.75, h * 0.95), fill=VELVET + (90,))
    back = Image.alpha_composite(back.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(w / 18))).convert("RGB")
    save(back, "apple", "tvOS-AppIcon", f"back-{tag}.png")
    save(fit_on((w, h), cutout.crop(cutout.getbbox()), 0.78), "apple", "tvOS-AppIcon", f"front-{tag}.png")
for w, h, name in ((1920, 720, "TopShelf"), (3840, 1440, "TopShelf@2x"),
                   (2320, 720, "TopShelfWide"), (4640, 1440, "TopShelfWide@2x")):
    save(lockup_canvas((w, h), 0.55), "apple", "tvOS-TopShelf", f"{name}.png")
save(lockup_canvas((1170, 2532), 0.6, stacked=True), "apple", "LaunchScreen-1170x2532.png")

# ---------------------------------------------------------------- Web
for n in (16, 32, 48):
    save(square_render(n * 8, 0.86).resize((n, n), Image.LANCZOS), "web", f"favicon-{n}.png")
ico = square_render(256, 0.86)
ico.save(out("web", "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
save(square_render(180, ICON), "web", "apple-touch-icon.png")
for n in (192, 512):
    i = square_render(n, ICON).convert("RGBA"); i.putalpha(rounded_mask(n, 0.18))
    save(i, "web", f"icon-{n}.png")
save(square_render(512, 0.6), "web", "icon-maskable-512.png")       # ears reach ~30% from centre: inside the 40% safe radius
save(lockup_canvas((1200, 630), 0.75), "web", "og-image-1200x630.png")
_w(out("web", "theme.json"),
    '{\n  "theme_color": "%s",\n  "background_color": "%s",\n  "colors": {"indigo": "%s", "cream": "%s", "amber": "%s",'
    ' "velvetOrange": "%s", "rust": "%s"},\n  "fonts": {"heading": "Nunito ExtraBold", "body": "Nunito Regular"}\n}\n'
    % (hexc(INDIGO), hexc(INDIGO), hexc(INDIGO), hexc(CREAM), hexc(AMBER), hexc(VELVET), hexc(RUST)))


# ---------------------------------------------------------------- nav lockup (mark + wordmark, transparent)
def nav_lockup(height):
    mark = cutout.crop(sil_box)
    mh = height
    mark = mark.resize((round(mark.width * mh / mark.height), mh), Image.LANCZOS)
    wm = wordmark_png(2000)
    wh = round(height * 0.42)
    wm = wm.resize((round(wm.width * wh / wm.height), wh), Image.LANCZOS)
    gap = round(height * 0.10)
    c = Image.new("RGBA", (mark.width + gap + wm.width, height), (0, 0, 0, 0))
    c.alpha_composite(mark, (0, 0))
    c.alpha_composite(wm, (mark.width + gap, round((height - wh) / 2)))
    return c

save(nav_lockup(400), "web", "nav-lockup-400h.png")
save(nav_lockup(400), "common", "lockup-horizontal-transparent.png")

shutil.copyfile(os.path.join(ART, "COPYRIGHT"), os.path.join(OUT, "COPYRIGHT"))
n = sum(len(f) for _, _, f in os.walk(OUT))
print(f"assets: {n} files in dist/assets (render background {hexc(RENDER_BG)}, mark box {sil_box})")
