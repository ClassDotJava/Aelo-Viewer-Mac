# Aelo HUD replacement audit

Source audit of the supplied screenshot and the current source overlay, November 10, 2026. This document records the causes, command migration plan, and files for implementation. Rendered theme conformance and live switching checks remain pending.

The quality target applies to every theme. Themes retain their individual appearance while sharing consistent sizing, interaction states, typography, component construction, and asset quality. The white square above Conversations belongs to an attached HUD, as confirmed by the owner.

## Confirmed lifecycle failure

`RPTopBar::update` in `source/indra/newview/llrptopbar.cpp` reads `RPTopBarEnabled` and suppresses `mStatusBarContainer` and `mTopInfoContainer`. It creates Orbit inside `main_view` with `addChildInBack`. It has no control over the toolbar view, the chiclet notification well, or movement floaters.

`LLViewerWindow` constructs `panel_toolbar_view.xml` before the in-world UI is initialized. `initWorldUI` creates and attaches the chiclet bar, then loads and shows the toolbar view. `setNormalControlsVisible` also enables the chiclet bar independently. `LLToolBarView::draw` shows the left, right, and bottom toolbar panels from `mShowToolbars`, radial mode, and the presence of commands. Those decisions do not read `RPTopBarEnabled`.

The overlap can therefore occur with a fresh account using default toolbars. Saved layouts reproduce it after upgrades. Theme switching reloads independent toolbar files and can expose the same problem again. Changing XUI visibility defaults alone would be overridden by the draw path.

## Screenshot ownership inventory

| Visible element | Creator and show path | Cause and required change |
|---|---|---|
| Brass left dock | `LLToolBarView::postBuild`, `loadToolbars`, `draw`; `toolbar_left` in `panel_toolbar_view.xml` | Command buttons are loaded from account or bundled toolbars. Orbit suppresses neither their construction nor their visibility. Migrate command placement and construct their active presentation through one layout mode. |
| Brass right rail | The same owner, using `toolbar_right` | Independent from Orbit's gauges. Move context actions into the managed right rail. |
| Brass bottom dock | The same owner, using `toolbar_bottom` | Orbit currently implements Fast Travel as a temporary arc. It has no general replacement action bar. Add the command-backed action bar and overflow before removing the old presentation. |
| Top-right rectangular `99+` | Native `LLChicletBar`, `notification_well_panel` in `panel_chiclet_bar.xml` | It is explicitly made visible during world UI initialization and normal-control updates. Route unread presentation through one badge while keeping notification and IM actions available. |
| `99+` on Orbit's bell | `Orbit::snapshot` and `Orbit::draw` | The same notifications are independently presented by Orbit. The folded badge also extends two logical pixels past the right edge because its reservation includes the ring alone. Include the badge's full bounds and use a single counter. |
| White square above Conversations | Attached HUD, confirmed by the owner | Its controls belong to the attachment. It is excluded from the viewer-launcher migration. |
| Walk pad | `LLFloaterMove`, registered as `moveview`; `floater_moveview.xml` | Native floater with specified placement, saved rectangle and visibility. Orbit neither places nor themes it as a distinct managed component. Register its frame and preserve Walk, Run, Fly, directional, turn, and vertical actions. |
| Availability tooltip over the rail | `Orbit::snapshot` calls `mPortrait->setToolTip`; `LLToolTipMgr` supplies normal hover placement | It describes the portrait, but has no anchored placement or rail exclusion. Anchor its measured rectangle to the portrait with a collision fallback. |
| Inventory window | `LLFloaterAurexa`; both `inventory` and `aurexa_inventory` register the legacy inventory wrapper | The toolbar command opens that wrapper. Orbit's Inventory drawer also chooses the wrapper first. Route Inventory to Vault when enabled and expose the classic wrapper in overflow. |
| Conversations window and cream messages | `LLFloaterIMContainer` / `floater_im_container.xml`; embedded chat through `LLChatHistory` and `AurexaHistoryBubble` | This is a separate window and message path from Aelo Nearby. Both paths need the shared chat component and frame. |
| Bright green scene areas | Orbit's panel has `setBackgroundVisible(false)` and a transparent mouse background | The source audit has not identified a green Orbit placeholder. The screenshot includes visible scene surfaces. Check the rendered draw owner before changing scene visibility. |

## Saved-state and theme traps

`AurexaLayout::toolbarFile` chooses separate files for Moonveil, Contact Sheet, Sims, macOS, Lo-fi, Windows 11, Pupcore, Cutecore, and the survival layout. Other themes use `toolbars.xml`. `loadToolbars` prefers the per-account file, falls back to the bundled file, and runs older default-layout migration code. `switchThemeLayout` saves the current theme's file and loads the next one.

Preserve a versioned snapshot of the original per-theme toolbar command lists and display modes before migrating their presentation. Live Classic switching must restore that snapshot. Loading or saving Orbit must not replace the original lists with an empty toolbar set. Test first login, an upgraded profile, theme switches, toolbar customization, and shutdown separately.

Native notification and inventory behavior also have callers outside the HUD. Retain the native command and service objects required by those callers. Gate creation of obsolete visible toolbar and badge widgets through the selected layout mode. Place notification models and action handlers outside the presentation lifecycle.

## Theme and rendering mismatch

Orbit draws procedural discs, arcs and glyphs from `AurexaThemePalette::current`. That palette reads manifest tokens and mixes the manifest surface with the native control color. `RPOrbitStyle` can independently force Arcane, Holo, or Soft Orb geometry.

Native floaters already pass through `LLFloater::draw`, `AurexaGlass::draw`, and premium frame drawing. Native buttons also have theme-aware rendering. These windows share an existing Aelo frame path. Their assets and component rendering differ from Orbit's palette-only shapes. The screenshot supports a mismatch in visual treatment, while the precise selected theme at capture time remains unverified.

`AurexaHistoryBubble::draw` uses the active theme's general `Card` image when no shop chat pack overrides it. That image can contain cream paper, illustrated corners, and frame detail. Repeating it for every message creates the cream-box treatment in the screenshot. Its body and header reserve fixed padding and widths. Aelo Nearby has a second bubble implementation in `llaurexaconversation.cpp`. Replace those general-card uses with a shared dedicated chat surface that preserves equipped chat packs and badge behavior.

The current Orbit font helper uses the native small sans-serif font. It does not apply the complete manifest type specification. Compass geometry uses a fixed 40-segment fill and arc, with text drawn independently of an interior clip. The tooltip, notification badge, and moving rail labels have separate visual bounds from their control rectangles.

Affected frame and component paths include Conversations, its torn-off sessions, Nearby Chat, both inventory windows, Walk, tooltips, native panels, and the common button and resize controls. Most ordinary floaters already use the common floater renderer, so migrate that renderer and its component resources once. Audit specialized previews and browser-backed windows for their own draw paths.

## Source conformance review

| Theme | Orbit source path | Window and chat source path | Remaining evidence |
|---|---|---|---|
| Modern | Manifest palette plus native-control color mix | Modern surface/control resources and general Card fallback | Render all HUD elements and windows in light/dark at requested resolutions and scales |
| White Matte | White Matte palette | White Matte surface/control resources and Card fallback | The same rendered capture matrix |
| Moonveil | Moonveil palette with Auto geometry derived from frame style | Moonveil art, premium frame and Card fallback | The same rendered capture matrix, including animation and reduced motion |
| Contact Sheet | Contact Sheet palette with Auto block geometry | Contact Sheet art, premium frame and Card fallback | The same rendered capture matrix, including animation and reduced motion |

This is a source conformance review. It provides no screenshot pass or frame-rate result. Extend the capture matrix to every supported theme before calling the all-theme quality pass complete. Inspect contrast against actual composited surfaces and preserve warnings, links, selections, disabled states and keyboard focus.

## Proposed command homes

Use the native command IDs and callbacks, preserving behavior, permissions, enable conditions and shortcuts. The command inventory currently contains 50 registered IDs. Bundled toolbar layouts refer to 29 distinct IDs. One of those, `voice`, has no entry in the delivered `commands.xml`, which currently makes toolbar loading skip it. Resolve this existing alias to the intended voice-controls action explicitly.

The command map appended below covers all registered IDs and the existing `voice` reference. A build-time validator should compare the map to both the command registry and every bundled toolbar file. At runtime, import valid saved command IDs into a managed home or the All tools overflow. Report unavailable IDs during migration without silently dropping saved settings. Menu-only actions also require a reachable menu route.

The proposed primary layout has the portrait and availability at top left, the compass at top center, the gauges and one notification badge at top right, the main navigation rail at left, context tools at right, Photo Studio/Flycam/Environment/Build/Poser in the bottom action bar, and an overflow button for remaining tools. Walk and chat/toast presentations receive separate bottom-left slots. Draw overhang, tooltips and motion bounds are included in the reserved rectangles.

| Orbit home | Old command IDs | Action retained |
|---|---|---|
| Top-left portrait | `profile`, `picks` | My Profile and Picks |
| Compass and location | `compass`, `aboutland`, `places` | Compass, About Land, and Places / landmarks |
| Left rail · People | `people`, `chat`, `aurexa_nearby`, `speak` | People, Conversations, Nearby Chat, and push-to-talk |
| Left rail · Inventory | `inventory`, `appearance` | Wardrobe & Vault by default when enabled, Classic Inventory in overflow, and Outfits / Wearing |
| Left rail · Search and Map | `search`, `map`, `minimap`, `destinations` | Search, World Map, Mini-map, and Destinations |
| Top-right stats | `performance` | Native performance details |
| Right context rail | `move`, `view`, `aurexa_camera_motion`, `aurexa_graphics`, `aurexa_sparkles`, `aurexa_roleplay` | Walk pad, camera controls, motion, graphics, reflections, and Roleplay tools |
| Bottom action bar | `snapshot`, `aelo_flycam`, `aurexa_environment`, `build` | Snapshot and Photo Studio, Flycam, Environment, and Build |
| Overflow · Avatar | `avatar`, `gestures`, `aurexa_ao`, `aurexa_ao_settings`, `aurexa_overhead` | Avatar, Gestures, AO toggle and settings, and name-tag settings |
| Overflow · World | `aurexa_home`, `aurexa_tools`, `myenvironments` | Aelo Home dashboard, Events, and My Environments |
| Overflow · Shopping and creating | `marketplace`, `marketplacelistings`, `aurexa_shop`, `aurexa_creator`, `aurexa_packer` | SL Marketplace, Listings, Decoration Shop, Creator Workspace, and Product Packer |
| Overflow · Settings | `preferences`, `aurexa_theme`, `aurexa_dock`, `aurexa_sounds`, `aurexa_login_background`, `aurexa_rlv`, `voice` | Preferences, Themes, Dock settings, Sounds, Login appearance, RLV, and Voice controls |
| Overflow · Photo and activity | `360capture`, `aelo_now_playing` | 360 capture and Now Playing |
| Overflow · Help and support | `reporter`, `gridstatus`, `aurexa_help` | Report Abuse, Grid Status, and Aelo Help |

Keep Back, Forward, teleport Home, Fast Travel and its scoped shortcuts in Orbit navigation. Pose Studio and Watch Together retain their separate actions through the action bar or overflow. Native alert, group notice, inventory offer, voice-call, and IM response actions remain reachable through their existing windows and the single notification entry point.

## Files before implementation

1. Mode ownership and migration use `llrptopbar.cpp/.h`, `lltoolbarview.cpp/.h`, `llviewerwindow.cpp`, `panel_toolbar_view.xml`, `panel_chiclet_bar.xml`, `app_settings/settings.xml`, and `settings_per_account.xml`. Preserve native services while changing presentation creation and live switching.
2. Add the requested `llrphudlayout.cpp/.h` registry and geometry policy. Include it in `newview/CMakeLists.txt`. Integrate `llmoveview.cpp/.h`, the tooltip path, the native toast/screen-channel path, and Photo Studio's UI visibility transitions. The manager does not exist in the current source.
3. Consolidate visual components in `llaurexathemepalette.cpp/.h`, `llaurexaglass.h`, the shared premium artwork helpers, `llfloater.cpp`, `llbutton.cpp`, toolbar rendering, `textures.xml`, and original theme asset files. Identify exact replacement asset names before that phase.
4. Migrate `llchathistory.cpp/.h`, `llaurexaconversation.cpp`, `llaurexaworkspace.cpp/.h`, `floater_im_container.xml`, `floater_im_session.xml`, and `floater_aurexa_nearby.xml` to shared chat presentation and compact layout.
5. Route inventory entry points through `commands.xml`, `llrptopbar.cpp`, the inventory menu callbacks, `llfloateraurexa.cpp/.h`, and Vault's existing enabled flag and overflow. Keep explicit native folder operations connected to their native inventory panels.
6. Add command-map validation, ownership assertions, geometry and live-switch tests, and theme capture coverage. Update `source-lock.json` and guarded overlay history after source edits so incremental and Mac kits receive the same source.

## Implementation order and acceptance

First introduce one mode owner with an atomic switch, saved Classic state, and command coverage validation. Build the replacement action bar and tool routes before retiring old visual widgets. Then add managed bounds for Orbit, Walk, notifications and tooltips, and remove the second counter. Consolidate theme rendering, then migrate Conversations and Inventory. Finish compass, label, glyph and gauge polish, scale persistence, and rendered testing.

In debug builds, assert that Orbit owns the active HUD while classic toolbar and notification presenters have no visible instances. Verify the inverse mode after live switching. Check effective visibility through parent chains and repeated relogs, not just a widget's local visible flag.

The current Orbit test covers its own geometry, travel shortcuts, heading easing and count formatting. It does not inspect simultaneous native toolbars, migrated account layouts, notification-widget construction, live switching, tooltip bounds, or the full rendered screen. The geometry probe for this audit confirms the folded badge's two-pixel right-edge overhang at 1080p, 1440p and 4K and at 75/100/125/150% global scale.

Acceptance requires a fresh profile and an upgraded customized profile, all supported presets, live layout switching, one visible notification badge, command reachability, window drag and resize, missing-monitor restoration, mode changes, Photo Studio, mouselook, tooltips, calls and notifications. Capture before/after at 1080p, 1440p, and 4K, at 75/100/125/150%, across light and dark themes, with reduced motion and motion enabled. Measure frame time in the same scene and cache layout until its inputs change.

## Implemented source

- **Orbit ownership.** `Me → Orbit HUD layout` changes layouts live. Orbit clears the Classic toolbar commands and destroys the old notification button. Native toolbar containers and conversation chiclets stay available to existing viewer code. Classic commands, button display modes, and saved toolbar files are reused on return.
- **Command migration.** The centered bar opens Photo Studio, Flycam, Environment, Build, Pose Studio, and All tools. All tools exposes native commands and puts saved tools first. It also includes Classic Inventory, the native Snapshot floater, Watch Together, and the Voice controls route for the old `voice` entry. CMake checks bundled toolbar commands against the registry.
- **Placement.** A shared geometry policy reserves space for the action bar, Walk, the portrait tooltip, conversation chiclets, bottom toasts, and chat. Chat anchors to the lower left when its minimum size fits. The chat title menu switches between docked and floating placement. The white square in the supplied screenshot belongs to a worn attachment and is controlled by that attachment.
- **Theme and chat.** Orbit surfaces and frames read the active theme palette. The common window and button path serves both inventories, both chat layouts, and Walk. The two chat renderers use a dedicated message surface and retain equipped chat packs. Chat offers compact rows and adjustable window opacity. Premium frames and button artwork still come from the selected theme.
- **Window sizing.** Chat and inventory support 60–150% local scaling, shared scale presets, Ctrl+wheel, Ctrl+/−/0, and title-bar settings. Each account stores Orbit size and position separately. Windows uses monitor identity and display scaling. Other platforms currently use display scaling as the saved-layout key.
- **Inventory.** Orbit opens Wardrobe & Vault when enabled. Classic Inventory remains available in All tools and through the existing explicit Classic shortcut.

## Conformance checks

The layout test covers the six managed regions at 1080p, 1440p, and 4K, at four UI scales, plus narrow viewports. It checks that regions stay inside the viewport and that the notification badge stays inside its ring. The palette test validates the declared surface, frame, text, and accent tokens for Modern, White Matte, Moonveil, and Contact Sheet. These are geometry and source checks. Rendered contrast, complete window coverage, and frame times require running the rebuilt viewer.

### Checks in the rebuilt viewer

- [ ] Use a fresh account and an upgraded account with customized left, right, bottom, and radial toolbar commands. Switch Classic → Orbit → Classic twice, then relog with each mode selected. Confirm that saved Classic commands and display modes return.
- [ ] Create unread IM, group, and system notifications. Verify one Orbit badge, the `99+` cap, and the native notification window anchor. Test a call and a scripted dialogue.
- [ ] Open Conversations, standalone Nearby, Walk, Wardrobe & Vault, and Classic Inventory. Check docked and floating chat, compact and comfortable rows, opacity, verified badges, and hover timestamps.
- [ ] Verify Ctrl+I, the Classic inventory shortcut, and the action bar. Search All tools for the saved commands and test push-to-talk press and release.
- [ ] Capture the same scene in Modern, White Matte, Moonveil, and Contact Sheet at 1920×1080, 2560×1440, and 3840×2160. Repeat at 75% and 100% window scale. Inspect label truncation, light/dark contrast, focus states, window borders, and equipped chat packs. Repeat with reduced motion enabled.
- [ ] Drag and resize a window, move the viewer to another monitor, then relog. Compare frame time in the same scene with both HUD modes.
