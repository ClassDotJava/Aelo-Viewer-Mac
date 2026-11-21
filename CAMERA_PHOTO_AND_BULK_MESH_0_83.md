> Updated camera behavior: Snapshot opens with free movement off. Enable free camera explicitly; choose Keyboard and mouse (default) or Controller. See [current controls and transparent export](MOONVEIL_AND_SNAPSHOT_0_83.md).

# Camera, Photo Studio and bulk mesh uploads — 0.83

This source update integrates Photo Studio into the Snapshot workspace, adds a native bulk mesh queue, and repairs crowded viewer controls. The Windows kit and Mac source repository contain the same implementation. No viewer binary or installer was built during this update.

## Camera Mode

Open the **Snapshot** toolbar button, **World > Snapshot / Photo Studio** (Ctrl+Shift+S), or Creator's photography tools. Compact **Camera Controls** remain on the camera button and Ctrl+K. This enters a full-viewer photography workspace: the world fills the viewer, the normal menu/location bars, toolbars, chat console and unrelated windows are hidden, and a camera tool rail, top mode bar and capture bar replace them. The settings drawer starts closed to leave the scene clear.

The tool rail opens seven scrollable pages in the right-hand settings drawer:

- **Camera:** lens, roll, focus distance, avatar/object focus, optional following, held orbit/zoom buttons, and controller setup.
- **Pose:** start a local pose on your avatar, select a joint, change rotation, undo/reset, or open the full Pose Studio. Camera motion remains available while posing. Locally freeze avatar animation when framing.
- **Frame:** aspect presets, custom dimensions, opacity, thirds/center/diagonal/frame guides, and control of attached HUD visibility while framing. Transparent subject selection is available in Export: your avatar is kept by default; add people or object linksets to the keep-list, hide individual attachments, or remove list entries. Attachments and linked parts follow their subject unless explicitly hidden.
- **Light:** instant personal day/sunset/night presets, shared environment, exposure, and the full environment editor.
- **Effects:** palette strength, color adjustments, grain, vignette, lens effects, comparison, and advanced graphics controls. Effects can be combined.
- **Scenes:** named sequences, camera viewpoints, durations, holds, easing, tracking and scene import/export. Saved viewpoints can include a local pose; recalling that pose is optional. **Previous camera bookmarks** exits Camera Mode and opens your existing Creator bookmark controls without converting or deleting saved data.
- **Export:** PNG preview, a checkerboard for transparency, custom dimensions from 256 to 4096 pixels per side, and a capture countdown. Guides, interface and name tags are omitted from exported images.

Use **Controls** or a rail button to open the settings drawer, and **Hide** to close it. **Clean view** hides the camera chrome, leaving a small Show controls/Exit strip; Ctrl+Shift+U toggles this local clean view. **Free camera** or **Scenes > Frame a viewpoint** starts WASD/mouse-look, Q/E roll and R/F lift. Tab releases the cursor and returns to setup; in clean view with a free cursor it restores controls. The the scroll wheel zooms around the focus point, and Enter captures outside a text field. Escape leaves framing, cancels picking/countdown, or exits the workspace. Native modal dialogs retain their own keyboard handling.

Exit restores the previous windows' visibility, positions and minimized states, normal UI holders, toolset, keyboard focus and attached HUD visibility. Windows that were closed stay closed. The mode hides existing floaters without saving a hidden state into their normal visibility preferences. Unrelated windows opened by shortcuts are suppressed during the session; advanced posing, lighting, graphics and controller tools explicitly opened from the studio remain available, including their dependent dialogs. Native progress and modal layers remain available above the camera workspace. On narrow windows, opening the drawer hides the rail to avoid overlap; Controls remains available in the top bar.

The original look and personal environment are restored unless **Keep look on exit** is checked; guides, name visibility and isolation are always restored. Camera Mode stops its own local pose session while preserving a pose session that was already active. **Camera > Compact camera** leaves the workspace before opening the previous native controls. The same restoration runs if the account, region or free-camera state changes.

Transparent PNG capture uses two linear floating-point subject renders to recover soft alpha, then applies color grading to straight RGB before restoring alpha. This avoids the previous distance/depth background removal and dark color fringes. Native depth of field and bloom are available for full-scene shots; they are omitted from transparent PNGs. Animated subjects can move between the two renders: use the freeze control for consistent hair and attachment edges. Transparent capture requires the deferred renderer.

## Bulk mesh upload

Open **Me > Bulk mesh upload** or **Creator > Upload Preflight > Bulk mesh**.

1. Add up to 50 Collada `.dae` files (64 MB each, 256 MB combined). Switch between **Grid** and **List** to review and select files.
2. The **Upload settings** sidebar holds the texture, rigging, joint, scale, and destination controls. **Apply to checked files** updates those files and invalidates their previous quotes.
3. **Prepare / quote** validates and quotes the checked files. **Review…** opens the per-file LOD, physics, material, and rigging controls. Calculate its fee, then choose **Add to batch**.
4. Choose **Upload selected** or **Upload all** and confirm the combined L$ total. **Skip errors and upload the rest** omits files with preflight failures or uncertain prior receipts. Each submitted file needs a valid quote and is sent sequentially.
5. Pause/cancel waits for a submitted upload's server response before stopping the remaining queue. Successful rows stay complete. A failed response is treated as an uncertain outcome and never retries automatically. Check inventory and transaction history before explicitly allowing a fresh preparation of that row.

Quotes expire five minutes after the server response, including time spent in manual review. Changed files, account/session/region changes, expired quotes and changed settings require preparation and confirmation again. Batch confirmation is limited to L$1,000,000. Native simulator permissions, mesh validation and fees still apply; this feature does not bypass them.

The queue is kept for the current viewer session and is not a persistent transaction ledger. Retain your server transaction history when investigating uncertain results.

## Layout repairs and verification

Camera/Photo Studio, controller settings and Experience content now scroll at smaller sizes. Everyday motion and Sparkles controls have separate rows. Shared text clipping and bounded checkbox labels prevent long labels from drawing or receiving clicks over adjacent controls; clipped checkbox labels retain their full text as a tooltip.

Verification covers SDK syntax without compiling/linking viewer objects, standalone matte/crop/authorization/callback/layout harnesses, all 34 custom floater layouts, shared-header rebuild guards, Mac source validation and packaging fixtures. The actual viewer, GPU captures, controller interaction and paid mesh uploads still require testing in your own Windows and Mac builds.

Use your usual build scripts when ready. The shared class layouts changed, so the Windows build guard will require a clean recompilation once while keeping downloaded dependencies. The Mac source fingerprint also changes. No GitHub build was started and no repository was pushed by this update.

See [Moonveil and Snapshot update](MOONVEIL_AND_SNAPSHOT_0_83.md) for the current free-camera bindings, keep-list workflow, matching premium collection and creator-store explanation.
