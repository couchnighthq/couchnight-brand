# couchnight-brand

CouchNight's brand set, design tokens and generated theme for every app: couchnight-web
(React/Tailwind), couchnight-android (phone + Android TV) and couchnight-apple (iOS, tvOS, macOS).
Apps consume it like couchnight-translations: a vendored `scripts/sync-brand` and a version pin
file, `.couchnight-brand`. See [docs/consuming.md](docs/consuming.md).

> Status: the five brand colours are approved. The semantic dark theme, type scale, radii,
> spacing and focus tokens are a **draft for owner review** (marked `draft: owner review` in
> `tokens/tokens.json` and the generated files).

## What's here

| Path | Contents |
|---|---|
| `art/figma/slots/` | **The only image inputs.** The owner's Figma exports, one file per platform slot, each designed at its exact size (see [Figma slot exports](#figma-slot-exports)) |
| `art/figma/*.png`, `art/source/` | Earlier exports and the raw 1024px render. Reference only: nothing is generated from them any more |
| `fonts/` | `Nunito-Variable.ttf` and its `OFL.txt` |
| `tokens/tokens.json` | **Single source of truth** (W3C design-tokens format): brand colours, semantic dark theme, typography, radii, spacing, focus |
| `tools/build_tokens.py` | tokens -> `dist/{web,android,apple,json,fonts}` and `docs/tokens.md` (fails if a text pair misses WCAG AA) |
| `tools/generate_assets.py` | slot exports -> `dist/assets/{common,android,apple,web}`: copies, uniform downscales and lossless format conversions only, never a rebuild |
| `tools/build_all.sh`, `Makefile` | `make all` runs both; `make check` also fails if the committed output is stale |
| `tools/sync-brand` | POSIX sh script apps vendor as `scripts/sync-brand` |
| `tools/release_tarball.sh` | Builds the release asset `couchnight-brand-dist-<tag>.tar.gz` + `SHA256SUMS` |
| `dist/` | Generated output, committed so apps never run the tools |
| `docs/tokens.md` | Generated: every token, its platform names and the WCAG contrast report |
| `docs/consuming.md` | Per-app setup and usage |

### dist/

- `web/`: `couchnight-theme.css` (CSS custom properties), `couchnight-fonts.css` (`@font-face`),
  `couchnight-tailwind.css` (Tailwind v4 `@theme` bridge), `tokens.ts`, `fonts/` (WOFF).
- `android/`: `res/values/couchnight_colors.xml`, `res/font/nunito_*.ttf`,
  `kotlin/net/couchnight/brand/CouchNightColors.kt` and `CouchNightTypography.kt` (Compose
  `Color`s, `TextStyle`s, radius, spacing, focus).
- `apple/`: `Sources/CouchNightColors.swift` (SwiftUI `Color.CouchNight.*`), `Sources/CouchNightTheme.swift`
  (fonts, spacing, radii, focus), `CouchNightBrand.xcassets` (one `.colorset` per colour), `Fonts/`.
- `json/`: `tokens.json` (copy) and `tokens.resolved.json` (flat, aliases resolved).
- `fonts/`: static Nunito Regular and ExtraBold instances, the variable font, OFL.
- `assets/`: platform icons and images (see `tools/generate_assets.py` for the full list).

## Building

Needs Python 3 with Pillow and fontTools (`pip install -r requirements.txt`; the owner's machine
uses `~/couchnight/.venv`, which `make` picks up automatically).

```sh
make all      # rebuild dist/ and docs/tokens.md
make check    # rebuild and fail if anything differs from what is committed
```

Generation is deterministic: re-running on an unchanged tree gives no diff (with the pinned
Pillow/fontTools versions; a different Pillow can change PNG bytes).

## Changing a colour (or any token)

1. Edit `tokens/tokens.json` (brand colours are in `color.brand`; semantic ones in `color.dark`
   may alias them, e.g. `"{color.brand.amber}"`).
2. `make all`. The build fails if a text/background pair drops below WCAG AA; check
   `docs/tokens.md` for the new ratios. Brand colour changes also regenerate the icons.
3. Commit `tokens/`, `dist/` and `docs/` together (`make check` must pass).
4. Tag and release:
   ```sh
   git tag -a v0.2.0 -m "v0.2.0" && git push origin main v0.2.0
   make release-assets TAG=v0.2.0
   gh release create v0.2.0 -R couchnighthq/couchnight-brand --title v0.2.0 --notes "..." \
     out/couchnight-brand-dist-v0.2.0.tar.gz out/SHA256SUMS
   ```
5. In each app: `scripts/sync-brand --version v0.2.0`, review, commit the pin and files.

Changing artwork: re-export the changed frame from Figma into `art/figma/slots/` (same name, same
pixel size; transparent slots keep their alpha), `make all`, then the same steps 3-5. Never edit,
redraw or recomposite artwork here.

## Figma slot exports

Figma file key `foYgrYSD1RUfPAHgZkZyTq`, section **"CouchNight Brand Set"** (node `5:2`). The owner
designs every asset at its exact slot size in a frame named `Export / ...`; each frame is exported
as-is into `art/figma/slots/` and **never rebuilt**. `tools/generate_assets.py` may only:

1. copy a slot file byte for byte,
2. uniformly downscale a whole slot to a smaller platform size (e.g. App icon 1024 -> Android
   mipmaps, macOS sizes, web icons),
3. convert format without a visual change: RGBA with no transparency -> RGB, PNG -> ICO.

It never re-positions, re-scales parts, pads, crops, recolours, feathers, traces, redraws or
composites. It checks every slot's pixel size and transparency on load. A platform slot no
export fills under these rules is not generated (today: Android round launcher icons, TV banner
above xhdpi, Play feature graphic and TV banner 1280x720, iOS launch image, OG image, and the
font-built wordmark SVG/PNGs); ask the owner for a Figma frame instead of making one here.

| Slot file | Figma node | Size | Notes |
|---|---|---|---|
| `app-icon-1024.png` | `35:7` Export / App icon | 1024x1024 | opaque |
| `flat-mark-1024.png`, `flat-mark.svg` | `35:9` Export / Flat mark, one colour | 1024x1024 | cream line art on transparent |
| `android-adaptive-foreground-432.png` | `35:11` | 432x432 | transparent |
| `android-adaptive-background-432.png` | `35:13` | 432x432 | opaque |
| `tvos-icon-appstore-back-1280x768.png` / `-front-` | `35:15` / `35:17` | 1280x768 | front transparent |
| `web-sidebar-logo-532x144.png`, `.svg` | `35:19` | 532x144 | transparent |
| `phone-app-logo-764x400.png`, `.svg` | `35:21` | 764x400 | transparent |
| `tvos-icon-back-400x240@1x.png`, `@2x` | `35:23` | 400x240 @1x, @2x | opaque |
| `tvos-icon-front-400x240@1x.png` | `35:25` | 400x240 | transparent; dist's @2x is the 1280x768 App Store front downscaled (same layout) |
| `android-tv-firetv-banner-320x180.png` | `43:10` Export / Android TV + Fire TV banner | 320x180 | opaque; stacked logo inside the centre 180x180 Fire TV crop (replaces `35:27`) |
| `android-themed-icon-432.png` | `43:3` Export / Android themed icon | 432x432 | transparent, white line art inside the centre 264 (Android monochrome layer) |
| `notification-icon-96.png` | `43:7` Export / Notification icon | 96x96 | transparent, white line art (Android `ic_stat`, web notification badge) |
| `small-icon-48.png` / `small-icon-32.png` | `35:29` / `35:31` | 48x48 / 32x32 | transparent; favicon 16 = the 32 downscaled |
| `tvos-topshelf-1920x720@1x.png`, `@2x` | `35:3` | 1920x720 @1x, @2x | opaque |
| `tvos-topshelf-wide-2320x720@1x.png`, `@2x` | `35:5` | 2320x720 @1x, @2x | opaque |

How they were exported (2026-12-21): opaque frames with the Figma MCP `download_assets` (PNG, scale
given explicitly). That export composites a frame onto its section's background, so the
transparent frames were taken with `get_screenshot` (`contentsOnly`, at the frame's own size),
which keeps the alpha and leaves out the locked "Guide (not exported)" shapes that sit on top of
43:3, 43:7 and 43:10 as siblings; composited back onto the section colour they match the `download_assets`
export to within 3/255. The SVGs are the `download_assets` SVG exports with the three elements
Figma adds for the surrounding section (a grey canvas rect, the section fill and its border)
removed; the frame's own content is unchanged. The logo SVGs embed the mark as a raster image.
The old concept frames and `38:2` "Brand guidelines and applications" are not exported.

## Licences

- **Artwork** (`art/`, `dist/assets/`): Copyright (c) 2026 CouchNight. **All rights reserved.** See
  [art/COPYRIGHT](art/COPYRIGHT). The repository is public so the apps can fetch it; that does
  not license the logo, mark or wordmark for any other use.
- **Nunito** (`fonts/`, and copies in `dist/`): SIL Open Font License 1.1, Copyright 2014 The
  Nunito Project Authors. See [fonts/OFL.txt](fonts/OFL.txt).
- **Tooling code** (`tools/`, `Makefile`) and the generated theme source files (CSS, TS, Kotlin,
  Swift, XML, JSON in `dist/`): [MIT](LICENSE). MIT was chosen as a permissive licence for the code
  only; it does not cover the artwork or fonts.
