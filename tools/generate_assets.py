#!/usr/bin/env python3
"""Install every CouchNight platform asset from the owner's Figma slot exports.

The owner designs each asset in Figma at its exact slot size (section "CouchNight Brand Set",
frames named "Export / ..."). Those exports live in art/figma/slots/ and are the only image
inputs. This script never rebuilds the artwork. Each output is one slot file, either
  - copied byte for byte,
  - uniformly downscaled as a whole to a smaller platform size,
  - or converted without a visual change: RGBA with no transparency -> RGB (stores that reject
    alpha), PNGs -> ICO.
No compositing, cropping, padding, re-positioning, recolouring, feathering, tracing or redrawing.
A platform slot that no export fills under those rules is left out (see README.md).

Inputs:  art/figma/slots/*, colours from tokens/tokens.json (theme.json and colours.xml only)
Output:  dist/assets/{common,android,apple,web}/
Re-run whenever a slot export changes:  make assets
"""
import json, os, shutil
from PIL import Image

BRAND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLOTS = os.path.join(BRAND, "art", "figma", "slots")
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


# ---------------------------------------------------------------- slots
# name -> (expected size, has transparency). Every slot is checked on load so a re-export at the
# wrong size or without its alpha fails the build instead of shipping.
SLOT_SPECS = {
    "app-icon-1024.png": ((1024, 1024), False),                    # Figma 35:7
    "flat-mark-1024.png": ((1024, 1024), True),                    # 35:9, cream line art
    "android-adaptive-foreground-432.png": ((432, 432), True),     # 35:11
    "android-adaptive-background-432.png": ((432, 432), False),    # 35:13
    "tvos-icon-appstore-back-1280x768.png": ((1280, 768), False),  # 35:15
    "tvos-icon-appstore-front-1280x768.png": ((1280, 768), True),  # 35:17
    "web-sidebar-logo-532x144.png": ((532, 144), True),            # 35:19
    "phone-app-logo-764x400.png": ((764, 400), True),              # 35:21
    "tvos-icon-back-400x240@1x.png": ((400, 240), False),          # 35:23 @1x
    "tvos-icon-back-400x240@2x.png": ((800, 480), False),          # 35:23 @2x
    "tvos-icon-front-400x240@1x.png": ((400, 240), True),          # 35:25 @1x
    "android-tv-firetv-banner-320x180.png": ((320, 180), False),   # 43:10, logo inside centre 180
    "android-themed-icon-432.png": ((432, 432), True),             # 43:3, white line art
    "notification-icon-96.png": ((96, 96), True),                  # 43:7, white line art
    "small-icon-48.png": ((48, 48), True),                         # 35:29
    "small-icon-32.png": ((32, 32), True),                         # 35:31
    "tvos-topshelf-1920x720@1x.png": ((1920, 720), False),         # 35:3 @1x
    "tvos-topshelf-1920x720@2x.png": ((3840, 1440), False),        # 35:3 @2x
    "tvos-topshelf-wide-2320x720@1x.png": ((2320, 720), False),    # 35:5 @1x
    "tvos-topshelf-wide-2320x720@2x.png": ((4640, 1440), False),   # 35:5 @2x
}
SLOT = {}
for name, (size, transparent) in SLOT_SPECS.items():
    im = Image.open(os.path.join(SLOTS, name))
    im.load()
    assert im.size == size, f"{name}: {im.size}, expected {size}"
    lo, _ = im.convert("RGBA").getchannel("A").getextrema()
    assert (lo == 0) == transparent, f"{name}: transparency {'missing' if transparent else 'unexpected'}"
    SLOT[name] = im


def copy(slot, *parts):
    """The slot file, byte for byte."""
    shutil.copyfile(os.path.join(SLOTS, slot), out(*parts))


def opaque(slot):
    """An opaque slot as RGB: drops an alpha channel that is 255 everywhere (no visual change)."""
    im = SLOT[slot].convert("RGBA")
    assert im.getchannel("A").getextrema() == (255, 255), slot
    return im.convert("RGB")


def scaled(slot, size, rgb_only=False):
    """The whole slot, uniformly downscaled. Never upscales, never changes the aspect ratio."""
    im = opaque(slot) if rgb_only else SLOT[slot].convert("RGBA")
    w, h = size
    assert w <= im.width and h <= im.height, f"{slot}: {size} would upscale {im.size}"
    assert w * im.height == h * im.width, f"{slot}: {size} changes the aspect ratio of {im.size}"
    return im if im.size == size else im.resize(size, Image.LANCZOS)


def save(img, *parts, **kw):
    img.save(out(*parts), **kw)


# ---------------------------------------------------------------- common
save(opaque("app-icon-1024.png"), "common", "icon-master-1024.png")
copy("flat-mark-1024.png", "common", "mark-flat-1024.png")
copy("flat-mark.svg", "common", "mark-flat.svg")
copy("web-sidebar-logo-532x144.png", "common", "lockup-horizontal-532x144.png")
copy("web-sidebar-logo-532x144.svg", "common", "lockup-horizontal-532x144.svg")
copy("phone-app-logo-764x400.png", "common", "lockup-stacked-764x400.png")
copy("phone-app-logo-764x400.svg", "common", "lockup-stacked-764x400.svg")

# ---------------------------------------------------------------- Android
DPI = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
for q, s in DPI.items():
    n, a, st = round(48 * s), round(108 * s), round(24 * s)
    save(scaled("app-icon-1024.png", (n, n), rgb_only=True), "android", f"mipmap-{q}", "ic_launcher.png")
    save(scaled("android-adaptive-foreground-432.png", (a, a)), "android", f"mipmap-{q}", "ic_launcher_foreground.png")
    save(scaled("android-adaptive-background-432.png", (a, a), rgb_only=True), "android", f"mipmap-{q}", "ic_launcher_background.png")
    # Themed icon and notification icon: the owner's white line-art exports (alpha is what the
    # platform reads). The largest density is the export byte for byte.
    if a == 432:
        copy("android-themed-icon-432.png", "android", f"mipmap-{q}", "ic_launcher_monochrome.png")
    else:
        save(scaled("android-themed-icon-432.png", (a, a)), "android", f"mipmap-{q}", "ic_launcher_monochrome.png")
    if st == 96:
        copy("notification-icon-96.png", "android", f"drawable-{q}", "ic_stat_couchnight.png")
    else:
        save(scaled("notification-icon-96.png", (st, st)), "android", f"drawable-{q}", "ic_stat_couchnight.png")
for q, s in (("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)):
    n = round(80 * s)  # Android TV legacy launcher sizes
    save(scaled("app-icon-1024.png", (n, n), rgb_only=True), "android", "tv", f"mipmap-{q}", "ic_launcher.png")
save(opaque("android-tv-firetv-banner-320x180.png"), "android", "drawable-xhdpi", "tv_banner.png")
save(scaled("app-icon-1024.png", (512, 512), rgb_only=True), "android", "play-store", "icon-512.png")
_w(out("android", "values", "ic_launcher_colors.xml"),
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    f'    <color name="couchnight_indigo">{hexc(INDIGO)}</color>\n'
    f'    <color name="couchnight_cream">{hexc(CREAM)}</color>\n'
    f'    <color name="couchnight_amber">{hexc(AMBER)}</color>\n</resources>\n')
_w(out("android", "mipmap-anydpi-v26", "ic_launcher.xml"),
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
    '    <background android:drawable="@mipmap/ic_launcher_background"/>\n'
    '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
    '    <monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>\n'
    '</adaptive-icon>\n')

# ---------------------------------------------------------------- Apple
save(opaque("app-icon-1024.png"), "apple", "AppIcon-1024.png")  # iOS/iPadOS/macOS: square, no alpha
for n in (16, 32, 64, 128, 256, 512):
    save(scaled("app-icon-1024.png", (n, n), rgb_only=True), "apple", "macOS-AppIcon", f"icon-{n}.png")
save(opaque("tvos-icon-back-400x240@1x.png"), "apple", "tvOS-AppIcon", "back-@1x.png")
save(opaque("tvos-icon-back-400x240@2x.png"), "apple", "tvOS-AppIcon", "back-@2x.png")
save(opaque("tvos-icon-appstore-back-1280x768.png"), "apple", "tvOS-AppIcon", "back-AppStore.png")
copy("tvos-icon-front-400x240@1x.png", "apple", "tvOS-AppIcon", "front-@1x.png")
# The 400x240 front frame has no @2x export that keeps its transparency, so @2x is the App Store
# front (1280x768, the same layout at 3.2x) uniformly downscaled to 800x480.
save(scaled("tvos-icon-appstore-front-1280x768.png", (800, 480)), "apple", "tvOS-AppIcon", "front-@2x.png")
copy("tvos-icon-appstore-front-1280x768.png", "apple", "tvOS-AppIcon", "front-AppStore.png")
for slot, name in (("tvos-topshelf-1920x720@1x.png", "TopShelf.png"),
                   ("tvos-topshelf-1920x720@2x.png", "TopShelf@2x.png"),
                   ("tvos-topshelf-wide-2320x720@1x.png", "TopShelfWide.png"),
                   ("tvos-topshelf-wide-2320x720@2x.png", "TopShelfWide@2x.png")):
    save(opaque(slot), "apple", "tvOS-TopShelf", name)

# ---------------------------------------------------------------- Web
copy("small-icon-48.png", "web", "favicon-48.png")
copy("small-icon-32.png", "web", "favicon-32.png")
fav16 = scaled("small-icon-32.png", (16, 16))
save(fav16, "web", "favicon-16.png")
SLOT["small-icon-48.png"].convert("RGBA").save(
    out("web", "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)],
    append_images=[fav16, SLOT["small-icon-32.png"].convert("RGBA")])
save(scaled("app-icon-1024.png", (180, 180), rgb_only=True), "web", "apple-touch-icon.png")
for n in (192, 512):
    save(scaled("app-icon-1024.png", (n, n), rgb_only=True), "web", f"icon-{n}.png")
save(scaled("app-icon-1024.png", (512, 512), rgb_only=True), "web", "icon-maskable-512.png")
copy("notification-icon-96.png", "web", "notification-badge-96.png")
copy("web-sidebar-logo-532x144.png", "web", "sidebar-logo-532x144.png")
copy("web-sidebar-logo-532x144.svg", "web", "sidebar-logo-532x144.svg")
_w(out("web", "theme.json"),
    '{\n  "theme_color": "%s",\n  "background_color": "%s",\n  "colors": {"indigo": "%s", "cream": "%s", "amber": "%s",'
    ' "velvetOrange": "%s", "rust": "%s"},\n  "fonts": {"heading": "Nunito ExtraBold", "body": "Nunito Regular"}\n}\n'
    % (hexc(INDIGO), hexc(INDIGO), hexc(INDIGO), hexc(CREAM), hexc(AMBER), hexc(VELVET), hexc(RUST)))

shutil.copyfile(os.path.join(BRAND, "art", "COPYRIGHT"), os.path.join(OUT, "COPYRIGHT"))
n = sum(len(f) for _, _, f in os.walk(OUT))
print(f"assets: {n} files in dist/assets from {len(SLOT_SPECS)} slot exports")
