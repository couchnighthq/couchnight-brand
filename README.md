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
| `art/figma/` | Exports from Figma: app icon, horizontal and stacked lockups, wordmarks (cream, indigo), TV wallpaper, palette and type sheet |
| `art/source/` | `mark-3d-plush-play-original.png`, the 1024px render of the plush play-button mark; master for every icon |
| `fonts/` | `Nunito-Variable.ttf` and its `OFL.txt` |
| `tokens/tokens.json` | **Single source of truth** (W3C design-tokens format): brand colours, semantic dark theme, typography, radii, spacing, focus |
| `tools/build_tokens.py` | tokens -> `dist/{web,android,apple,json,fonts}` and `docs/tokens.md` (fails if a text pair misses WCAG AA) |
| `tools/generate_assets.py` | art -> `dist/assets/{common,android,apple,web}` (icons, adaptive icons, favicons, TV banners, Top Shelf, wordmark SVGs) |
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

Changing artwork: replace files in `art/` (keep the names), `make all`, then the same steps 3-5.

## Figma source

Figma file **"CouchNight-Logo"**, section **"CouchNight Brand Set"** (node `5:2`). Exported
2026-11-27. The 1920x540 banner (node `5:20`) has not been exported yet. Figma is the design
source for the artwork; `tokens/tokens.json` is the source for colour and type values in code. If
a colour changes in Figma, update the token to match (the velvet orange and rust values are
approximate, matched by eye to the render).

## Licences

- **Artwork** (`art/`, `dist/assets/`): Copyright (c) 2026 CouchNight. **All rights reserved.** See
  [art/COPYRIGHT](art/COPYRIGHT). The repository is public so the apps can fetch it; that does
  not license the logo, mark or wordmark for any other use.
- **Nunito** (`fonts/`, and copies in `dist/`): SIL Open Font License 1.1, Copyright 2014 The
  Nunito Project Authors. See [fonts/OFL.txt](fonts/OFL.txt).
- **Tooling code** (`tools/`, `Makefile`) and the generated theme source files (CSS, TS, Kotlin,
  Swift, XML, JSON in `dist/`): [MIT](LICENSE). MIT was chosen as a permissive licence for the code
  only; it does not cover the artwork or fonts.
