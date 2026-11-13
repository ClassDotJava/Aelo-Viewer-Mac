# Aelo HUD layout audit

Source inspection of the Orbit-enabled viewer, before the managed layout is implemented. The pasted brief describes a screenshot. No new screenshot was present with this request, so the ambiguous icons below remain unidentified.

## Current ownership and drawing order

| HUD element | Owner, position, and layer | What can collide |
|---|---|---|
| Left rail, portrait, and grid-shaped Menu glyph | `llrptopbar.cpp` places Orbit controls from viewport width and height. The portrait and grid glyph belong to the same Orbit panel. Orbit sits at the back of `main_view`. `LLToolBarView` independently mounts the native left dock through `panel_toolbar_view.xml` and per-theme toolbar lists. | Orbit and the left dock can claim the same vertical band. Profile and People also have entry points in more than one surface. The grid glyph matches Orbit’s Menu artwork. Photo Studio’s separate guides control is another possible interpretation of “grid.” |
| Right rail and bottom action bar | `lltoolbarview.cpp` loads command sets into XUI layout stacks. `lltoolbar.cpp` handles fitting, theme offsets, magnification, slide, and caret reveal. Orbit independently places its gauge stack and a temporary Fast Travel arc. | The stacks handle their own children but have no shared rectangles for Orbit, the Walk pad, or adjacent floaters. Independent bottom-center placement can put Fast Travel over the existing action dock. |
| Compass dome and top notch | `Orbit::layout` anchors the dome to viewport top center. Its compact chevron uses the same location click handler. The expansion policy follows hover, arrival, and idle state. | Neither the dome nor the RP object-picker banner reserves top-center space for the other. The chevron’s action reads as a location action even when its shape suggests expand. |
| Notifications and performance | `Orbit::snapshot` counts IMs and notifications and feeds one bell badge. `LLChicletBar` is separately mounted in the toolbar container with a native notification well whose XUI also caps at 99. Orbit suppresses status and mini-location containers, while the chiclet well stays independently visible. Orbit is drawn behind the toolbar layer. | Two active counters explain how both can display `99+`. Orbit positions the badge on the outer rim. The folded ring centers at `width − 31`, with a 42px ring and a 26px badge centered one pixel inside the ring’s right edge. That puts the badge’s outer edge at `width + 2` logical pixels. The performance ring uses the same right-edge column as the native tools without reserving space. The standard toolbar also has a separate Performance command. |
| Walk pad | `LLFloaterMove`, registered as `moveview`, uses a specified XUI rectangle of 133×110, a persisted rectangle and visibility, and `can_dock="false"`. It is in the floater layer. | Its rectangle is assigned, but no dock or zone owns it. Restoring an old rectangle can place it on top of an action bar or rail at a different resolution. |
| Sticker or launcher icon | The audited source exposes Sticker Studio from the profile and shop via `AurexaStickers::open`. Orbit’s Menu is an independent grid glyph. | A separate global sticker launcher could not be identified in the source paths reviewed. The managed layout would expose Sticker Studio via its profile or shop action and route a verified global launcher into overflow. |
| Bottom-right info chip | The RP object picker draws an above-UI cursor-relative tooltip with viewport clamping. Orbit draws summary toasts in its panel at right/bottom offsets. Visibility isolation draws a separate fixed top-center notice before the root UI. | These surfaces clamp to the viewport or use fixed offsets without avoiding registered controls. The exact bottom-right chip requires a screenshot to identify. |
| Native toasts and chat previews | `LLScreenChannel` and notification handlers own timed and actionable toasts. Nearby chat has its own notification path. Orbit additionally draws its right-edge notification summaries. | Native and Orbit presentations can both respond to the same event. The toast channels and Orbit have independent bounds. The managed layout should retain the native actions and present each event once. |
| Nametags and object hover text | `llvoavatar.cpp` assembles visible name, role and other text. `LLHUDNameTag` projects tags into the world-view rectangle and draws decorated content, portraits and badges. It sorts by distance, assigns detail based on screen coverage and runs ten pairwise overlap iterations. `LLHUDText` handles object hover text separately. | The nudge is best effort. It skips the overlap pass when camera velocity is above its stability threshold. The nudge uses the world rectangle, with no reserved UI or projected face rectangles. Object hover text is outside the nametag collision set. More tag detail increases the footprint. |
| Floaters and Photo Studio | `LLFloaterView` manages saved rectangles and floater snapping. `LLFloaterAeloPhotoStudio` also has its own workspace layout and hides other views in a session. | Existing floater snapping understands viewer and floater boundaries but lacks an Orbit exclusion map. Photo Studio can change UI visibility independently of the HUD. |
| RP needs, zone indicators and visual effects | `LLFloaterAurexaRPHUD` restores or clamps its own normalized position. `llviewerwindow.cpp` separately draws photo guides, the RP vignette, and world-space zone indicators before the root UI. | The movable needs panel needs a reserved rectangle. World-space marks and full-screen effects need the same mode policy, while their drawing retains world projection or viewport coordinates. |

Primary sources in the tree include `source/indra/newview/llrptopbar.cpp`, `source/indra/newview/llviewerwindow.cpp`, `source/indra/newview/lltoolbarview.cpp`, `source/indra/llui/lltoolbar.cpp`, `source/indra/newview/llhudnametag.cpp`, and the resolved `llmoveview.cpp`, `llscreenchannel.cpp`, and `panel_chiclet_bar.xml` in the prepared viewer checkout.

## Proposed primary dock map

| Primary location | Actions |
|---|---|
| Left rail | Chat, People, Voice, Inventory, Outfits, Marketplace, Settings |
| Right context rail | Everyday: Move, View / Camera controls, Map, Search. Photographer: Render settings, Capture. Build: selection and edit tools. Roleplay: RP HUD, zones, interactions. Poser: pose editing controls. Watch Together: playback, room, queue. |
| Bottom action bar | Photo Studio, Flycam, Environment, Build, Pose Studio. A context rail links to one of these launchers if the feature is already pinned here. |
| Top left | My Profile and availability |
| Top center | Location, compass, and navigation history. The notch explicitly expands and collapses the compass. |
| Top right | One stats cluster with Performance, L$, SLT, and one notifications badge |
| Bottom left | Walk pad when open, then the native toast/chat queue in a reserved sub-slot |
| Bottom right | Persistent status or instructions. Short-lived tooltips use cursor-aware placement. |
| Overflow or existing menu route | Fast Travel, Places, Mini-map, Voice settings, Themes, Sticker Studio, remaining commands. Watch Together gets one launcher here and contextual playback controls in its mode. |

Confirmed repeated entry points are People, Inventory, Map, and Search in Orbit and the theme toolbars. The default toolbar has Performance as well as Orbit’s performance gauge, and My Profile is available in both. Orbit Home teleports home while Aelo Home opens a dashboard. World Map, Mini-map, Places and Destinations are distinct actions. Push-to-talk and Voice settings are distinct actions. Keep them reachable through one family entry without merging their behavior. Decoration Shop and Second Life Marketplace also stay separate.

## Layout contract

`RPHudLayout` owns a registry of stable IDs with preferred zone, priority, expanded and compact minimum/maximum bounds, optional overflow action, and a visibility predicate based on a cached mode. It returns assigned rectangles and presentation states. Existing owners retain input and behavior, using the assigned rectangle for both hit testing and rendering. Include visual overhang, shadows and animation bounds in the reservation. Toolbars consume their allocated frames without independently sliding out of them.

The solver uses one logical-pixel coordinate system. Safe bounds start with the actual client area and intersect any platform-provided insets that apply to that window. Recompute on changes in client metrics, effective DPI/scale, monitor, fullscreen, visibility, mode, preferred size or saved layout. Detect crossings between zones with a final rectangle check. Use stable priorities and IDs to make placement repeatable. Collapse labels, then move secondary commands to an already reserved overflow slot. If a tool cannot fit compactly, offer an edge tab or an overflow route. Keep confirmation dialogs and editor previews subject to the modal-placement decision below.

Reserve the three top anchors first. Arrange left and right rails in the remaining vertical bands. Arrange bottom-left, bottom-center, and bottom-right as bounded row or wrap lanes. Reserve the center for the scene, with timed titles and existing modal behavior as explicit exceptions once approved. World-projected tags use the manager’s latest exclusion rectangles. Moving the camera updates the tag projection with bounded scratch space. It does not rerun the static HUD layout solver.

Use one notification presentation and retain the native action and history handlers. Cap the visible count at 99+ and preserve the full count in the tray. Count by source or event ID to avoid counting an IM once in the IM feed and again as a toast. DND suppresses presentation while keeping unread items and history available.

For names, preserve the existing avatar eligibility, privacy, and block checks. Choose detail from distance, selection, hover, and the current layout’s override. Cap fully detailed tags at five and reserve projected face bounds. Try a short vertical offset and leader line, then fall back to a compact name or suppress a low-priority tag when space is exhausted. Treat object hover text dimming as a separate local presentation option.

Viewer chrome participates in managed placement. Worn HUD attachments retain their attachment transforms and continue through the viewer’s existing render and visibility paths. [Second Life Third-Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers)

Use active-theme surfaces, text, focus, and status tokens. Reuse the existing original Orbit vector glyphs where appropriate. Draw new icons in 24-unit vector coordinates with 16/20/24 logical-pixel glyph sizes. If a frame requires a texture, use a 128×128 original nine-slice with 16-pixel fixed margins. Keep glow and focus extents inside the reserved bounds.

## Layout persistence

Store a versioned per-account profile document. Example shape:

```json
{
  "schema": 1,
  "preset": "Standard",
  "profiles": {
    "Everyday": {
      "tools": [
        {"id": "chat", "zone": "left", "order": 0, "pinned": true}
      ],
      "floaters": [
        {"id": "moveview", "zone": "bottom-left", "offset": 0.0}
      ],
      "idle": {"left": "glyphs", "right": "dim"},
      "tags": "Standard"
    }
  }
}
```

Use logical zone-relative offsets, with bounded values and known tool IDs. Export and import only layout settings. Preview imported changes before committing. Undo and redo operate on the layout draft while Edit HUD owns focus. Preserve the original toolbar and floater settings for Classic layout. Provide the Standard, Minimal, Creator, Photographer, and Roleplay presets across Everyday, Photo, Build, and RP profiles.

## Planned implementation files

| Phase | Expected file changes |
|---|---|
| Registry, safe bounds, collision policy and integration | New `llrphudlayout.h/.cpp`, `llrphudlayoutpolicy.h`, and `tests/test_hud_layout_083.py`. Wire them through `llviewerwindow.cpp/.h`, `CMakeLists.txt`, `app_settings/settings.xml`, `settings_per_account.xml`, and `source-lock.json`. |
| Orbit, dock migration, and context | `llrptopbar.cpp/.h`, `lltoolbarview.cpp/.h`, `llui/lltoolbar.cpp/.h`, `panel_toolbar_view.xml`, and `commands.xml`. Keep old theme toolbar files as the Classic input. |
| Stats, Walk, floaters, and toasts | `llchicletbar.cpp/.h`, `llscreenchannel.cpp/.h`, `llchannelmanager.cpp`, `llmoveview.cpp/.h`, `llui/llfloater.cpp/.h`, `floater_moveview.xml`, and the nearby-chat notification handler. |
| RP, Photo, names, and hover text | `llaelophotostudio.cpp`, `llfloateraurexarp.cpp`, `llaurexarpobjectpicker.cpp`, `llaurexavisibility.cpp`, `llvoavatar.cpp`, `llhudnametag.cpp/.h`, and `llhudtext.cpp/.h`. |
| Editor, presets and polish | New `llfloaterrphudlayout.cpp/.h`, `floater_rp_hud_layout.xml`, and a preset data file. Register via `llviewerfloaterreg.cpp` and expose through `menu_viewer.xml`. Update the build overlay for touched upstream files. |

## Acceptance checks

- Automated bounds, uniqueness and overlap checks across every preset at 1080p, 1440p and 4K, UI scales 100–200%, and representative narrow windows. Exercise extreme label widths and overflow with the layout checker.
- Live Windows and macOS checks for windowed/fullscreen transitions, resizing, taskbar/work-area behavior, and a 4K-to-1080p monitor move.
- Test 0, 99, 100 and simultaneous IM/group/shop items. Check one badge, no duplicate toasts, correct actions, and retained history in DND.
- Test a crowd of 30+ avatars, moving camera, stacked labels, projected faces, owned name-tag decorations, blocked residents, object hover text, and the detailed-tag cap.
- Check each context transition, Photo Mode clean capture, mouselook, focus/idle modes, reduced motion, and restoration on exit.
- Check that all previous commands and shortcuts remain reachable, including editable inventory fields, modals, Classic layout, F8 and Fast Travel.
- Drag and snap tools and Walk, undo and redo, reset a single profile, export/import valid files, reject malformed or out-of-range data, and switch profiles at different resolutions.
- Measure frame time and allocation behavior in the same world scene, with the HUD idle, changing modes, moving camera in a crowd, and displaying toasts.

This audit describes source behavior and proposed acceptance checks. Native layout and performance have not been tested at these resolutions.
