# Aelo 0.83 redesign implementation

Source implementation completed 8 November 2026. This extends
[the architecture plan](VIEWER_REDESIGN_ARCHITECTURE_0_83.md).
No viewer executable, installer or DMG was built here. Nothing was deployed or paid.

## Where to find it

| Feature | Entry point | Behavior |
|---|---|---|
| RP HUD | Roleplay > HUD appearance | Organic, glossy and block frames; smooth, segmented and angled fill; four configurable vector badges; saved placement/scale/layout/opacity/compact settings |
| Theme tokens | `app_settings/aurexa_theme_manifests.json` | 25 free/premium manifests; palette-only themes use the shared fallback geometry |
| Sticker studio | Decorate > Profile stickers | Searchable thumbnail grid, category/owned/locked filters, favorites/recents, profile drag preview, group selection, transforms, flips, layers, copy/paste and undo/redo |
| Bulk mesh | Creator Workspace > Bulk mesh | Multi-file/folder drop, bounded background scan, actual model wireframes, native LOD/physics review and quotes, pause/cancel/retry, results and JSON report |
| Voice scaling | Appearance > Overhead settings | Separate 50–300% self/others scaling, local mute marker, live sample; saved per account |
| Login scenes | Appearance > Login appearance | Each premium theme has its own poster, vector choreography and original loop; reduced motion, low-power fallback, focus pause and ambience mute/volume |
| New player setup | First account login; Appearance > Setup and tour | Nonmodal welcome, free theme selection, optional shop/RP setup, progressive feature tour, saved checklist and replay |
| Creator artwork | Website > Creator Studio > Artwork queue | Drop PNG/GIF files; worker-generated posters, progress, account metadata drafts and optional local artwork copies; explicit native fee review per upload |
| Customer receipts | Website > Purchases & receipts | Private verified receipts and pending orders, paginated; downloadable receipt JSON |
| Owner tools | Owner studio > Search / Listing review / Audit log | Scoped staff search, atomic review actions and audit reasons; commission/payout CSV reports describe recorded transfers |

Themes, login, stickers, Creator Workspace and voice controls work independently of
Roleplay Mode. RP simulation/HUD remain opt-in; they do not change normal grid rules.
New onboarding can be disabled with `AurexaOnboardingEnabled`. All steps can be skipped
or resumed. No rewards, purchases, messages or automatic outfit changes are granted.

## Native modules and boundaries

* `llaurexathemepalette`: validated cached palette/login manifests; one worker read,
  no disk access in HUD drawing. `llaurexarphudpolicy/renderer`: independent geometry,
  interpolation, warning effects and layered original artwork. RP saves are coalesced
  on the General queue. Fill tween/flash/pulse/shake/shimmer honor Reduced Motion.
* `llaurexastickergrid/history`: visible-cell rendering, native asynchronous texture
  decoding, bounded undo history and local library preferences. Profile layouts stay
  capped at 12 stickers; server checks ownership and transforms. No in-world placement.
* `llaelobulkmeshqueue/cards`: worker-only file scanning/checksums/reports, bounded
  wireframe cards and explicit stage bars. Native loader handles Collada parsing; the
  standard grid uploader handles fees and receipts. Stage progress is not byte progress.
  Per-file Review retains native LOD, physics, material and upload-setting controls.
  Inline warnings identify density, empty LODs, physics and missing texture files.
  Windows CF_HDROP and macOS file URLs route only to the visible mesh tab.
* `llaurexavoiceindicator`: vector scaling and muted marker without holding avatars
  alive. Existing distance, mouselook and visibility rules remain. Photo captures hide
  these overlays with the other world tags. Others' marker means locally voice-muted;
  it does not claim to know another person's microphone switch state.
* `llaurexaloginanimation/policy`: cached bounded vector geometry, maximum 15 cosmetic
  updates/second, static low-power/reduced-motion fallback and frozen clock when unfocused.
  Wallpaper decode/resize/encode and local ambience installation use workers; GL texture
  creation and audio source changes stay on the main loop. Core preference persistence
  follows the viewer's normal settings lifecycle.
* `llaurexaonboarding/policy`: per-account versioned completed/skipped masks and step,
  startup offer after the login progress screen, normal native tool launchers, no modal
  input grab. Existing detailed avatar Beginner Guide remains available through Help.

## Theme tokens, assets and budgets

The format and schema are in `app_settings/aurexa_theme_manifest.schema.json`.
Palette fields: `surface`, `frame`, `text`, `muted`, `accent`, four stat colors (RGBA
0–1), `gloss` (0–1), `font` (allowlisted native alias). HUD `frame_style` selects
organic/glossy/block; `fill_style` selects smooth/segmented/angled. Missing tokens get
safe defaults. Premium manifests declare poster/logo aliases, animation policy and a
bundled audio path/UUID; arbitrary remote paths are not accepted.

| Asset | Exact specification | Scaling / slices |
|---|---|---|
| HUD badge/icon | Original vector geometry in logical coordinates; nominal badge 48×48, icon within 32×32 | Resolution-independent; no bitmap or 9-slice required |
| HUD framed bar | Separate frame/bed/bevel/fill/gloss/shimmer/decorations; nominal full row 272×72 | Vector corners; scalable center, no baked stat labels |
| Sticker source | PNG/GIF; ≤2 MiB source; ≤4096 px sides; existing server frame/pixel budgets | Profile only; native poster/atlas cache and visible-cell budget |
| Static sticker | RGBA PNG 256×256; optimized output ≤1 MiB | One tile; no 9-slice |
| Animated sticker | Up to 16 retained 256×256 tiles, 4×4 RGBA PNG sheet 1024×1024; 1–12 fps; ≤1 MiB | Full tile UVs and transparent margins; no 9-slice |
| Website queue poster | RGBA PNG 256×256, generated in a dedicated worker | Displayed at 72×72 / 52×52 CSS px; no animation decoding during scrolling |
| Premium login poster | Existing collection-specific `AurexaLogin70_<id>_Backdrop` aliases | Cover/crop, optional 4% parallax overscan; readable native login card remains above it |
| Login animated layers | Original vector triangles/rings, ≤3072 cached vertices; maximum 15 updates/s | Window-relative coordinates; no video or extra blur/render target |
| Login logo | Existing original `AurexaLoginLogo` alias; nominal 96×96 UI px | ≤2% breathing, rect restored after drawing; no 9-slice |
| Login ambience | Eleven distinct original PCM16 mono WAVs, 44100 Hz, exactly 352800 frames (8 s), 705644 bytes each | Seamless periodic synthesis; 7,762,084 bytes total; no third-party samples |
| Mesh card | Actual sampled wireframe, ≤512 edges; 206×140 logical cell | Virtualized visible rows; no texture reads/decodes while drawing |
| Mic / muted slash | Native billboard plus vector slash | Same perspective sizing; separate finite clamped account scales |

Audio reproducibility/provenance: `tools/generate_aelo_login_ambience.py` synthesizes
the loops from original oscillators (CC0), uses no recordings, and writes content-derived
local UUIDs. Existing theme artwork retains its existing licensing/provenance. Custom
wallpapers remain local. Ordinary preferences are persisted by the viewer, not a worker
thread reading mutable global settings.

## Shop deployment and account recovery

The canonical website is `Decoration-Shop/`; `Decoration-Shop/Decoration-Shop/` is
the synchronized deployment checkout. Upload the current complete folder to Railway,
including `shop_workspace.py`, the five new JS/CSS/worker resources, and the existing
server modules. Keep the existing database volume and environment variables. New tables
and indexes are additive; no account, purchase or payout data is cleared by migration.
No live server was contacted for validation.

See `Decoration-Shop/WEBSITE_SMOOTHING_AUDIT_0_83.md` for the pre-change audit.
Customer accounts are passwordless: recover them by verifying the same SL avatar again.
Staff password recovery uses the existing owner-issued single-use activation/reset code.
Remember-device is explicit; otherwise the HttpOnly/Secure/SameSite cookie is a browser
session cookie. Tokens never enter localStorage or IndexedDB. Optional local draft storage
contains artwork only, keyed by account; metadata is stored in private server drafts.

Preparing artwork uploads bytes for validation and creates a resumable stage without
charging or granting anything. Every grid upload and separate shop listing fee is still
reviewed and confirmed in Aelo. Drafts/listing batches cannot set entitlements or supply
trusted prices. Batch metadata updates use ownership checks, revision checks and a single
transaction. Review actions require scoped staff authorization and an audit reason.
CSV exports neutralize spreadsheet formula prefixes. Reports never execute payouts.

## Snapshot repair and validation

The pink frame root cause and repair are documented in
[TRANSPARENT_SNAPSHOT_FIX_0_83.md](TRANSPARENT_SNAPSHOT_FIX_0_83.md): a diagnostic magenta
G-buffer clear survived a clipped matte pass as opaque foreground. Capture/grade targets
now initialize their entire region and restore relevant GL state; black/white matte
recovery produces straight-alpha PNG pixels. Legitimate pink clothing is preserved.
Transparent-mode preview uses black outside the keep-list subjects.

Automated coverage includes HUD scale/layout at 1080p/4K and UI scales 1/1.5/2;
finite voice scaling; authored XUI collisions; sticker history and server ownership;
queue stages/native consent and Windows Unicode file drop; focus/reduced login clock,
all eleven loop formats/seams/poster aliases; skippable/resumable setup; insufficient-L$
gating and interrupted/ambiguous upload outcomes; private draft/receipt routes, atomic
batch rollback, staff scopes, cookie choice and CSV validation. Browser fixtures exercise
worker thumbnails, progress/native handoff, stale sessions and responsive light/dark
pages at 375,1920,3840 pixels. All API fixtures are local.

Offscreen snapshot regressions cover 256 px,1080p,4K, AA0/4, light/dark composition,
clean frame/alpha, PNG encode/decode and preservation of pink foreground. Six tonemap
shader variants are checked separately. SDK `/Zs` checks parse the changed native units;
they do not compile/link a viewer. The existing Mac workflow runs the new portable tests.

Still required with your build: actual Windows/macOS login/focus and audio playback,
Apple file drops on both architectures, avatar/attachment cutouts in-world with AA,
controller/free-camera restoration, real model/grid warnings and uploads, headset/mute
indicators, profile drag editing at native UI scales and live shop verification/receipts.
No hardware FPS claim is made without those runtime measurements. Retain the existing
incremental build directory; use `BUILD_AELO_INCREMENTAL.cmd` or the GitHub incremental
option when you are ready.

Final maintained validation: 123 viewer checks (one platform skip), 391 backend tests,
three loopback browser suites, six shader variants and five snapshot framebuffer/PNG
cases passed. Both kits validate 3,500 payloads and 104 patches. The guarded overlay
applied to the disposable checkout and verified successfully. Mac payload parity,
canonical/deployment shop parity, JavaScript syntax and workflow YAML/Bash checks passed.

Broad discovery of historical viewer tests is not a clean Windows gate: older scripts
assume GNU `g++` is installed and some retain obsolete window counts or layouts. The
maintained Mac workflow and new redesign checks above are the passing gate used here;
those historical scripts were not represented as passing.
