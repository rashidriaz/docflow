# Design

<!-- impeccable:design-schema 1 -->

## World

macOS/Cupertino system-pane language, user-pinned (not rolled): a near-black
(dark) or soft-gray (light) ground, layered translucent glass cards
(`backdrop-filter: blur() saturate()`), one blue-violet accent carrying
primary actions and progress, an opacity-based label hierarchy
(primary/secondary/tertiary/quaternary, matching macOS's own label-color
system), continuous 14-18px corners on panels and 10px on controls, and a
system font stack (`-apple-system, "SF Pro Text", "Segoe UI", Inter, ...`).

Standing choice, not open per-screen: every new screen in this app inherits
this world rather than re-deriving a visual identity.

## Tokens

All spacing, radius, color, and motion values live in
`docflow/ui/src/tokens.css` as CSS custom properties. No component may
introduce a raw pixel/rgba value outside that scale.

- Spacing: `--space-1` (4px) through `--space-8` (40px), doubling-ish scale.
- Radius: `--radius-control` (10px), `--radius-card` (14px), `--radius-panel`
  (18px), `--radius-pill` (999px).
- Color: dark and light variants of `--bg-base-*`, `--glass-fill*`,
  `--label-*`, `--accent*`, `--success`, `--danger`, `--warning`.
- Motion: `--ease-spring` / `--ease-out`, `--dur-fast/med/slow`
  (140/240/420ms).

## Composition

Ordered top-to-bottom by usage frequency, one responsibility per section
(the explicit brief): header (identity + least-frequent actions: theme,
settings) → compact destination strip (set once, rarely revisited) →
dominant file-intake card (dropzone collapsing to a file list once files
exist -- the section used constantly) → sticky action bar (progress + the
primary Convert action, always visible). Log is diagnostic and secondary, so
it lives behind a floating toggle rather than competing for primary space.
Settings and first-run are sheets/overlays, not inline UI, since they're
infrequent.

## Components

- `.glass` / `.glass-raised`: the two translucency depths every panel uses.
- `.btn` / `.btn-accent` / `.btn-danger` / `.btn-icon`: one button language.
- `.pill-*`: status pills (ready/converting/done/error), same anatomy, color
  swapped by state.
- Settings sheet uses macOS System Settings' grouped-inset-list pattern:
  each section has an uppercase micro-label above a glass card of rows.
- Toggle switches, checkboxes, and the progress bar are hand-built (no UI
  kit dependency) to match the token system exactly rather than overriding
  a library's defaults.

## Motion

Every panel mounts with a shared `rise` lift+fade (`.enter`), not scattered
one-off animations. The converting-file's extension chip pulses quietly
(a heartbeat, not a spinner) to signal real ongoing work without implying
false smoothness over what is a genuinely multi-minute operation on large
scans. Settings sheet and welcome overlay use a spring-eased scale+lift.
`prefers-reduced-motion` disables all of it.

## Honesty constraint carried from PRODUCT.md

The action bar's progress text always prefers the backend's real
page-batch/worker status line (e.g. "file.pdf: pages 21-40 of 64 (2/3
batches, 2 parallel workers)") over a generic "Converting..." -- this is a
product principle (visibility over speed theater), not just a UI nicety:
conversion of a large scanned file is genuinely slow, and the UI must never
imply otherwise.

## Platform integration

The app is React (Vite build, output in `docflow/ui/dist/`) hosted inside
the existing PyQt6 shell via `QWebEngineView` (`web_main_window.py`), not a
separate Electron/Tauri runtime -- this kept the native file dialogs,
PyInstaller packaging, and hexagonal backend untouched. `web_bridge.py`
exposes one `Bridge` QObject over `QWebChannel`: a handful of action slots
(`pick_folder`, `start_conversion`, ...) and a single `stateChanged(str)`
signal carrying the entire app state as one JSON blob per change, so the
React side has one source of truth with no granular event bookkeeping.
`src/demoBridge.ts` implements the identical interface for browser-only
preview (`npm run dev`) without the desktop shell.

## Known follow-ups (not yet done)

- PyInstaller bundling of `docflow/ui/dist/` and `PyQt6-WebEngine` has not
  been verified for the packaged build (same open item the docling models
  already had before this UI work).
- The old widget-based UI (`main_window.py`, `theme.py`, `dialogs/`,
  `widgets/`) is now dead code (nothing imports it) but was not deleted --
  flagged for manual removal.
