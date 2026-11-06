# Aelo 0.83: shape XML, social chat and quick nearby zoom

## Shape XML import

Open **Me > Import shape XML...**. Choose a creator XML file, review the parameter count and name, and click **Create new shape**. The new item goes into Body Parts. **Wear new shape** is a separate action; importing does not overwrite or edit your current shape.

Supported input is one `archetype`, either as the root or inside `linden_genepool`, containing `<param id="..." value="..." />` entries with native visual-parameter weights. Supported editable shape parameters are imported; skin/clothing parameters, textures and other data are ignored. Missing shape parameters use defaults. Percentage-valued XML, several archetypes, invalid/duplicate/nonfinite values, out-of-range parameters, DTDs/entities and files larger than 1 MB are rejected. No import/export of protected wearable assets is added.

The shape is initialized and uploaded once with its imported values, then created through the normal inventory wearable path. Inventory creation and wearing still require a logged-in avatar and normal server availability. Picker and inventory callbacks check the originating account and request generation.

## Conversations, friends, groups and search

The Conversations window now keeps **Chats / Friends / Groups** above its left sidebar. Friends and Groups use the viewer's existing live People model; the active message pane stays alongside it. **Find people** opens resident search (name or UUID) and starts a one-to-one message from the selected result. **Offer teleport** uses the same resident picker and native teleport-offer action, so adding someone as a friend is not required. This offers a teleport; it does not force a recipient to teleport or reveal a hidden location.

The sidebar is widened to fit the native directory, and its navigation follows expand/collapse. Existing sessions, delivery, logging, unread notifications, calls, detach/reattach behavior and native friend/group actions retain their models and callbacks. The existing color/pin controls remain available in the older Chat hub.

## Quick nearby-avatar zoom and lighting

Nearby people **Zoom In** still uses the native object focus action and its normal reachability/camera constraints. Avatar-focus transitions now cap the old distance-based animation (which could reach ten seconds) to about 0.12 seconds. Manual focus temporarily caps the extra Aelo camera smoothing rather than overwriting your saved cinematic smoothing amount. Active flycam playback is excluded. Turn **Responsive nearby avatar zoom** off in Camera motion to retain the older animation timing.

In Sky & lighting, **Instant sky / water preset switching** applies a loaded selection without the default environment transition. Turn it off for the native fast transition. Asset downloads still take their normal loading time. Existing request tickets prevent older downloads, deleted items, logout or a region-lighting reset from applying a stale selection.

## Building and checking

The user runs `BUILD_AELO.cmd` on Windows or `BUILD_MACOS.command` on Mac. No full viewer build, login, inventory creation or teleport was performed by the agent. The new source is staged by the verified overlay during that build; keep `build-work`. The camera header changes trigger the builder's existing layout-consistency rebuild.

Targeted tests exercise atomic shape validation, dense malformed parameter input, rapid/reversed preset downloads and request cancellation, instant/fast transitions, XUI navigation and setting bindings. Real cached-SDK checks use syntax-only `/Zs`; these do not generate viewer objects or link an executable. Full Windows/macOS builds and live interaction remain required.

Results: all four targeted tests passed. Seven production translation units passed cached-SDK syntax checks (`llaurexashapeimport`, `llwearablelist`, `llfloaterimcontainer`, `llaurexaworkspace`, `llagentcamera`, `llfloatercamera`, `llviewerfloaterreg`). All 3,042 source-manifest entries matched, and the read-only checkout upgrade check found zero conflicts. Existing settings and UTF-8 dialog titles were preserved; exactly two new preferences were added. No checkout staging or viewer build was performed.

After building, check:

1. Import valid native-weight shape XML; reject duplicates, NaN, percentage values, multiple archetypes and unsupported roots. Confirm the current shape is unchanged until Wear, the new item survives relog, and non-shape wearables stay unchanged. Test cancellation and account change during asynchronous requests.
2. Resize/collapse Conversations; switch Chats/Friends/Groups; start an IM and group chat; check incoming unread messages, keyboard navigation, detached windows and native directory actions. Search a non-friend and offer a teleport through the normal native dialog.
3. Use Nearby people > Zoom In at several distances with responsive zoom on/off. Check self/other avatars, camera constraints and active flycam. Rapidly change sky/water/day-cycle presets, including inventory and local files; return to shared lighting and test the instant toggle.

Before-edit files, pristine SDK hashes and the previous source manifest are saved in `ease-of-use-backup-083`. The source export includes the new UI, importer and these notes.
