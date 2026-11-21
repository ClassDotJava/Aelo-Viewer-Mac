## 0.73 Premium identities
Native silhouettes, per-collection edge motion, themed wheel defaults and matching previews. See UPDATE_0_73.txt.

## 0.72
Everyday tools, local live bone stream and owner catalog/calendar. See UPDATE_0_72.txt for limits and validation.

## 0.26 installed skin assets

The native manifest enumerates concrete texture directories recursively so
every nested login/dock image appears in both the NSIS install and uninstall
lists. package_aurexa.py validates all Aurexa texture references before NSIS.
Login labels reserve 38 logical pixels for decorative checkmarks.
The launcher preserves a user-replaced soft-pop.wav during verified upgrades.

## 0.25 installer builder

BUILD_INSTALLER.cmd invokes build_aurexa.py --installer. After the normal build,
package_aurexa.py stages the native manifest into a fresh directory and compiles
the Aurexa NSIS template. The dist release includes matching source and hashes.
Requires NSIS 3 on the Windows build machine. See DISTRIBUTE_AUREXA_0_25.txt.
Windows build and live installation still require validation.

# Aurexa 0.24: shared GUI click routing

llui.cpp now routes UISndClick/UISndClickRelease through AurexaSoundButtons or
the bundled soft pop. llviewerwindow.cpp scopes pointer dispatch and supplies a
fallback only for consumed GUI presses; captured world tools are excluded.
The scope deduplicates press/release/commit effects per pointer button. Standalone
keyboard UI sound requests still route normally. Explicit null UUID choices
remain silent. Classic mode restores original press/release and window sounds.
Window open/close effects are suppressed in global custom/soft mode, so they do
not layer the stock effect over the chosen click. Alerts remain unchanged.
Deferred UI callbacks now prepare bundled local click data before queueing it.

All GUI clicks > Apply everywhere clears the five group overrides. Selecting an
individual group applies only to that group. Master/UI mute and volume still apply.
Production router tests cover native calls, fallback, duplicate suppression,
keyboard, deferred callbacks, silent choices, classic mode and alert preservation.
No Windows build or live audio-device validation is claimed.

# Aurexa 0.23: Gothic silver

Adds the optional chrome_hearts decorative theme through the existing native
AurexaGlass rendering path. Shared fields, buttons, menu/panel surfaces, docks,
and inventory inherit it. LLPanelLogin swaps its background assets and heading
font and keeps the existing credential handlers. LLHUDNameTag uses the matching
speech and name surfaces; text/depth and distance behavior are unchanged.
UnifrakturCook blackletter is limited to section and login headings, with the
bundled SIL OFL license. Chat and item names retain their authored typeface.
The artwork is original; the theme is inspired by Chrome Hearts, not affiliated.

Surface colors: indra/newview/app_settings/aurexa_theme.json > chrome_hearts.
Regenerate textures with tools/generate_aurexa_chrome.py (Pillow required).
These tokens are build-time inputs, not live preferences. Live accent color,
button/dock sizes, hover effects and auto-hide use the existing Studio settings.
No new blur pass, browser, or texture upload per frame is added.

AUREXA 0.22 SOURCE UPDATE — AUDIO AND WHITE MATTE
Read AUDIO_AND_WHITE_MATTE_0_22.txt first. Windows build/live validation pending.
Full RLV is NOT included; the experimental subset remains unchanged.

# Aurexa native alpha 0.21.1

Fix the Windows build failure reported at llfloatercamera.cpp:497. LLSD::Real
is double precision while setAurexaRoll takes F32. MSVC C4244 is fatal under
/WX (C2220). The UI boundary now makes that intentional conversion explicit
with static_cast<F32>. The existing finite/wrapped angle policy is unchanged.
Compiler warning policies remain enabled. No other viewer source code changed.

Validated with native translation-unit syntax, a float-conversion compile check
against the actual callback, retained camera behavior fixtures, and upgrade
patch/reapply/conflict checks. No Windows build or live viewer run is claimed.

## Retained 0.21 implementation notes

# Aurexa native alpha 0.21

Login: llpanellogin.cpp renders three cached glow quads over a dark background.
Motion repeats every 120 seconds with matching position/velocity at the seam.
AurexaLoginAnimate and AurexaReducedMotion control motion. No video, web page,
per-frame image upload or blur pass is used. Native authentication is unchanged.

Branding: APP_NAME / CAPITALIZED_APP_NAME translations, Windows viewerRes.rc,
application ICO, native login textures and build channel use Aurexa Viewer.
The internal secondlife-bin.exe build target and isolated settings filename stay
stable to preserve existing build and launcher paths. Platform names, service
URLs and upstream copyright/license notices remain intact.

RLV: llaurexarlvpolicy.h implements a bounded per-source restriction table and
parser. llaurexarlv.cpp checks owned-object owner-say, dispatches commands and
provides the opt-in control floater. Protocol reference:
https://wiki.secondlife.com/wiki/LSL_Protocol/RestrainedLoveAPI
This is original subset code; it is not Marine's RLV or Kitty's RLVa codebase.
Version replies explicitly identify partial support; versionnum returns 0.

Supported: unsit, fly, tploc, tplm, tplure, sendchat, recvchat with n/y/add/rem;
clear and clear=filter; getstatus / getstatusall with filter/separator; version,
versionnew and versionnum queries on nonzero signed 32-bit channels.
Options/exceptions on restriction commands, forced commands, notify, attachment
locks, inventory/outfit operations, IM/camera/environment controls are unsupported.

Hooks: agent stand/fly flags and teleport entry/execution; native public chat send
and receive (preserving emotes); object removal and account/session cleanup.
Turning the setting off releases restrictions immediately, including Debug Settings.
Queries are limited to 16 replies/second; messages to 4096 bytes / 64 commands;
128 controlling object IDs maximum. Unsupported commands are visibly reported in
the RLV panel. The panel lists the UUIDs and restrictions currently active.

Validation: policy tests and an extracted-production dispatcher harness cover
sender ownership, off state, controller isolation, releases, bounds, query
channels, session changes, object removal and reply limiting. Native C++20 syntax
and XUI checks accompany the update; a Windows link and live-grid compatibility
run are still required. Do not claim general commercial RLV-product compatibility.

## Retained 0.20 implementation notes

# Aurexa native alpha 0.20

Camera roll: LLAgentCamera stores a finite, wrapped session angle. updateCamera()
rotates the freshly computed up vector around the focus direction immediately
before updateCameraLocation(); position, focus and avatar orientation stay intact.
Roll is excluded in mouselook, appearance editing and flycam; full camera reset
and entering mouselook clear it. LLFloaterCamera provides tap/hold buttons, a
slider, Level and Reset view. The original orbit/track/zoom/preset controls remain.
Saved smaller floater rectangles expand to fit the new controls on opening.

Preset cycling: LLFloaterAurexaEnvironment in llaurexaworkspace.cpp/.h lists
bundled/user Windlight files and inventory/Library EEP assets by type. Directory
scans are cached until Refresh. Inventory notifications coalesce while visible.
Legacy files convert on selection through LLSettingsVO's existing converters.
Asset requests use a floater handle, account checks and per-component generations;
late replies cannot override newer choices or a shared-environment reset. A day
cycle supersedes pending sky/water loads, while sky and water load independently.
Only ENV_LOCAL is written. No region/parcel settings or inventory assets are edited.
Closing the panel cancels pending downloads but retains already-applied lighting.

Validation: modified translation units pass native C++20 syntax checks. Tests use
the actual native selection/completion methods with delayed/failed/out-of-order
loads, account changes, deletion/trash and region reset. Camera vector fixtures
exercise 35 angle/axis combinations over 300 frames and all excluded camera modes.
Pure policies cover wrapping, hold timing and preset cycling. UI XML, new control
bounds and all supported upgrade baselines are checked. The build consistency
stamp now includes shared camera/workspace headers to prevent mixed object layouts.
No Windows link, GPU rendering or live Second Life session was available here.

Reference behavior: https://wiki.firestormviewer.org/camera_floater
Implementation uses the existing Second Life camera/environment APIs.

## Retained 0.19 implementation notes

Collection auto-sort lives in llfloateraurexa.cpp/.h; shared name/category rules
live in llaurexacategories.h. XUI and llaurexacollectionlayout.h add header actions.
A single canonical category list populates all three category dropdowns.

The batch waits for inventory fetching/indexing to finish, then handles at most
256 records or 3 ms of classification per frame. Staged auto_category values are
committed locally as one undoable edit. Explicit categories, folder rules, links,
creator folders and wear state are preserved. Manual metadata edits cancel a
pending batch. Indexing is deferred while sorting; live UUIDs are re-resolved.
Folders are summarized bottom-up, ignoring supporting HUDs/notecards when a
primary category exists. Unknowns stay visible for review. This uses type/name
heuristics, not mesh inspection or AI recognition. Saving/index snapshots still
have a one-time cost proportional to collection size.

Kuromi is a third decorative theme through llaurexaglass.h, llaurexatheme.cpp,
llbutton.cpp and lltoolbar.cpp. Native artwork is generated by
 tools/generate_aurexa_playful.py from the kuromi token block. All dock actions
keep their own glyph badge and native callback. Existing readable viewer fonts
are retained; no proprietary typeface is installed. Custom accent colors still
apply to focus and selection; character art keeps its authored palette.

Validation: native C++20 syntax checks; actual auto-sort method harness with
1,200+ records, cancellation/manual overrides/native types/folder aggregation/
links/trash/deletion/repeat/rename/undo; category cases; 80 layout states; texture
registry and contrast checks. Upgrade/repeat/conflict checks cover every supplied
baseline through 0.18. These are source and fixture checks, not a Windows linked
build or live Second Life session.

## Retained 0.18 implementation notes

Fix confined to indra/newview/llhudrender.cpp. LLFontGL::render translates the
MODELVIEW matrix by LLFontGL::sCurDepth but only restores its UI offset/scale
stack. The HUD helper previously invoked it for four outlines and the main text
without isolating MODELVIEW. The foreground therefore received five depth
translations and crossed the orthographic clip plane as camera distance grew.
The first black outline could remain in range, explaining the black silhouette.

Each font call now has its own gGL.pushMatrix/popMatrix. The pop flushes the
pending vertices under their proper transform and restores the caller's matrix.
All outline/foreground passes keep the same intended depth and native world
occlusion. Text colors, alpha, font, emoji support and UI scale are unchanged.
The shared helper also repairs the same issue on native object floating text.
No settings migration or disabling depth tests is involved.

Validation: llhudrender.cpp passes Linux C++20 syntax checks. test_hud_depth.py
extracts the actual rendering block and compiles a matrix/LLFontGL harness. It
passes 72 depth/outline/fade combinations; the 0.17 block demonstrably fails at
foreground depth -4.9995 versus the intended -0.9999. This is a source-level
regression, not a Windows GPU run. Upgrade/repeat/conflict checks cover clean
source and every supported older version including 0.17.

## Retained 0.17 implementation notes


The two decorative themes now have different silhouettes and materials. Shared
button rendering routes native controls, checkbox/radio states and focus art to
the selected theme. Hello Kitty uses ear/cheek/bow nine-slices, a separately drawn
fixed-size nose, pastel backgrounds and dark ink. Y2K uses chrome edges, dark
centers, neon focus marks and capsule switches. Shape clipping is visual only:
native rectangular hit targets, keyboard access and callbacks are retained.

Toolbar commands retain their familiar glyph as a badge on a Hello Kitty head.
Every registered AurexaGlyph has matching generated face art. Y2K keeps the glyph
inside a circular metallic surround. Theme-specific hover/selected outlines reset
to the prior assets when switching back. Dock geometry and visibility code are
unchanged from 0.16. No viewer layout or new data model is introduced.

Light-theme ink adapts shared text and monochrome window icons. Menu and text
selection use their native selected foregrounds. Legacy folder selections get a
light pink fill so adapted dark text remains readable with or without focus.
Custom accent remains available for focus/category accents; the themed artwork
keeps its authored white face / chrome material rather than being recolored flat.

Validation: modified C++ translation units pass syntax checks. Texture registry,
all dock command badges, cutout masks, central text contrast and preserved AO,
TP-handler, dock-policy and login files checked. Upgrade package checks include
0.16 and every earlier supported baseline, repeat application and conflict stops.
The artwork proof is built from actual delivered textures; it is not an in-world
screen capture. Windows build/link and live SL interaction are still unverified.

## Retained 0.16 implementation notes


Offer lifecycle: LLOfferHandler::onChange updates every matching live IM projection,
then removes the matching toast even when no toast panel is live. Both change and
delete guard the weak channel handle. Actual teleport accept/decline/maturity
callbacks in llviewermessage.cpp are unchanged. test_offer_lifecycle.py extracts
and compiles the actual handler body into a minimal lifetime/order regression harness.

Theme routing: AurexaDecorativeTheme chooses kitty/y2k, empty preserves the existing
Dashboard/Modern/Glass flags. llaurexaglass.h routes shared native backgrounds and
buttons through registered 64px nine-slices; 256px emblems/tiles remain sharp at the
supported scale. New surfaces are dark berry or violet with contrasting light ink;
semantic colors are preserved. Large surfaces get one quiet corner motif. Legacy
folder/menu labels use the existing neutral-ink adapter. Login stays independent.
Theme choice sets Candy pink/Cyber cyan initially; the palette/custom color still
works afterward. No global settings reset or automatic theme migration.

LLToolBar uses AurexaDock::geometry for 32-72 UI-pixel buttons, scaled labeled
width and magnification-safe padding. Dashboard no longer forces 38px/pinned docks.
Native click capture, drag, focus, open menu and unread flashing still keep controls
available. UIScaleFactor uses the native requestResolutionUpdate callback; it scales
text/panels along with buttons. AurexaDockIconScale changes only art, not hit targets.
No extra blur passes or continuous decoration animation; reduced motion is retained.

Tokens: indra/newview/app_settings/aurexa_theme.json (kitty/y2k).
Generator: indra/newview/tools/generate_aurexa_playful.py (Pillow).
Settings UI: floater_aurexa_theme.xml, floater_aurexa_dock.xml; llaurexatheme.cpp.

Validation: changed translation units pass Linux C++20 syntax checks; actual offer
handler regression and expanded 32-72px dock geometry/motion checks pass. XML
bounds/assets, muted-text contrast and unchanged login/teleport action code checked.
Upgrade/repeat/conflict tests validate clean and all supported prior source trees.
This is not a Windows linked build or a live Second Life acceptance test.

## Retained 0.15 implementation notes


Optional color grading is in class1/deferred/postDeferredTonemap.glsl, after native
tone mapping and before either gamma or CAS. The original grade converts to display
space for its S-curve/saturation/tint, then back to linear. A zero strength returns
the input immediately; NO_POST bypasses the grade. pipeline.cpp supplies bounded,
finite uniforms and an opt-in tone-mix override. Exposure lock gates the existing
adaptation bounds. Defaults leave both features off.

LLFloaterAurexaGraphics uses the existing workspace translation unit. Its controls
capture a persistent LLSD settings snapshot before mutation, whitelist restoration,
and use native settings callbacks. The canonical vintage/HDR setting is restored
before its dependent flags. Opening the panel does not apply anything. Presets
and finite clamping are in llaurexagraphics.h. UI: floater_aurexa_graphics.xml.

Tests include actual Mesa GLSL compile/link for all six variants and shader color
samples. This is not Windows hardware validation or an in-world visual benchmark.
No Black Dragon code/assets, volumetric lighting, new reflection implementation,
universal mesh previews, or performance guarantees are included.

## Retained 0.14 implementation notes


Dashboard adds a view-aware path in `llaurexaglass.h`: login descendants keep their
authored styling; matte surfaces use reusable nine-slice assets. Shared native
widgets preserve callbacks and state. `LLFloaterAurexaHome` lives in the existing
workspace translation unit. Inventory search uses one Collection instance and
retains a pending search while inventory becomes usable. The toolbar migration
only replaces the exact prior defaults; customized commands survive.

Before 0.16, Dashboard used fixed 38px rows and 23px glyph bounds. Version 0.16
replaces those overrides with shared size/hiding/zoom preferences for all themes.
All themes retain native keyboard focus, click sounds and notification flashing.
Source of visual tokens: app_settings/aurexa_theme.json. Artwork generator:
tools/generate_aurexa_dashboard.py. Native XUI: floater_aurexa_home.xml; shared
rendering: indra/llui; default command placement: app_settings/toolbars.xml.

Validation is source-level and geometry-based, not a Windows/runtime sign-off.
No universal inventory asset preview, full PBR preview, or in-world HUD restyling
is claimed. Specialized native dialog layouts retain their existing structure.

## Retained 0.13 implementation notes


Collection now uses `AurexaCollection::layout(width,height,form,bulk)` as the
complete authority for parent-relative placement after construction/resize.
The default window is 1120 x 680; minimum 1040 x 640. `test_collection_layout.cpp`
executes this native helper for 80 state/size combinations, checking bounds,
sibling non-overlap and minimum scroll height. The old Python-only tests missed
the runtime displacement visible in the user's screenshot; those results did
not establish native visual correctness. Live Windows verification remains open.

`LLAurexaObjectPreview` registers `aurexa_object_preview` and owns a bounded
LLViewerDynamicTexture. It snapshots only the selected agent-owned worn attachment
and its child volumes. Rigged data uses the native skinning/raycast geometry path;
normal volumes apply scale/rotation/position, and flexible volume scale is already
baked. GPU buffers and texture references are owned by the panel and released on
item change/destruction. No raw object pointer survives snapshot construction.
Native dynamic textures save/restore the viewer camera and viewport around the
preview render; this does not call LLAgentCamera or change the user's world view.

This is not universal pre-rez inventory preview. No server access controls,
permissions or normal rez/wear actions are bypassed. No automatic wear/rez,
asset export, persistent mesh cache, image-based fake model or new network
endpoint is implemented. Unavailable geometry is explicitly labeled.

Material scope: diffuse/base-color textures and tint, current geometry/pose/LOD,
basic native preview lights and alpha blending. PBR reflections, normal mapping,
alpha-mask cutoff and exact projected UVs are not implemented. This limitation
must be presented when describing the feature. A geometry snapshot does not
animate; Refresh / reset obtains the latest state. Preview allocation limits:
256 parts, 512 faces, 500k vertices, one 512px render target. Only visible previews
render, on interaction plus a short texture warm-up interval.

Source checks: two C++ translation units pass pinned-header syntax/API checks;
80 native layout cases and asset/contrast/binding checks pass; build-guard suite
passes. Fresh/old/repeat/conflict upgrade simulations compare exact patched source.
Windows compiler/linker, GL driver and live SL appearance/interaction remain untested.

## Previous implementation notes

# Aurexa native alpha 0.12

## Collection and overhead update

`llfloateraurexa.{cpp,h}` and `floater_aurexa_inventory.xml` implement the new
folder-first workspace: category sidebar drop targets, Back history, inline
folder creation, progressive bulk tools and separate Preview/Organize inspectors.
Default size is 1160 x 760; minimum is 1040 x 720. Native follows flags resize the
outer regions; `layoutGallery` places the filter row, bulk row and scroll viewport.
`AurexaCollectionV2Applied` applies the List default once per account.

`AurexaStableOverhead` defaults to true. `llaurexaoverhead.h::angularOpacity`
keeps visible label alpha constant above the original angular cutoff.
`llvoavatar.cpp` retains time-based name expiration, while `llhudnametag.cpp`
uses the same stable-alpha preference for rendering and hit tests. Normal far
visibility culling remains. Rendering of the world and other HUD objects is untouched.

Thumbnails use native LLThumbnailCtrl / change_item_thumbnail. The worn-item
inspection action focuses LLAgentCamera on an already-loaded non-HUD attachment.
There is no standalone model-loading preview or automatic rez/wear side effect.
Native LLFolderBridge handles permission-sensitive folder drops, including Library
and world-object sources. Local category drops only accept agent inventory.

Tunable controls: Studio > Name tags & speech (stable zoom, gap, name/speech
opacity); Studio theme (Modern/Glass, surface opacity, accent); Collection Grid/List.

Validation: syntax/API checks for the three changed C++ translation units;
64 inventory geometry/state combinations; native chat/login byte preservation;
existing pure policy regressions plus new stable-zoom alpha cases; clean/old/repeat
patch simulations with exact source comparisons and retained compiled-output sentinel.
No Windows linker or live SL runtime is available here. Manual acceptance must
cover zoom, label expiration, min-size Collection, navigation, category multi-drop,
folder moves and confirmations, Library/object-content imports, wear, thumbnails,
camera focus and existing AO / nearby / environment tools.

## Historical implementation notes

# Aurexa native alpha 0.8.1

The 0.7.1 kit keeps the 0.7 native patch unchanged and adds a build-consistency
guard. `build_with_ui_guard` fingerprints `indra/llui/*.h` and
`indra/llcommon/llinitparam.h` after source preparation. Missing, invalid,
incomplete or changed fingerprints cause CMake's Release clean target to run
before the standard autobuild build. The stamp is marked incomplete before any
compilation and complete only after success and an executable existence check.
`--clean-rebuild` / `REPAIR_AUREXA_BUILD.cmd` forces that path.

The uploaded Windows trace identifies `__report_gsfailure` (subcode 2) returning
from `LLWindowShade::initFromParams`, which creates `LLButton::Params` on its stack.
The modern UI changes expanded that shared parameter structure. A stale-object
layout mismatch is a working hypothesis, not a confirmed root cause. Recompiling
all targets removes that possibility. No bounds checks or security checks were
disabled. See STARTUP_REPAIR.txt for the user workflow and validation limits.

This update follows the supplied monochrome fashion UI reference: white cards,
black actions, quiet neutral labels, generous spacing and charcoal viewer chrome.
It is C++/XUI inside the pinned official SL viewer, not a web wrapper.

## Integration

- `llfloateraurexa.{h,cpp}` implements the collection floater and inventory observer.
- `llaurexacategories.h` contains independently testable whole-word name hints.
- `floater_aurexa_inventory.xml` contains 24 reusable cards in a scroll container,
  a batch action bar and item details. The window starts at 1040 x 640 and now resizes (minimum 980 x 640).
- `commands.xml` routes the Inventory toolbar to `aurexa_inventory`.
- `menu_viewer.xml` uses Ctrl+I for Collection and Ctrl+Alt+I for Folder view.
- The original `inventory` floater registry/type is retained for callers that need it.
- `colors.xml`, standard button/floater/text/search/toolbar widgets and Aurexa
  textures change shared chrome. Warning/status colors and the global White tint
  are retained. Specialized dialogs retain their existing layout and controls.

Rounded controls use native nine-slice PNGs. Transparent card hit targets use a
valid transparent texture: missing LLButton images otherwise render a pink
fallback rectangle. Missing inventory thumbnails use neutral custom placeholders
rather than stretching low-resolution legacy inventory icons.

## Inventory behavior

The index retains physical folder and item/link entries. Folder browsing shows
direct children, including item and folder links; flat views and recursive searches
omit links to avoid alias duplicates. Trash and the Library root are excluded.
Actions and item metadata resolve links to their original inventory UUIDs. Background fetch and throttled refresh follow the
viewer APIs. Filtering searches item, category, hint, parent-folder name and tags.
Only one page of thumbnail controls is rendered at once. A full index rebuild
still occurs on inventory changes; large-account performance needs profiling.

Precedence is an explicit local item category, then an eligible direct-parent
folder rule, then native asset/wearable type. Legacy WT_HAIR means brow/bald base,
not modern mesh hair. Mesh objects without an assignment remain Unsorted. Name
and immediate-folder hints are visible but do not assign categories until accepted.
Whole-word matching avoids errors such as chair -> Hair. HUD/demo names override
fashion hints and are excluded from folder rules. Hints cannot establish the
actual contents or purpose of an opaque object.

Bulk selection is explicit checkboxes. Page navigation preserves the selection;
new searches/filters/sections clear it. Removed or no-longer-matching items are
pruned before batch actions. Apply category affects checked items; Accept hints
only affects checked objects that currently have a suggestion. Undo restores one
metadata snapshot and includes categories, folder rules, tags and favorites.

Folder rules affect direct-folder mesh objects without manual categories, skip
named HUDs/demos and non-object types, and apply to later eligible objects in the
same folder. Subfolders are not inherited. Clearing a rule does not clear other
items' explicit assignments. The rule button count excludes manual assignments.

Metadata is account-local `aurexa_inventory.xml`. Version 1 item records remain
compatible; an optional `folders` map is added. Unreadable metadata is preserved
and editing disabled. Writes use a temporary file plus rename; errors are shown.
No server inventory moves, renames, deletions or permission changes are made.

Wear requests use LLAppearanceMgr, wearable predicates and outfit locks. Body
parts, removing items and saved outfits use the established appearance UI.

## Build and upgrade

`source-lock.json` pins upstream viewer/build-variables commits and checksums both
patches. `aurexa-native.patch` handles pristine upstream; `upgrade-from-alpha-0.1.patch`
handles the previous alpha. Reverse checking the new full patch detects repeat
runs. Each candidate must pass git apply --check before application; conflicting
edits stop without reset. Build artifacts and downloaded dependencies are retained.

The source/ directory includes all changed source and skin files for review.
The builder applies patches; editing source/ copies does not modify build-work.

`python build_aurexa.py --prepare-only` fetches and patches without compilation.
`--configure-only` generates a Windows VS2022 solution. Normal builds use ReleaseOS,
up to four jobs, open components, PACKAGE=OFF and no signed installer. Both CMake
Python variables are pinned to the build environment, including llsd. Git Bash is
detected and added only to the process environment. These earlier launcher fixes
are preserved. START_AUREXA.cmd uses the source indra/newview working directory
and separate alpha settings, and is written only after a successful build.

## Validation

Completed for 0.2:
- GCC C++20 syntax/API check of the translation unit using actual pinned viewer
  and dependency headers; this is not linking or Windows compilation.
- Standalone category regression cases: brows/bald bases, hair, makeup, HUDs,
  demos, false substring matches and folder-rule exclusions.
- XML well-formedness, unique names, native control bindings, texture references
  and layout bounds; transparent buttons have valid images for every state.
- Full patch on pristine files, incremental patch on alpha 0.1, repeat-run
  detection, byte-for-byte comparison with updated source, conflict refusal,
  and preservation of a compiled-output sentinel in every case.
- Python syntax, mocked Git Bash discovery regressions and git diff --check.

The prior CMake interpreter repair was tested in the earlier launcher update.
This environment cannot perform a full Windows viewer build or in-world visual
inspection. Static layout checks cannot verify font metrics, interaction or actual
native rendering. Do not describe this as a tested production release.

## Windows acceptance

1. Apply the update over the existing kit, retain build-work, compile and launch.
2. Inspect the menu/navigation/status/toolbars, dialog controls and collection
   at 100% and 125% scale. Check labels, focus, contrast, clipping and scrollbars.
3. Check real thumbnails and missing-preview cards; there should be no pink borders.
4. Check Ctrl+I / toolbar Collection and Ctrl+Alt+I / sidebar Folder view.
5. On a small set, test multi-select, page changes, filtering, Apply, hints and Undo.
6. Test a product folder containing mesh pieces, a HUD, a demo and a notecard;
   verify rule exclusions, explicit overrides, rule clearing and future items.
7. Verify metadata across restart, account changes, item deletion and unreadable files.
8. Check wear/attach permissions, locked outfits, wearing state and Manage outfit.
9. Profile large inventories while fetching and while changing search filters.


## Native AO in 0.3

`llaurexaao.{h,cpp}` implements a singleton 0.2-second event timer and a small
configuration floater. `llaurexaaopolicy.h` holds independently tested state
precedence, pause and cycling logic. The service starts with toolbar loading,
waits for STATE_STARTED and usable inventory, and runs while the floater is
closed. LLAppViewer::disconnectViewer shuts it down before disconnect cleanup.

The AO observes stock animation signals on the agent avatar and requests the
assigned animation through LLAgent::sendAnimationRequest. It does not suppress
or replace the simulator's stock state signals; authored animation priority and
looping determine the visual override. Unknown states, AFK, appearance editing,
teleports and (by default) sitting pause playback. Only assets whose START request
was issued by this service are stopped; assets already signaled by another
system are not claimed. It does not stop all animations, revoke permissions or
change any other viewer's behavior. Stand recovery uses the motion actually
playing, keeps brief gaps in the simulator's standing signal from interrupting
playback, and backs off up to 30 seconds when an animation repeatedly fails.
A finished one-shot stand moves on when cycling is on and replays otherwise.

Metadata `aurexa_ao.xml` stores original inventory UUIDs in named sets plus their
preferred movement assignments, stand interval, sit option and enabled state.
Inventory links are resolved and deduplicated; only animation items in the
agent's inventory outside Trash can be assigned. No inventory item is copied,
moved or deleted by the AO. Saved items are fetched by ID when needed, so
moving or renaming an animation does not change its assignment. The AO list
distinguishes loading items, Trash, and links that could not be found. Vault
cleanup skips assigned items. Saves use unique temporary files and atomic
replacement, keep a previous backup, and retry transient write errors. Both
the current format and existing version-one sets load from the account folder.

Toolbar command `aurexa_ao` opens setup; Shift-click toggles on/off. Empty sets
open setup instead. Enabled state controls the toolbar highlight. A separate
`aurexa_ao_settings` command is available in the toolbar palette. The per-account
AurexaAOButtonAdded flag adds the AO button once for existing accounts, then
respects the user's toolbar arrangement. Ctrl+Alt+O opens the panel.

The main full patch now targets 0.3. Incremental patches cover both 0.1 and 0.2.
The Windows launcher probes the existing output executable for write access
without changing bytes, and stops before patching when Windows blocks it.

Additional completed checks: syntax/API compilation for the AO source, toolbar
integration and floater registration; AO policy test cases; single registration,
UI bindings and bounds; fresh/0.1/0.2 patch application, repeat runs, conflicting
source refusal and compiled-output preservation. No Windows link or live SL
playback was performed here. Notecard import, script/HUD extraction, asset
priority editing, set sharing and full Firestorm AO parity are out of scope.

Live acceptance: test on/off, 2 cycling stands, walk/run, a seat with its own
animation, ground sit, teleport/region crossing, a missing inventory animation,
closing the AO floater, switching sets, restart persistence, and another resident
observing the resulting movement. Verify the native toolbar's Shift-click and
highlight states at the user's UI scale.


## Floating UI in 0.4

See FLOATING_UI.md for theme tokens and native limitations. This pass changes
button drawing, HUD text drawing, XUI skins and collection geometry/tooltips.
Inventory filtering, sorting comparators, categories, metadata, actions, keybinds
and AO service code are unchanged from the 0.3 checkpoint. Sort labels expose
the existing descending Recent and ascending Name ordering. Category stripes
reflect existing categories, never rarity.

Toolbar lift is draw-only, bounded to 3 UI pixels, with no hit target changes.
The existing hover glow uses an exponential ease-out whose three time constants
cover the configured 120–180 ms transition. Reduced motion snaps visual states.
Textures are shared 64px nine-slice images. Shadows are baked; no framebuffer
copies, scene blur passes, per-frame texture generation or additional timers.
HUD outlines add four font draws using one projection; chips only protect HUD
attachments. Font sizes, text colors and deliberate alpha fades stay authored.

Resize changes only the positions of the existing 24 controls; it never fetches
new assets or re-sorts/rebuilds the inventory. Thumbnails remain 104px squares.

Validation: C++20 syntax/API checks on llbutton.cpp, llhudrender.cpp and
llfloateraurexa.cpp; XML/control/texture checks; bounded resize geometry; fresh
source and upgrades from 0.1, 0.2, 0.3; repeat application, conflict refusal, and
compiled-output preservation. Windows compile/link, actual pixel contrast, font
metrics, motion and live interaction remain in-viewer acceptance work.

Additional Windows checks: hover and click every toolbar tool; tab through
controls and verify the blue focus outline; verify AO selected state and all
shortcuts. Resize Collection from 980x640 through 1440x900, scroll the last page,
select/check/favorite cards and use bulk actions. Test HUD labels against bright,
dark and busy scenes, with light/dark colored text and authored alpha. Toggle
Reduce motion and ensure it affects only UI transitions. Check existing special
dialogs with custom button images and white content areas.


## 0.5: top bar, palette preferences and explicit sorting

`llaurexatheme.{h,cpp}` and `floater_aurexa_theme.xml` provide native palette and
custom color controls. Theme initialization runs at LLViewerWindow::initBase,
after settings/colors are available, before creating the base UI. Live updates
use stable LLUIColorTable references. Only named Aurexa surface textures receive
automatic palette tints; native media, checkbox and window icons retain authored
image colors. Selected surfaces are opaque neutral masks, with black/white ink
chosen from sRGB relative luminance. Focus accents are darkened when needed.
No shader blur, runtime image generation or additional rendering timer is used.

Shared top-bar skins remove continuous backing strips. Top-level menu branches
draw separate capsules. Status-bar mouselook restoration keeps its background
disabled. Navigation history, parcel indicators and native controls remain. The
world viewport's top extends to the window top so transparent areas reveal the
world; existing camera/picking calculations use this same world rectangle. Test
mouselook, UI scaling, window resizing, snapshots and top-bar hit targets live.

Inventory sort choices are populated with explicit LLSD values in postBuild.
The selected field and independent direction are persisted in viewer settings.
`llaurexasort.h` separates pure ordering from UI wiring. tests/test_sort.cpp checks
six orders, duplicate keys and comparator asymmetry. Search, assignment, folder
rules, wear, local metadata and AO engine behavior remain unchanged. The original
reported sort symptom was not reproduced live; this is a rebuilt control path,
not a claimed diagnosis of the original failure.

The source package includes upgrade-from-alpha-0.4.patch; older upgrade patches
also target 0.5. The kit retains its original directory name for build reuse.
The new theme and top-bar code passed syntax/API checks on the pinned headers;
layout, XML, textures, command/keybind preservation and fresh/upgrade/repeat/conflict
workflows are checked. These checks do not replace a Windows link or live SL test.


## Folder browsing in 0.6

Collection defaults to Folders. Direct children include folders and loose items;
Open (on a card or in details) enters the real folder. Root and Up navigate the
hierarchy. The path is ellipsized with a full-path tooltip. All items retains the
flat, deduplicated original-item collection. Folder cards sort before item cards;
Recent for a folder is the newest contained item creation date, including nested
contents, not a claimed folder creation or modification timestamp.

Search/category filters recurse within the open folder. Opening a result clears
search, category and sidebar filters so every eligible child is visible. Favorites
and Needs sorting search globally and may include folders; Wearing remains items
only. A deleted/trashed open folder returns to the inventory root on refresh.
Empty folders remain visible. Broken links and links outside the agent inventory
or into Trash are excluded. Folder-link navigation opens the actual target path.

Existing version 1 metadata is preserved. Folder `display_category`, `tags` and
`favorite` fields share the existing folders map. `display_category` intentionally
does not overwrite the old `category` field, which remains the eligible direct-
parent mesh-object rule. Categorizing a folder labels that folder, never recursively
categorizes/moves its contents. Bulk Apply supports mixed folder/item selections;
Accept hints remains item-only. Undo includes both item and folder metadata. Item
link edits use the original item record; folder-link edits use the target folder.

Changed native files: llfloateraurexa.{h,cpp}, llaurexafolders.h, CMakeLists.txt,
and floater_aurexa_inventory.xml. The helper header isolates hierarchy inclusion
and folder-first ordering for test_folders.cpp. Source patches and launcher now
support fresh source and upgrades from all five prior alpha checkpoints.

Completed checks: native C++20 syntax/API check with actual viewer headers;
folder hierarchy, empty folders, item/folder links, scoped category search, flat
view deduplication, six sort modes/directions; XML bindings/assets and bounds at
980/1040/1280/1440 widths; all upgrade/repeat/conflict workflows and retained build
output. No Windows linking or live SL session was available.

Remaining live acceptance: browse a nested creator package with a HUD, notecard,
thumbnail and item link; label its folder Hair and find it with the Hair filter;
Open must reveal all contents. Check folder favorites/tags, mixed bulk Apply,
Undo and restart persistence. Confirm old object-folder rules still work. Try an
empty folder, an outfit folder, a folder link, and trashing the currently open
folder through Classic inventory. Check Up/Root, keyboard focus, resized layouts,
large inventories, and wearing a linked item through the standard item action.


## Nearby chat in 0.7

The stock handler suppressed agent toasts whenever UseChatBubbles was enabled,
conditional on the pane's expanded flag rather than actual visibility. The same
conditional could bypass a dead/disabled channel when the pane was collapsed.
The handler now guards channel liveness and DND unconditionally after history
insertion. Popup selection uses visible history ancestry, expansion, minimized
floater/host state, selected conversation and the existing overlap check. Bubble
settings do not participate in popup suppression. A collapsed pane no longer
bypasses the user's noaction/flash/openconversations notification preference.

llaurexachatpolicy.h isolates that decision for test_chat.cpp. Existing mute,
script error, direct-message command and history/logging paths remain intact.
llviewermessage.cpp and llvoavatar.cpp remain unchanged: the native engine already
handles bubble delivery, emotes, whisper/shout, typing, distance and lifetime.
Only nearby toast wrappers receive AurexaGlass; other toast skins are unchanged.
panel_chat_item.xml adds a soft text shadow. No per-frame rebuild or blur added.

AurexaTheme::initializeChatPreferences runs once from LLViewerWindow::initBase.
Persisted AurexaChatDefaultsApplied protects later preferences. On first upgrade,
it enables UseChatBubbles and NotificationNearbyChatOptions=toast, as requested.
Appearance exposes the native notification choices, native bubble checkbox and
NearbyToastLifeTime (3–120 seconds). It does not change object IM preferences.
Existing lifetime/fade values remain in effect until changed by the user.

Native syntax checks passed for llfloaterimnearbychathandler.cpp,
llaurexatheme.cpp and llviewerwindow.cpp. Scenario tests cover a closed expanded
window, visible window, minimized floater/host, other selected tab, collapsed
pane, overlap, every native notification choice, DND and destroyed channels.
XML/control/asset/bounds and upgrade checks cover fresh source and 0.1–0.6,
repeated runs, conflict refusal and preserved compiled build output.

Live Windows acceptance still needed: receive messages after closing a detached
nearby window and closing/minimizing its Conversations host; switch between nearby
and IM tabs; collapse to an input line; cover chat with another floater. Confirm
side cards while bubbles are enabled, and no duplicate cards while reading the
visible history. Test bubble on/off, whispers/shouts/emotes, distant/offscreen
speakers, mute/DND, object notifications, noaction while collapsed, duration,
restart persistence and UI scaling. Native IM logging/routing must remain intact.


## Glass, AO randomization and collection performance in 0.8

AO: randomIndex maps a uniform draw to all choices except the current index.
Available choices are deduplicated by animation asset. Randomize operates on the
selected movement without forcing the avatar into that movement or enabling AO.
Stand cycling has a persisted per-set random flag; old sets default to sequential.
The independent state/ownership checks and native animation requests remain intact.

Inventory: retain index, folder, page and filters across reopening. Observe changes
while closed; start fetching only when incomplete. Snapshot native descendants,
then process metadata/search work with a real-time LLTimer budget of 3 ms and a
256-entry ceiling per frame. Initial traversal and allocation are still synchronous.
Build into a separate index and swap only after completion; changes arriving during
indexing schedule a follow-up. Empty folders, physical links, target validation,
Trash exclusion and local categories stay supported. Folder recent dates propagate
in reverse native category preorder, once per folder rather than once per ancestor
of every item. Direct browsing uses parent-to-entry indices. Search waits 180 ms;
large global searches and sorts remain synchronous and need live profiling.

Glass: llaurexaglass.h supplies shared drawing and dark-neutral text adaptation.
Panel/floater, menu, list, scroll container, editor and progress backgrounds use one
small nine-slice texture; nested panels use a lighter layer. Buttons, checkboxes and
radio controls retain selection/disabled/focus behavior. Semantic accent strips,
icons, media, world textures, thumbnails and avatar HUD content remain content.
Neutral text colors adapt at draw time; authored colored chat/link/error text is
preserved. AurexaText/Muted/Focus and list stripe tokens switch live and restore on
return to Modern. No widget parameter structures were enlarged. Glass is opt-in
and uses alpha compositing, not real-time scene blur. No added frame copies/shaders.

Checks: native syntax/API checks of all changed translation units; exhaustive AO
no-repeat/uniform-choice mapping up to 200 choices; folder-date equivalence on a
10k-folder/100k-item synthetic tree; existing folders/chat policies; XML geometry,
bindings/assets; clean and 0.1–0.7 upgrade/repeat/conflict checks; build-guard tests.
Windows linking, visual rendering and real-account frame times remain unverified.


## Top-bar, AO access and chat polish in 0.8.1

Native LLMenuItemBranchDownGL paints only the highlighted menu surface. Status
background chip, clock and balance backing are removed. Idle navigation and
favorite buttons are transparent with rounded hover/pressed surfaces. The
landmarks button scales its background correctly; its placement is explicit.
Location/search fields share a dark rounded surface with light text. Existing
callbacks, menu accelerators, parcel icons and layout-stack resizing remain.

The AO primary toolbar click opens/focuses the window. Shift-click retains
quick on/off when writable and populated. onOpen fits saved positions to screen.
The Randomize button inherits the same style as its neighboring controls.

LLHUDNameTag uses lightened colors only for presentation, preserving alpha and hue.
Name-only labels have no backing; left-aligned speech has a rounded background at
28% of the user's ChatBubbleOpacity. The old solid header strip is removed. Native
hud_render_text continues providing outline and soft shadow; object-authored HUD
colors and chat-history colors are unchanged. Side toasts use the same lightened
colors for normal/read-only text, explicit soft shadows, and one 50% glass image.
The generic rectangular toast wrapper shadow is skipped only for nearby chat.

Validation: changed C++ translation units checked against viewer/dependency
headers; XML, assets, bindings and patch upgrades checked. Windows runtime and
interactive rendering cannot be verified here. Check both Modern/Glass themes,
small window sizes, AO with populated/empty sets, Shift-click, and chat over
bright sky and dark scenery in a running viewer.

## Reference-inspired native login in 0.8.2

Replaces the sidebar/news split with a centered light-glass card, an original
pre-softened backdrop, navy member icon, large light fields and a slate action.
The native account combo, password mask, saved-account controls, callbacks,
password-help/signup actions and start-location items remain. Location/grid
settings expand beneath the form. The existing trusted login media control is
available through Second Life news and navigates on demand, preserving its grid
URL and parameters. Returning to login restores the default login button.

LLPanelLogin::reshape centers the card in a scrollable canvas; expanded options
and small windows remain reachable. LLLineEditor exempts LoginField* images from
dark-glass surface and ink replacement. Button states use Login* assets so the
in-world theme cannot replace their light/slate palette. No shared widget Params
were enlarged. Matching locale overrides retain translated strings without
reintroducing stale controls. LoginHeading/LoginField font sizes are scoped to
this page. The added textures have no copied reference pixels or watermarks.

Validation for 0.8.2: changed C++ translation units pass g++ C++20 syntax/API checks
against the pinned viewer and its dependency headers. Login bindings, translated
hierarchies, native credential handlers, field security settings, textures and
card bounds checked. Build-guard suite: 11 passing tests. Full patch installation,
repeat runs, upgrades from 0.1 through 0.8.1 and conflict refusal checked with
compiled-output preservation. The narrow 0.8.1 migration verifies its baseline
(including AO/chat/top-bar files, with CRLF normalization for text) before applying,
preventing partial upgrades from older versions. ZIP integrity checked. A Windows link/startup,
interactive visual comparison and real-account login have NOT been performed.
Test the page with saved/new users, remember-password on/off, Enter/Tab, location
and grid changes, expanded options in a short window, localized UI, and both
Modern/Glass modes when running the viewer.

## Native floating docks in 0.9

Only toolbar_bottom/left/right participate; read-only tool palettes are unchanged.
LLToolBar animates its button panel toward the appropriate edge, retaining a
10px activation strip. A delay prevents flicker while crossing gaps. Fully hidden
panels are invisible and do not consume mouse input. Button zoom uses real
rectangles, frozen during an active click; icons are sized by a toolbar-specific
LLButton::getOverlayImageSize override. Reserved padding and spacing keep the
magnified hit targets separate. Original command dispatch, callbacks, ordering,
native wrapping, tooltips and selected/disabled drawing are retained.

Drag/drop restores base geometry before insertion-rank calculation. Tool dragging
and docked voice dialogs pin the docks; capture, focus, open context menus and
active notification flashes reveal them. Zoom and slide updates do not relayout
the full toolbar each frame; base layout reruns for command/mode/size/window
changes. Reduced motion turns off zoom and makes visibility changes immediate.

AurexaDockSize, AurexaDockAutoHide, AurexaDockMagnify, AurexaDockZoom and
AurexaDockHideDelay are persisted settings exposed through a new Dock settings
floater. A per-account one-time flag adopts icon-only presentation while retaining
command locations; subsequent user choices remain. The original appearance UI
opens the dock preferences. Existing Glass/Modern rendering remains in effect.

Shared class headers changed (no added widget Params). The build-consistency guard
therefore requires a clean recompilation on upgrade, keeping downloads and source.
Validation includes changed translation-unit syntax/API checks, dock policy tests
for delayed hiding/reveal, frame-rate independence, reduced motion and disjoint
hit targets across supported sizes; XML controls/settings/layout checks; all
supported patch upgrades, repeat runs, and conflict refusal; build-guard tests.
No Windows link/startup or live dock rendering/input validation is available here.


## 0.11 — everyday workspace

Overhead geometry is shared by size, rendering and picking in llhudnametag; labels
preserve their native fonts and colors through LLVOAvatar. The name badge remains at
the head anchor while speech grows upward. llaurexaoverhead.h has a standalone
regression test for independent card sizes, growth and pointer clearance. Original
nine-slice art is generated by tools/generate_aurexa_overhead.py.

Collection adds native drag sources via an LLButton subclass without changing shared
LLUI parameter layouts. Native LLFolderBridge targets are retained for asynchronous
confirmation callbacks and use the existing inventory panel handle. Folder moves
therefore reuse the original permissions, protected-folder, cycle and link checks.
Grid/list layout and current folder creation are exposed beside existing sorting,
category metadata and incremental indexing. Outfit drops delegate to LLAppearanceMgr.

llaurexaworkspace owns compact Nearby and Sky & lighting floaters. Nearby calls a
shared LLFloaterIMNearbyChat::sendChatText pipeline without editing the Conversations
draft. The original sendChat wrapper retains its clearing/focus behavior. Lighting
uses local EEP environments and existing preset/adjustment floaters.

Validation uses native Linux C++ syntax checks against pinned dependency headers,
XUI/settings/artwork checks, standalone behavior tests, and all supported migration
paths including 0.10.1. Windows linking/startup and live-world rendering remain unverified.


## 0.27: Optional beginner help

Native LLFloaterAurexaHelp provides eight explicit lessons with persisted progress.
LLView appends scoped hints only while AurexaBeginnerHelp is enabled; no hover actions run.
AurexaGuide and AurexaHelpText are dependency-light production policies tested by
`python tests/test_beginner_help.py /path/to/viewer`. Popup XUI uses the shared theme.
See BEGINNER_HELP_0_27.txt for settings, content paths and validation limits.


## 0.28: Installed UI integrity

The builder compares staged skins and fonts against source hashes. The NSIS
manifest generates existence/length checks for every payload file after extraction,
and forces archive CRC verification. Release information identifies source kit 0.28.
The separate artwork repair restores only known theme PNG/font paths, validates
all payload bytes first, backs up changed originals and rolls back failed copies.
See INSTALLER_UI_FIX_0_28.txt and tests/test_artwork_repair.py.


## 0.29: Layout spacing

Aurexa XUI reserves its own 25px header: header_height equals legacy_header_height.
Environment onOpen no longer reshapes to a pre-header constant. Nonresizable
Aurexa panels consistently anchor top-authored children to the top. In LLButton,
replacement textures for unscaled controls keep the original image footprint,
not the larger label hit rectangle; drawing, glow and focus share those bounds.
Tests/test_ui_spacing.py exercises the production draw branches and XML geometry.

## 0.30 Life and Desktop workspaces

Two additional native themes and independent toolbar profiles. Original code-generated
artwork, a compact Life Home deck, themed login, and light-surface ink.
See LIFE_AND_DESKTOP_0_30.txt and tests/test_workspace_themes.py.
