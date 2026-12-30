# Using couchnight-brand in an app

Apps never run the generators. They vendor one script, pin a version, and copy the committed
`dist/` output in, the same way they consume couchnight-translations.

## One-time setup in an app repo

```sh
mkdir -p scripts
curl -fsSL -o scripts/sync-brand \
  https://raw.githubusercontent.com/couchnighthq/couchnight-brand/v0.1.0/tools/sync-brand
chmod +x scripts/sync-brand
scripts/sync-brand --preset web --version v0.1.0      # or android / apple
git add scripts/sync-brand .couchnight-brand .couchnight-brand-files <copied files>
```

That writes `.couchnight-brand` at the repo root:

```
version=v0.1.0
sha256=<checksum of couchnight-brand-dist-v0.1.0.tar.gz>
copy=web/couchnight-theme.css src/brand/
copy=assets/web public/brand
```

Each `copy=<path under dist/> <destination>` line is one mapping, and the app may edit, add or
remove lines freely; the preset only writes the first set. A directory source copies its whole
contents; a file source goes to the destination, or into it when the destination ends in `/`.
`.couchnight-brand-files` lists every file the last sync wrote, so files dropped from a later
version (or from your mappings) are deleted on the next sync. Commit both files.

## Everyday commands

| Command | What it does |
|---|---|
| `scripts/sync-brand` | Reinstall exactly the pinned version (checksum verified). |
| `scripts/sync-brand --version v0.2.0` | Move to a new release and pin its checksum. |
| `scripts/sync-brand --local ../couchnight-brand` | Copy from a local checkout's `dist/` (pins `version=local-<commit>`; run `make all` there first). Use it to try a token change before tagging; switch back to `--version` before merging. |

Environment overrides: `COUCHNIGHT_BRAND_ROOT` (app root, default `git rev-parse --show-toplevel`),
`COUCHNIGHT_BRAND_BASE_URL` (default `https://github.com/couchnighthq/couchnight-brand`, for mirrors/tests).

The generated files carry a "Do not edit" header. Change tokens here, never in the app.

## couchnight-web (React, Tailwind v4, CSS variables)

Preset `web`:

| dist | app |
|---|---|
| `web/couchnight-theme.css`, `couchnight-fonts.css`, `couchnight-tailwind.css`, `tokens.ts` | `src/brand/` |
| `web/fonts/` (Nunito Regular/ExtraBold WOFF + OFL) | `src/brand/fonts/` |
| `assets/web/` (favicons, PWA icons, notification badge, sidebar logo, theme.json) | `public/brand/` |

```css
/* src/app.css, after @import "tailwindcss"; */
@import "./brand/couchnight-fonts.css";
@import "./brand/couchnight-theme.css";
@import "./brand/couchnight-tailwind.css";
```

- Variables: brand `--cn-color-indigo|cream|amber|velvet-orange|rust`; semantic `--cn-background`,
  `--cn-surface`, `--cn-surface-raised`, `--cn-surface-overlay`, `--cn-text-primary`, `--cn-accent`,
  `--cn-focus-ring`, ... (full list in `docs/tokens.md`); `--cn-type-<style>-size|line-height|weight|letter-spacing`,
  `--cn-radius-*`, `--cn-space-*`, `--cn-focus-ring-width|ring-offset`.
- The semantic set applies on `:root` and under `[data-theme="couchnight-dark"]`. The web app
  already switches themes with `data-theme`; add `couchnight-dark` to its `dark:` custom variant list
  and map its existing theme-bridge variables onto the `--cn-*` ones.
- Tailwind utilities from the bridge: `bg-cn-surface`, `text-cn-text-primary`, `border-cn-border-strong`,
  `rounded-cn-lg`, `p-cn-lg`, `text-cn-title`, `font-cn`.
- TypeScript: `import { tokens } from "@/brand/tokens"` for canvas/inline styles (`tokens.color.dark.accent`)
  or `tokens.cssVar.dark.accent` for a `var(...)` string.
- Point `index.html` / `site.webmanifest` at `public/brand/favicon.ico`, `apple-touch-icon.png`,
  `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`. The sidebar logo is
  `sidebar-logo-532x144.png` (the owner's 532x144 export, used as-is). There is no OG image: the
  owner has not designed that slot.

## couchnight-android (Kotlin, Compose; phone + Android TV, shared module)

Preset `android`:

| dist | app |
|---|---|
| `android/res/` (`values/couchnight_colors.xml`, `font/nunito_regular.ttf`, `font/nunito_extrabold.ttf`) | `android-shared/src/androidMain/res/` |
| `android/kotlin/` (`net/couchnight/brand/CouchNightColors.kt`, `CouchNightTypography.kt`) | `android-shared/src/androidMain/kotlin/` |
| `android/OFL-Nunito.txt` | `brand/OFL-Nunito.txt` |
| `assets/android/` (launcher mipmaps incl. adaptive background, adaptive icon XML, notification icon, TV launcher (`tv/`), TV banner, Play Store icon) | `brand/assets/` (staging) |

- The colours file is named `couchnight_colors.xml` (not `colors.xml`) so it merges beside the
  module's own `colors.xml` instead of replacing it. Names: `@color/couchnight_indigo`,
  `@color/couchnight_dark_surface`, ...
- Kotlin, package `net.couchnight.brand`, needs only `androidx.compose.ui` (works for the phone
  app's Material 3 and the TV app's `androidx.tv.material3`):

  ```kotlin
  val nunito = FontFamily(
      Font(R.font.nunito_regular, FontWeight.Normal),
      Font(R.font.nunito_extrabold, FontWeight.ExtraBold),
  )
  val type = CouchNightTextStyles(nunito)
  val colors = darkColorScheme(
      background = CouchNightColors.Background, surface = CouchNightColors.Surface,
      primary = CouchNightColors.Accent, onPrimary = CouchNightColors.OnAccent,
      onBackground = CouchNightColors.TextPrimary, onSurface = CouchNightColors.TextPrimary,
      onSurfaceVariant = CouchNightColors.TextSecondary, error = CouchNightColors.Error,
  )
  MaterialTheme(colorScheme = colors, typography = Typography(
      displaySmall = type.display, headlineMedium = type.headline, titleLarge = type.title,
      bodyLarge = type.body, labelLarge = type.label, bodySmall = type.caption))
  ```

  If the Kotlin must live in KMP `commonMain` instead (Compose Multiplatform), change that one
  `copy=` line's destination to `shared/src/commonMain/kotlin`.
- TV: use `CouchNightColors.FocusRing` with `CouchNightFocus.RingWidth` for the focused border and
  `CouchNightFocus.TvScale` for the focused scale. For 10-foot UI, the TV app may scale the type
  scale (e.g. `type.body.copy(fontSize = type.body.fontSize * 1.25f)`); the tokens are phone sizes.
- Launcher icons are staged, not installed, because they replace the app's `mipmap-*` files: copy
  `brand/assets/mipmap-*` into `androidApp/src/main/res/` and `androidTvApp/src/main/res/`, and the
  `drawable-*/tv_banner.png` into the TV module, when the rebrand of icons is done. (Or add
  `copy=assets/android/mipmap-xxxhdpi androidApp/src/main/res/mipmap-xxxhdpi` lines to let the
  sync own them.)

## couchnight-apple (SwiftUI; iOS, tvOS, macOS)

Preset `apple`:

| dist | app |
|---|---|
| `apple/Sources/` (`CouchNightColors.swift`, `CouchNightTheme.swift`) | `iosApp/Brand/Sources/` |
| `apple/CouchNightBrand.xcassets/` (one `.colorset` per colour) | `iosApp/Brand/CouchNightBrand.xcassets/` |
| `apple/Fonts/` (Nunito Regular/ExtraBold TTF + OFL) | `iosApp/Brand/Fonts/` |
| `assets/apple/` (AppIcon 1024, macOS sizes, tvOS layered icon + Top Shelf) | `iosApp/Brand/assets/` (staging) |

- Add `iosApp/Brand` to each target's sources in `project.yml` (XcodeGen) so all three targets
  (iOS, tvOS, macOS) get the Swift files, the colour catalog and the fonts.
- Swift: `Color.CouchNight.background`, `.foregroundStyle(Color.CouchNight.textPrimary)`,
  `CouchNightTheme.Typography.body`, `CouchNightTheme.Spacing.lg`, `CouchNightTheme.Radius.md`.
  The colours are namespaced so they never clash with Xcode's generated asset symbols for the
  catalog (`Color(.couchNightBackground)`, `Color(.couchNightBrandIndigo)`), which suit storyboards,
  launch screens, widgets and Info.plist colour names.
- Fonts: list `Nunito-Regular.ttf` and `Nunito-ExtraBold.ttf` under `UIAppFonts` (iOS/tvOS) and set
  `ATSApplicationFontsPath` (macOS). PostScript names are `Nunito-Regular` / `Nunito-ExtraBold`.
  `Font.custom(..., relativeTo:)` keeps Dynamic Type.
- tvOS: focused cards can use `CouchNightTheme.Focus.ringWidth` and `.tvScale`; tvOS's own
  focus effect can stay on for system controls.
- App icons are staged: copy into `Assets.xcassets/AppIcon.appiconset` and the tvOS brand assets
  stack when the icon rebrand happens.

## Releasing a new version (in this repo)

See the README: edit `tokens/tokens.json` -> `make all` -> commit -> tag `vX.Y.Z` -> release with
`make release-assets TAG=vX.Y.Z` assets -> in each app `scripts/sync-brand --version vX.Y.Z` and commit.
