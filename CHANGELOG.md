# Aelo Viewer changelog

## 2026-11-21 - Photo Studio crash on exit

- Fixed the shutdown order that let Photo Studio access the camera after it
  had been deleted. Studio now ends its session before avatar and world cleanup.
- Disconnecting cancels pending captures and restores temporary settings without
  capturing a viewpoint, resuming flycam or applying Keep view. Normal in-world
  Studio exits retain camera restoration and Keep view.
- Added isolated regression coverage for repeated cleanup, pending captures,
  missing camera/region and account changes. Updated incremental source payloads;
  viewer build and native exit validation remain for the user's build.

## 2026-11-21 - Animated decoration interiors and visible weather

- Added themed scene loops inside all 33 built-in illustrated name tags and
  all 17 illustrated chat packs. Each loop has 32 real frames, with smooth native
  interpolation, optical resolution selection and shared bounded texture caching.
- Generated six missing cute-style interiors; reused matching generated scene
  artwork for the other collections. Names, badges, portraits and chat layout
  stay steady. Animate artwork and Reduce interface motion control playback.
- Extended the background underneath the decorative rim to close empty gaps.
  Grouped messages keep continuous joins. Complete name-tag ornaments now retain
  uniform scale while narrow connector strips adapt to the reading area.
- Replaced sparse weather point tests with depth-tested billboard layers so
  rain and snow appear near the avatar as well as in open views. Choosing a
  preset or raising an effect slider now activates its local preview. Status
  explains shelter, isolation, zero intensity and paused motion.
- Added loop-pixel, native draw-state, fitting, real resizer and GPU shader
  checks, plus an animated browser preview. The previous weather shader fails
  the new nearby-snow regression check; the updated six shader variants pass.
  No viewer build, install or launch was performed.

## 2026-11-21 - Compact name tags and transparent photo review

- Removed the extra 48-pixel decoration padding from overhead name tags.
  All 33 illustrated tags now use artwork-derived insets, a shared compact
  portrait/text layout and continuous rims without mirrored side repetitions.
- Retained at least 512px source sampling for the small illustrated rims.
  Text, badges, portraits and collision bounds use the same fitted geometry;
  plain tags and speech-bubble spacing keep their existing defaults.
- Fixed the grey Photo Studio preview caused by uploading non-power-of-two
  photos directly to LLImageGL. Both interfaces now use a separate bounded,
  padded review texture with cropped UVs and the original aspect ratio.
  Saved PNG pixels, export dimensions and transparency stay unchanged.
- Added an explicit preview-upload failure message while preserving PNG saving.
  Passed 23 focused layout, SDK, matte, input and upload checks, plus a browser
  fixture using shipped name-tag artwork. No viewer build or launch was run;
  native acceptance remains for the user's incremental build.

## 2026-11-21 - Photo Studio SDK build fixes

- Fixed four compiler compatibility errors in the native presenter: mutable
  panel factory parameters, explicit tooltip/heading string arguments, and the
  inventory accessor used to classify sky, water and day-cycle presets.
- Updated the source payload checksum and retained the previous revision for
  incremental updates. The prepared viewer checkout was left untouched.
- Passed 14 isolated SDK-contract, layout, state, input and transparency checks.
  Full native compilation and runtime validation remain for the user's build.

## 2026-11-21 - Windows build lock recovery

- Diagnosed the failed incremental build as an abandoned C++ compiler holding
  `vc143.pdb` (C1041/D8050), then released that verified orphan without deleting
  downloaded dependencies, compiled objects or the PDB.
- Added OS-backed build leases for the launcher folder and working checkout.
  Overlapping attempts stop before changing source or overwriting the active log;
  stale lock files do not prevent recovery after a launcher crash.
- Added read-only compiler ownership checks before source preparation and explicit
  synchronized MSVC PDB writes. The launcher never terminates compiler processes.
- Passed 42 build guard, logging, launcher and incremental-policy checks using
  isolated fixtures and mocked build tools. No viewer build or launch was run.

## 2026-11-21 - Photo Studio native core

- Added a native camera shell with shutter/timer controls, lens presets,
  Photo, Portrait, Transparent, Selfie and Pro modes, plus a Classic fallback.
- Integrated built-in poses, owned animation playback, local joint editing,
  Windlight/EEP presets and graphics settings into Studio.
- Added Aelo shadow, precision AO, contact-depth, glint, reflection and bloom
  controls with temporary-setting restoration and login recovery for the
  graphics/camera-setting journal.
- Added checkerboard review, background PNG encoding, capture cancellation,
  guarded preset callbacks and shared Origin entry/exit transitions.
- Passed 13 isolated policy/resource/input/transparency checks. Native runtime
  testing awaits the user build. Tiled 8K, async GPU readback, the full gallery/
  editor and redesigned 20-person sessions remain later redesign phases.

## 2026-11-20 - Creator Stores

- Added a structured Creator Store builder with free basic branding, store
  pictures, separate directory thumbnails, hero/section banners, backgrounds,
  curated styles/fonts, collections, approved page blocks and masked stickers.
- Added a native Creator Stores directory and store pages, plus Store Studio in
  Orbit/command search. Existing shop Stores navigation supports the new service
  and retains Legacy access.
- Added source-preserving image processing, real resolution tiers, quality
  fallbacks, bounded animated artwork, muted video processing and private media
  delivery with audience checks.
- Added private autosaved drafts, undo/redo, optimistic revision conflicts,
  restore/history, exact-version owner review, publishing, temporary schedules,
  draft-only team editors and platform reset/report tools.
- Added optional validated store-only theme packs using the existing checkout.
  Visitors do not need to buy a creator's store theme.
- Added browser/source/schema/permission checks and private nightly store audits.
  Native controls require a new viewer build; in-world acceptance remains listed
  in docs/creator-stores/test-checklist.md.


## Photo, weather and placement tools · November 20, 2026

- Added **Shared Photo Sessions** for a host and up to four nearby guests: invitation consent, optional camera following and group poses, a shared countdown, and local Snapshot Studio previews. Camera and pose control restore when leaving; taking over the camera stops following. Private session coordination is deployed on Railway. Pictures and inventory are not relayed.
- Added **Weather Studio** with local rain, snow, mist, surface sheen, wind, motion controls, saved presets and shelter detection. Precipitation respects scene depth. Reduced Motion pauses movement, weather defaults off on a new login, and transparent isolation captures exclude it.
- Added **Smart Surface Placement** in Orbit and Creator Mode: click a surface, inspect a cyan ghost, adjust the contact face, angle, gap and grid, then apply through normal edit permissions. Selection and transform changes cancel stale previews. Supports a single world object or linkset, with native Undo.
- Added Snapshot Studio shortcuts for sessions and weather, and expanded Creator Mode's dock layout for the new placement tool.
- Fixed the Replay help-text compiler error found during the authorized incremental build. Builds now preserve full compiler output in **aelo-latest-build.log**, with previous attempts in **build-logs/**.
- Windows incremental build **26.5.0.263242235** passed, along with service, shader, resource and layout checks. The viewer was not launched. See [tool instructions and limits](docs/photo-weather-placement.md) and the [validation report](docs/validation/photo-weather-placement-2026-11-20.json); in-world multiplayer, visual and GPU-performance testing remain separate checks.

## Creator Mode preview source · November 19, 2026

- Added the first native Creator Mode stage: menu/toolbar/Orbit entry points, a configurable Ctrl+Alt+E toggle, creator dock, token-driven inspector surfaces, setup interests, workspace presets, private local notes and mode restoration.
- Roleplay needs pause through a separate mode lease. Returning preserves the player's own pause setting. Existing creator tools and native upload permissions/charges remain in use.
- Added face-aware quick actions, numbered diffuse thumbnails and scale/rotation handles in the existing throttled UV preview. Classic Edit can switch live through a deferred editor rebuild. Reopening the editor refreshes native control state.
- Source-only preview: no build or native visual/performance pass has been run. Extended history, the new texture-card browser, advanced gizmos and remaining full-brief work are listed in [Creator Mode implementation status](docs/creator-mode/implementation-status.md).

## Alpha 0.83 follow-up · November 18, 2026

Changes since the previous saved changelog below. Viewer entries describe the current source kit and require a matching viewer build. The website outfit-review update is deployed. In-world testing and an actual macOS compile remain separate checks; these notes do not claim measured FPS gains or complete visual parity with mockups.

### Outfit Catalog and sharing

- Outfit Catalog browsing is native inside the viewer, accessible from Orbit's Inventory expansion, command search, and Outfits. Existing catalog links clicked in Aelo open the native card.
- Browse New outfits, Trending, Staff picks, Following, Favorites, and My uploads. Search by title, creator, or outfit code, with style, fit, presentation, occasion, and season filters. Cards use paged results and lazy, cached thumbnails.
- Share selected outfit pieces with a photo, resolved creator credits, and optional Marketplace or store links. Outfit codes open the same hosted card. **Select all**, **Clear**, and a selected-piece count simplify large outfits, including pieces that finish loading later.
- **My uploads** includes private and pending cards. Upload results display the outfit code and provide a route back to the card. Private upload, shared links, and public submission have clearer labels and states.
- Existing General-rated cards can be submitted with **Publish to Discover** without re-uploading their photo or changing their code. The publication action stays above **Share current outfit**, outside the details scroller.
- Website owners approve submissions in **Owner Studio → Outfit Catalog → Needs approval**, using their existing website owner login or recovery key. No owner-avatar login is required. The workspace includes photo and turntable previews, product credits, report reasons, search, pagination, Published/Rejected views, confirmation, and audited approval/removal.
- Private, friends-only, and unlisted cards stay out of the public-listing review workspace. Public discovery exposes approved General thumbnails; details and spins use signed-in access checks. Aelo blocks and on-device SL mutes remain separate.
- Catalog sign-in shows a persistent account status, prevents duplicate verification attempts, supports cancellation, and handles pending or expired challenges. A stale account refresh cannot clear a newer token.

### Local outfit previews and Rig Preview

- Preview the currently loaded outfit locally in 3D. Orbit and zoom the camera, choose standing/T/A poses, adjust lighting and background, and capture 24 angles automatically from a front-facing starting view.
- Shared turntables contain rendered pictures, not downloadable avatar geometry. A still-photo fallback remains available.
- Rig Preview has a Simple workflow, saved body-part choices, optional worn pieces, standard body-region fallbacks, and Advanced controls. Head, torso, hands, and feet are handled independently.
- A remembered body declaration can drive the optional self-only local body mask. It does not change another resident's view of the avatar.
- Added local revision history, notes, reload, and camera-preserving comparison for creator imports.
- Whole-outfit capture shares a bounded geometry allowance across attachments, skips fully hidden legacy faces, and identifies oversized items rather than silently omitting visible geometry. Photo Studio is available when a full capture cannot fit.
- **Shoe Contact** is directly accessible in **Orbit → Menu** with **Detect footwear**, separate automatic height adjustment, a one-shot ground snap, and detailed loading/classification feedback.

### Creator workflows and Instant Replay

- Product Packaging has **Builder**, **Checks**, and **Buyer preview** views, delivery templates, folder/item selection, permission checks, reviewed fixes, move undo, and checklist export. Layout fixes separate the delivery heading, folder status, draft contents, and navigation.
- The existing **Outfits → Edit Outfit** editor is the shared clothing-ordering surface, with a Vault shortcut. Same-type drag ordering has a ghost and insertion feedback; Alt+Up/Down and session Ctrl+Z/Ctrl+Y history are supported.
- **Attach here** lists attachment points and their occupancy. **Take off** uses the native removal flow, and **Tattoo areas** shows the system tattoo's assigned texture regions. Roleplay wardrobe restrictions remain in force.
- Instant Replay adds an opt-in rolling capture, 15/30-second targets, 720p/1080p and 30/60 FPS choices, capture-layer presets, review playback, trimming, and local MP4/GIF export. Export requires a local FFmpeg executable; actual clip length and quality depend on the memory budget and performance.
- Roleplay's **Home Tool** brings setup guidance, object assignment, room drawing, quick food labeling, themed actions, and difficulty presets together. Detailed per-zone/item rates and existing serving/disposal settings remain available.

### Profiles, decorations, and themes

- Profile Showcase uses a responsive layout with a compact header, Activity, expandable About, searchable group tiles, and inline details. Real Life remains a separate tab. Readable/Legacy options and Full artwork, Subtle, and Plain presentation remain available.
- Profile decoration reads apply audience and Aelo block checks automatically, with the existing local SL-block checks retained.
- Free sticker placement keeps original saved coordinates and supports up to 30 elements, scale, rotation, flips, opacity, group selection, and undo/redo. Stickers now draw above the profile's artwork, frames, content, and Activity media. They remain clipped to the profile itself.
- Hosted profile frames gain source-dimension validation, sharper static companions, preserved corner geometry, owner warnings, and simplified rendering when the available artwork cannot fit safely. Recovery and replacement of every legacy hosted master remain ongoing work.
- Refreshed premium artwork for **Deep Current**, **Velvet Hour**, **Crimson Court**, **Gothic Eclipse**, and **Velvet Senpai**, with theme-specific animated artwork for their interface pieces.
- Updated Aelo branding uses the new abstract logo and matching wordmark. The website entrance uses the symbol by itself.

### Graphics and performance controls

- Cinematic Graphics adds **Precision contact AO**, local **Timings**, and optional **Adaptive FPS** controls.
- GPU timing reads wait for available results instead of blocking the frame. The readout includes shadow maps, lighting/AO, post-processing, and render-target allocation information.
- Adaptive FPS defaults off. Under sustained GPU load it can reduce reflection sampling, shadow distance, and AO sampling, then restore them as load eases. Adaptation pauses during capture and Photo Mode.
- The cached UI target keeps native window dimensions independently of the scene-resolution divisor, helping preserve interface sharpness when the scene is rendered at reduced resolution.

### Website and distribution

- Added the Aelo viewer website with a logo entrance, moving procedural background, animated transition into the page, light/dark mode, and a searchable Features page.
- Downloads and release history support Windows, macOS, and Linux entries with OS/architecture-specific links. Release Studio manages drafts, publication, release notes, source links, and optional checksums; installer files remain hosted on GitHub Releases or an approved asset host.
- Owner Studio can permanently delete alpha access keys, in addition to revoking them.
- Catalog connection and Chrome verification routing were corrected while retaining certificate and trusted-service checks.

### Stability and latest build-dependent fixes

- Fixed the catalog-related startup crash caused by URL registration running before font initialization.
- Outfit photo fitting now stays inside the image control's current bounds instead of moving the control to cached coordinates that can overlap drawer buttons.
- Unpacking **Accept / Keep** delivery prompts now use central undocked placement instead of the bottom-right notification dock, including offers from the user's own objects. Keep/Discard responses are unchanged.
- The latest sign-in, publication-bar, preview-placement, and unpacker-popup changes are prepared in the source kit. Build the matching viewer to receive them; no automatic viewer build or installation was run for these follow-ups.

## Alpha 0.83 · November 14, 2026

Changes since the Orbit UI redesign. This alpha uses the Second Life 26.5.0.42122621216 codebase.

### Orbit and navigation

- Orbit adds customizable tool rails, a bottom action dock, a compass, status controls, a command wheel, and Fast Travel. Adjust dock and button sizes separately. Switch between Orbit and Classic at any time.
- The searchable command palette opens with **Ctrl+Alt+K**. **Go to** opens with **Ctrl+Shift+K** and brings landmarks, favorites, recent destinations, and SLURL previews together. **Ctrl+K** still opens Camera Controls.
- The portrait menu links to your profile, availability, Activity, and **Switch Accounts**, which uses the viewer's saved logins. The volume mixer offers mute all and separate controls for voice, media, music, and other viewer sounds.
- Dock hover and press feedback follows the active theme. Scripted object menus are positioned within the viewer, and more windows support independent scaling.

### Chat and notifications

- Redesigned Conversations with a searchable chat list, clearer unread and typing indicators, and a composer with emoji and GIF controls.
- KLIPY GIFs play directly inside chat cards. Enable **Automatically load KLIPY GIFs directly in chat** in **Preferences → Chat media**, or use **Load KLIPY GIF** on a message. The inline card uses the full space for the animation.
- Chat text effects can preview while you type. Grouped, Framed, Compact, and Legacy message styles let you choose how messages are laid out.
- Quick Chat lets you type in-world without opening the full Nearby Chat window. Region arrival messages use resident names when available.
- Orbit notifications show the sender and unread count. Hover or focus a preview to read the message. The bell opens history, per-category settings, snooze, and Do Not Disturb. Accepted and declined teleport offers now clear their associated notifications and unread counts.

### Themes and interface

- **Kitty Hotline** has animated cat-ear dock buttons with distinct hover and active states. The viewer loads the artwork with the rest of the theme.
- Theme frames preserve their corners and edges when resized. Chat bubbles, tooltips, and window borders use simpler shapes when artwork cannot fit cleanly.
- Aelo Studio has searchable theme cards, ownership and style filters, and favorites. Purchased and downloaded themes appear in the same gallery. A viewer with theme download support can install catalog theme updates without a viewer rebuild.
- **Arcade Cabinet**, **Paper District**, **Sample Room**, **Night Service**, and **Kitty Hotline** have matching artwork and decoration sets prepared for the shop. Availability follows the shop catalog. Official themes can be published, updated, or removed through Owner Studio.
- Theme customization includes cursor artwork, dock backgrounds, button shapes, and window controls. Choose an animated GIF wallpaper for the login screen or Home.
- Fixed cramped and clipped labels across Preferences, including Graphics, Voice, Privacy, Movement, and Roleplay.

### Creator tools and graphics

- **Pose Stand** adds a T-pose and ten other fitting poses, with an optional movement lock. Search for **Pose Stand** in Orbit to open it.
- **Edit Studio** adds a choice of left, top, or icon-only tool placement, with clearer labels and shortcuts for finding properties and commands.
- **Bulk Mesh Upload** has separate queue and results views, clearer per-file fee quotes, and a review step before retrying an upload with an uncertain result. **Rig Preview** has **Fit model** and **Focus view** controls, plus a finger wiggle, run, jumping jacks, and fitting poses for testing a rig.
- Cinematic Graphics adds **Aelo shadows & contact lighting**, a **Material glints** slider, and preview modes for inspecting shadows and ambient occlusion.

### Animation Overrider

- The AO recovers interrupted stand playback and keeps a local recovery copy of saved sets. Missing animation assignments are reported in the AO window. The AO also supports a Typing slot and Firestorm set import.
- Wardrobe & Vault protects animation items and links used by saved AO sets from being moved to Trash during batch cleanup.

### macOS

- The build launcher prefers Python 3.12. The build and DMG scripts include the compiler and packaging fixes used to complete the earlier Mac build, including the VLC plugin cache and resource placement fixes.
- The Mac source and packaging checks passed for [the November 14 Mac source revision](https://github.com/ClassDotJava/Aurexa-Mac-083-GitHub-20261106/commit/cc6f2765b6afa0ccb1af5b3b6658a13473640c54).

### Latest source changes

- **Origin animations** open and close windows from their launchers. Minimized windows return to their dock shortcut or a labeled chip. The same motion covers Orbit drawers, tabs, menus, and tooltips, and adapts under load.
- In **Aelo Studio → Window animations**, select **Scale**, **Genie**, or **Fade**, adjust speed and intensity, and use **Replay** for a full-size preview. Aelo explains when system motion is limiting the effect. You can change that behavior for Aelo, or select Legacy transitions. The viewer's reduced-motion setting still takes priority.
- Orbit Search and the command palette open the native Model, Image, Sound, Animation, Material, and Multiple Files upload tools. The mesh preview can finish loading after being closed.
- Edit Studio keeps the properties pane responsive after deselecting and reselecting an object. The wheel scrolls the properties page over editable fields, and object inventory keeps its native scrolling.
- **Cinematic Graphics** adds a **Cinematic** quality preset, **Contact depth**, and **Highlight bloom**. The lighting pass adds short-range sun and moon contact shadows, improves ambient occlusion, and uses material roughness and viewing angle to shade PBR reflections near contacts. **Aelo shadow sharpness** and **Shadow map resolution** adjust edge filtering and detail separately. The window shows the active map size.
- Equipped chat frames carry through grouped messages from the same sender.
- Equipped profile card backgrounds replace the default panel fills in every theme. Moonveil and other shop frames keep their original artwork and border proportions. Inventory item menus fade in place and dismiss immediately.

These latest changes are in the Windows and Mac source kits. Availability in an installed viewer depends on its build.

For older releases, see the [Aelo feature history](AELO_FEATURE_HISTORY.md).
