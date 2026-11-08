# Viewer redesign architecture · 0.83

This is the architecture and phased work plan requested on November 7, 2026. It does not claim the planned features are implemented. The separate snapshot frame repair is the first source change, per the latest request. No viewer build, deployment or real payment is part of this pass.

## Confirmed scope

- Stickers remain **profile decorations**. “Surface” means the profile editing canvas; no in-world object modification or custom shared-world protocol is added.
- Premium login presentation, stickers, Creator Workspace and mic scaling work independently of RP Mode. Each uses its own existing enable state; RP-only behavior remains gated by `AurexaRP::active()`.
- Preserve account-local Health/Food/Hygiene/Sanity, existing decay/food rules and per-account saves. The HUD redo changes presentation and controls.
- Preserve the current website appearance and light/dark switch. Audit broken/slow flows before editing them.
- Owner sticker packs remain separate purchases at L$100 static / L$150 animated; creator stores retain their own prices. Server entitlements and existing configurable item/animation listing fees remain authoritative.
- Mesh uploads use the grid's normal upload capability and L$ charge. This work does not change creator sales payouts or add automatic outgoing payments.
- Original layered artwork will follow the written wood/leaf, glossy blue and segmented descriptions. No new HUD reference image accompanied this attachment; no tracing or copying is planned.

## Module boundaries and files, by phase

All paths below are relative to the kit root. Bare native filenames are under `source/indra/newview/`, JSON assets under its `app_settings/`, XUI under `skins/default/xui/en/`, and textures under `skins/default/textures/`. New module names are proposed until their phase begins; each phase will identify its final edit list before implementation.

| Phase | New isolated modules / assets | Narrow integration changes |
| --- | --- | --- |
| Snapshot frame repair now | `tests/test_snapshot_frame_083.py`, `tests/snapshot_frame_gpu_083.cjs` | `source/indra/newview/llaelophotostudio.cpp/.h`, `llviewerdisplay.cpp`, `llviewerwindow.cpp`; capture tests; manifest/workflow/package export |
| 1. RP HUD | `llaurexarphudrenderer.cpp/.h`, `llaurexarphudpolicy.h`, `aurexa_rp_hud_styles.json`, original layered `textures/aurexa/rp_hud/` assets | `llfloateraurexarp.cpp/.h`, `floater_aurexa_rp_hud.xml`, RP preferences XUI and per-account controls; keep `llaurexarp.cpp` as the stat manager |
| 2. Theme tokens | `llaurexathemepalette.cpp/.h`, `aurexa_theme_manifest.schema.json`, per-theme manifests | `llaurexatheme.cpp/.h`, existing theme selection/entitlement hooks; publish palette changes once per theme change |
| 3. Profile sticker editor | `llaurexastickereditor.cpp/.h`, `llaurexastickerhistory.h`, reusable thumbnail grid/cache | `llaurexastickers.cpp/.h`, `floater_aurexa_stickers.xml`, profile canvas hooks; existing shop layout/entitlement endpoints |
| 4. Creator Workspace / bulk mesh | `llaelobulkmeshqueue.cpp/.h`, `llaelobulkmeshreport.cpp/.h`, `panel_aelo_creator_mesh.xml` | `llaurexaworkspace.cpp/.h`, `floater_aurexa_creator.xml`, `llaelobulkmesh.cpp/.h`, standard mesh preview/quote/upload callbacks; old entry redirects to Creator Workspace |
| 5. Mic scaling | `llaurexavoiceindicatorpolicy.h` | `llvoicevisualizer.cpp/.h`, avatar name-tag mute indicator, appearance preferences XUI, account settings; separate self/others scales |
| 6. Snapshot integration checks | Reuse capture/matte policies and regression fixtures | Test the repaired capture with actual avatars and attachments when a native build is available |
| 7. Animated login | `llaurexaloginanimation.cpp/.h`, manifest-declared layers/audio | `llpanellogin.cpp/.h`, `llaurexaloginbackground.h`, `panel_login.xml`, theme assets; leave credential submission and grid selection with the existing login panel |
| 8. New-player flow | `llaurexaonboarding.cpp/.h`, `llaurexaonboardingpolicy.h`, `floater_aurexa_onboarding.xml` | Existing beginner-guide actions, preferences replay, first-run hook; versioned per-account step progress |
| 9. Website smoothing | Small `shop_auth`, upload-queue, listing-batch and admin-report modules where existing modules do not cover them | Canonical `Decoration-Shop/` HTML/CSS/JS and server modules; mirror only reviewed changes into its nested deployment repository |

New C++ translation units require explicit `CMakeLists.txt` registration. New shipped files enter `source-lock.json`; patch baselines stay unchanged. Apply the overlay to a disposable checkout and sync the current Mac kit after each validated phase. Never replace the working build tree with an older export.

## Theme token and manifest contract

Palette resolution: built-in neutral defaults → active theme palette → optional HUD style → user accessibility/motion overrides. Missing, unknown or invalid fields fall back individually. No theme needs custom HUD artwork. Colors are sRGB RGBA arrays with finite components in [0,1]; the renderer converts when appropriate. Font values select packaged font aliases, never arbitrary files or executable content.

```json
{
  "schema_version": 1,
  "id": "original_collection_id",
  "premium": true,
  "palette": {
    "surface": [0.06, 0.06, 0.07, 1],
    "frame": [0.18, 0.18, 0.20, 1],
    "text": [0.96, 0.96, 0.97, 1],
    "muted": [0.70, 0.70, 0.74, 1],
    "accent": [0.82, 0.84, 0.88, 1],
    "health": [0.90, 0.25, 0.31, 1],
    "food": [0.84, 0.64, 0.25, 1],
    "hygiene": [0.29, 0.69, 0.87, 1],
    "sanity": [0.64, 0.55, 0.91, 1],
    "gloss": 0.35,
    "font": "SansSerif"
  },
  "hud": {"frame_style": "organic", "fill_style": "smooth"},
  "login": {
    "poster": "login/poster.png",
    "layers": [{"asset": "login/layer1.png", "motion": "parallax", "strength": 0.02}],
    "logo": {"asset": "login/logo.png", "motion": "breathe"},
    "audio": {"asset": "login/ambient.ogg", "gain": 0.15},
    "max_fps": 15,
    "pause_unfocused": true,
    "static_fallback": true
  }
}
```

`premium` describes the collection; it does not grant ownership. Cached, server-validated entitlements select the usable theme. The manifest cannot supply URLs for credentials, scripts, arbitrary shader code or paths outside its asset directory. Reduced Motion and low-powered presentation select the poster and stop decorative animation. Ambient audio has a persistent mute control independent of animation.

## Rendering, state and UX contracts

- HUD: separate badge/frame/icon/fill/gloss/decoration draws; smooth, segmented and angled fill policies. Ship organic wood/leaf, glossy blue and block variants. Configurable icon mapping uses packaged heart, food, drop/potion and shield/bolt aliases. Tween values by elapsed time; bounded flash/pulse/shake/shimmer. Reduced Motion shows immediate values with a static low/critical marker. Preserve stat numbers and text labels for accessibility.
- HUD geometry: normalized draggable position, safe-area clamp after window/DPI changes, 50–200% scale, horizontal/vertical layout, compact icon mode, 20–100% opacity. Save only on settled changes through the account save worker. No frame-by-frame disk writes.
- Stickers: searchable/filterable thumbnail grid with categories, favorites and recents. Drag into the profile canvas, preview before placement, then move/rotate/resize handles and numeric fields. Immutable edit commands provide bounded undo/redo, multi-select, copy/paste, ordered layers and flip. Clipboard data carries item IDs/transforms only; the server revalidates the full layout on Save, including entitlement and bounds.
- Sticker persistence needs a schema migration for flip and grouped edits. Existing 12-placement limits remain until explicitly versioned on the server. Revocation, account changes and revision conflicts invalidate stale drafts safely. Selection/gizmos are editor-only and never appear on the public profile.
- Thumbnails: bounded worker queue for decode/resize/disk work, cancellation/generation IDs on account/theme changes, main-thread texture upload with a per-frame budget, visible-range virtualization, bounded LRU caches. No GL calls from workers and no full-catalog decode while scrolling.
- Bulk mesh: one queue model shared by the Creator tab and redirect; pending → validating → quoted → authorized → uploading → done/failed. Validate supported formats, names, triangle/LOD, physics and textures before authorization. Pause stops scheduling; cancel cannot revoke an upload already accepted by the grid. Do not retry an ambiguous charged request automatically.
- Bulk costs: obtain server quotes for every ready row; show total, balance and projected balance. Recheck session, file fingerprint, quote freshness, settings and balance before confirmation and each send. Block insufficient funds and open the standard Buy L$ flow. No custom wallet or invented upload prices. Report export runs off the render thread and omits credentials/local private data.
- Mic: multiply the existing distance/DPI-based logical size by per-account self/others values clamped to 0.5–3.0. Apply the same policy to speaking and mute badges; slider preview is local and immediate. Preserve existing voice state and hide rules.
- Login: use cached layers/small atlases, one bounded cosmetic clock, maximum 15 presentation updates/s, pause while unfocused/occluded. Forms, grid selector, errors, viewer identity/version and required notices render above a contrast scrim. No network/file operations in the animation draw routine.
- Onboarding: welcome → theme → optional shop link → optional RP setup → progressive action tour. Every step supports Skip, Back, Resume and Close; normal viewer input remains available. Checklist has no rewards until a reward policy is chosen. Replay starts a tour without clearing settings or granting items.
- Website: first record timings/errors for sign-in/link/reset, browse/search, upload/listing, receipts and admin queues. Keep existing page styling. Device linking uses the existing verified flow; password reset needs a configured trusted delivery channel before it can be advertised as working. Server prices, permissions, entitlements and audit records remain authoritative; administrative APIs keep their current authentication checks.

## Original asset specification

Logical UI size is independent of source pixel size. Use vector/procedural fills and highlights where possible, with transparent PNG only for original raster ornamentation. Stretch frame centers/edges; never stretch corners or bake text into images.

| Asset | Source size / format | Logical size and slicing |
| --- | --- | --- |
| HUD bar frame, each of 3 variants | 1024×256 RGBA PNG | 256×64 logical px; 48 px source margins (12 logical) on all sides; 4× source density |
| Badge frame, each variant | 256×256 RGBA PNG | 64×64 logical px; 48 px source margins (12 logical); keep icon separate |
| Stat icons | 192×192 transparent RGBA PNG or native vector path | 32–48 logical px; no 9-slice |
| Gloss and fill | Procedural clipped geometry | Normalized bar content box; no texture stretch artifacts |
| Optional leaves/studs | 256×256 RGBA PNG atlas, 4×4 cells | 15×15 logical px per ornament; 2 source-pixel gutters in each 64 px cell |
| Sticker thumbnail | 256×256 transparent PNG/WebP cache | Up to 128 logical px; preserve alpha; no 9-slice; source upload/atlas limits unchanged |
| Premium login poster | 1920×1080 RGB PNG/WebP | Cover-fit with safe area; static fallback mandatory |
| Login parallax layer | Up to 2048×2048 RGBA, maximum 3 layers | Cover-fit; avoid huge animated image decodes; decoded budget 64 MiB |
| Animated logo | Up to 512×512 RGBA | Transform/opacity animation preferred; no 9-slice |
| Ambient loop | Ogg Vorbis, mono/stereo ≤96 kb/s, 15–30 s | Stream/preload asynchronously; persistent mute and focus pause |

Every asset needs an original source/provenance entry and license. Existing font licenses travel with exports. Theme runtime targets are budgets to measure, not claims of proven frame-rate neutrality.

## Acceptance tests, per phase

1. HUD: stats independent of presentation; palette-only themes; all three fill/frame styles; icon remapping; drag/scale/layout/compact/opacity persistence; reduced motion; relog/account switch; clipping at 1920×1080 and 3840×2160 at 100/150/200% UI scale. Profile frame time with HUD on/off and hidden; no network or file work in draw.
2. Tokens: incomplete/invalid manifests, unknown font/style, out-of-range colors, malicious paths, unavailable/unowned premium assets, theme switch during async load, high-contrast light/dark palettes. RP off restores its previous presentation.
3. Stickers: grid virtualization and cancellation, search/categories/favorites/recents, drag preview, all gizmos/numeric edits, multi-select, clipboard rejection, history bounds, flips/layers, Save/Discard, conflicting revisions, entitlement revocation and account switch. Existing paid pack prices and unlock rules remain intact.
4. Mesh: multi-file/folder drop, malformed/unsupported files, missing textures, LOD/physics warnings, per-item/common settings, quote changes, insufficient L$ (no upload sent), explicit confirmation, current-balance recheck, pause/cancel/retry-failed-only, region/logout changes, ambiguous paid result, async report export. Use fixture capabilities; never perform real uploads in automated tests.
5. Mic: 50/100/300%, self versus others, speaking/muted states, near/far avatars, 1080p/4K and DPI scaling, live preference preview, persistence and reset. No voice state/network changes.
6. Snapshot: black/white matte recovery, empty world/only retained avatar, soft hair and clothing, frame edges/corners, crop/aspect changes, non-square 4K, AA on/off, transparent PNG alpha/encoding, composites on black and white, preservation of legitimate pink clothing. Regression must first detect a deliberately magenta/clipped frame and then pass with isolated state. Native in-world captures remain required after the user's build.
7. Login: every premium collection, free/static fallback, focus loss, reduced motion, low-powered mode, mute persistence, usable password/grid/error controls, login failure, missing/corrupt assets, safe manifest rejection. Measure CPU/GPU/texture memory against static login before enabling by default.
8. Onboarding: new/existing accounts, every Skip/Back/Close/Resume route, logout midway, missing shop service, RP declined, normal controls available, Preferences replay, light/dark themes and long localized labels. No automatic rewards.
9. Website: baseline timings/broken-flow report before changes; auth/link/reset expiry/replay, responsive keyboard use, upload progress/cancel/drafts, server-side batch validation, owned filters, verified receipt history, moderation/bulk permission checks, commission reports and audit log. Offline fixtures first; no live purchase, payout or deployment without an authorized task.

Use the normal permission and asset upload mechanisms throughout. Preserve viewer branding, privacy disclosures, required login functionality and source distribution obligations under the [Second Life Third-Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers). This plan is an engineering boundary, not a claim of formal certification.
