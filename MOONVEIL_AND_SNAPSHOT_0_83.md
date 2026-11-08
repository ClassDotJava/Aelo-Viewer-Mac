# Moonveil and Snapshot — 0.83

Moonveil is a premium black-and-white lunar collection, revised from the initial
blush reference to predominantly black graphite gradients and silver/white highlights. The existing themes and owned products remain.
This is source work: no viewer build, push, hosted deployment or real transaction
has been run.

## Premium presentation and matching decorations

Moonveil has its own graphite gradient surfaces, white text/icons, rounded controls,
broken silver lunar trim and orbit dock, plus a monochrome moonlit login background. It has a separately saved toolbar layout: social/inventory tools at the upper-left, photography/creator tools below, and navigation controls at the right. Other themes retain their own layout preferences.
Native windows use clean lunar geometry, keeping text gutters clear. The illustrated
profile frame is used for decorations, not stretched into native window corners.
Missing photography/creator dock icon aliases are now supplied.
It adds original click/message chimes and a separate pearl/charcoal crescent glyph
effect. Reduced motion freezes moving accents.

The collection includes banner, portrait border, profile card background, card
frame, overhead name tag, name-color effect, chat pack, text effect, decoration
bundle and premium theme. The avatar border and profile frame have real alpha
openings; the name tag has a readable charcoal/cloud surface with no additional
native backing. Profile/card artwork, fonts and individual decoration slots can
still be mixed with other owned products.

The existing shop tiers are retained: L$700 for the premium theme, L$550 for its
six-decoration bundle, and the existing corresponding individual-item prices.
These are new catalog entries, not grants of ownership. Purchase/equip checks
still come from the server. Review prices in the owner workspace before release.
The theme, chat pack and text effect are separate licenses, as with other premium
collections. A bundle's components are listed in the catalog.

Original imagegen PNGs are saved unchanged under
`source/indra/newview/skins/default/textures/aurexa/moonveil/`:
`moonveil.png`, `AvatarBorder.png`, `ProfileFrame.png`, `NameTag.png`.
Other controls and lightweight ornaments are original SVG/native geometry.
See [art prompts](MOONVEIL_ART_PROMPTS_0_83.md). The illustrative native geometry
specimen is `Premium-Previews/moonveil_native.png`, not an in-world screenshot.

## Open Snapshot and frame a scene

Use the **Snapshot** toolbar button or **World > Snapshot / Photo Studio**
(Ctrl+Shift+S). The camera button and Ctrl+K open the ordinary compact Camera
Controls. Snapshot still replaces the surrounding viewer tools with the
photography workspace and restores them when it closes.

Snapshot opens with free-camera movement **off**, with its settings visible. Choose
**Camera > Enable free camera**, or **Scenes > Frame a viewpoint · free camera**
when you want to move freely. Returning to a settings page stops free movement.
Select **Keyboard and mouse** or **Controller** in the Camera input selector.
Keyboard/mouse is the default and completely ignores connected controllers.
Old enabled-controller preferences do not opt you into the new selector.

While free camera is enabled:

| Input | Action |
| --- | --- |
| W / S | Forward / back |
| A / D | Strafe left / right |
| Mouse | Look around, without holding a button or clicking a look pad |
| Q / E | Roll left / right |
| R / F | Rise / lower |
| Arrow keys | Yaw / pitch |
| Mouse wheel | Zoom around the focus distance |
| Tab | Turn movement off and return to setup; enable framing from world focus |
| Ctrl+Shift+U | Toggle clean view |
| Enter | Capture when outside a text field |
| Esc | Leave framing, cancel picking/countdown, then exit Snapshot |

Standalone Flycam uses the same movement and mouse controls. The look-pad box is
removed. Movement and look retain separate smoothness/braking controls. Typing,
unfocused windows and modal dialogs pause camera input; cursor confinement/capture is released
on focus/capture loss, stopping free look or leaving the workspace. Free look
confines the OS pointer and recenters it even if normal UI pointer warping is off.
Mouse deltas prevent continuous turning after the mouse stops. Mouse/controller look honor the flycam Y-invert setting.

On a Windows Xbox-compatible controller, the left stick moves, right stick looks,
triggers lift/lower, bumpers roll, and Back toggles the cursor. Controller input is used only after **Controller** is explicitly selected and
free-camera movement is enabled. Switching sources discards residual movement.  Other
devices use the native joystick device/axis setup. Device support on Mac depends
on the viewer's native joystick driver; it has not been tested on physical Mac
hardware here.

In **Scenes**, name a scene, enter free-camera framing, compose the viewpoint,
press Tab, name the viewpoint and save it. Recall a saved viewpoint to refine it,
or save another angle and play the path. Manual movement pauses path playback.
Scenes remain local, region-bound and limited to the existing streaming radius;
they do not move or teleport avatars. Existing scene/bookmark data is retained.

## Transparent photos: choose exactly what stays

1. In **Export**, enable **Transparent PNG**. The keep-list starts with your avatar.
2. Add another loaded avatar from the person selector, **Pick in world**, or
   **Add current world selection**. Picking another person's worn mesh retains
   that person. Picking a normal object retains its linkset. The full scene is
   temporarily shown while picking; capture is blocked, and the keep-list is
   reapplied when picking finishes or is cancelled.
3. Use **Hide an object / attachment** to exclude something inside a retained
   avatar/linkset. HIDE entries take priority over KEEP entries.
4. Select entries in the list and remove them to change the composition. Disable
   **Keep my avatar** for object-only/other-person photos. The attachment switch
   hides attachments broadly; explicitly retained attachments can still be kept.
5. **Reset to my avatar** resets the list. Preview the actual exported image,
   then save its PNG. The checkerboard is a preview, not part of the PNG.

Sky, terrain, water, particles, name tags, the interface and HUD attachments are
omitted from transparent captures. Other world objects and avatars are excluded
unless retained. The keep-list takes precedence over local parcel isolation
while transparent mode is active. Everything is local to the photo session and
is restored on exit. A missing/empty subject list blocks capture; it never silently
falls back to a full-scene photo. Baked clothing is part of the avatar render,
not a separate selectable attachment.

Transparent capture explicitly invalidates shared spatial-group geometry and
flushes those groups before export, preventing cached full-scene batches from
surviving isolation. It retains dual linear-matte alpha recovery and color grading. Deferred rendering is required. Bloom and depth of field remain for
full-scene shots. Freeze animations when consistent hair/attachment edges matter.
**Standard snapshot / sharing tools** opens the existing sharing workflow; save
transparent PNGs using **Transparent PNG** in this workspace's capture bar.
While transparency is on, the standard full-scene sharing helper is blocked
so it cannot accidentally save the world in place of the cutout.

## How creator stores work

1. As owner, open the website's owner/staff workspace. Set the upload fee and sales
   commission, then issue a store to a creator's avatar UUID. Pause/revoke access
   there when needed. A display badge alone does not grant store permissions.
2. Sellers connect their avatar to the Decoration Shop and open **Creator Studio**.
   For paid store uploads, they add upload credit through the platform's vendor,
   review the displayed fee, upload artwork, review the draft and publish it.
   Creator uploads support banners, avatar borders, card backgrounds, card frames
   and name tags. A validated upload deducts credit once; retrying its same request is idempotent.
3. **Free personal uploads** is a separate permission you can grant to admins or
   other approved people. Those uploads are free, private to their collection and
   cannot be listed for sale or gifted. Equipped artwork remains visible to others.
4. Purchases go through platform-owned Second Life vendors. The service records
   your configured commission and the seller's remaining share for each completed
   sale. Sellers never receive the platform vendor secret.
5. Sellers can request a payout. You send it in Second Life and record the actual
   transaction ID in the owner workspace. Payouts are manual; the website does not
   automatically transfer the balance.

Both rates remain configurable. The current vendor system requires a product
vendor configured with each listing's item ID. See
[creator marketplace setup](CREATOR_MARKETPLACE_0_83.md) for the complete procedure.

## Apply and verify

Rebuild your viewer using the usual Windows or Mac workflow. The local prepared
Mac repository receives the same source, assets and manifest. Redeploy the
Decoration Shop repository's updated `catalog.json` and `previews/moonveil_*.png`
for the products to appear. Keep the existing data volume and configuration.
Provision the new product vendors through your normal owner workflow. The earlier
shop performance changes remain in the local backend repository as well.

Checks cover SDK syntax without viewer linking, the actual subject-filter and
mouse/key handlers, alpha/glyph bounds, Snapshot routes, scroll layouts, native
theme specimens, asset references, shop entitlement fixtures, source manifests
and guarded overlays. GPU alpha captures, physical controller feel, Mac hardware
and in-world purchase/equip flows still require testing after your build and
backend deployment.
