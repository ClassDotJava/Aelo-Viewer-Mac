# Orbit HUD customization audit

## Adding tools

[Aelo Studio → Dock & layout](source/indra/newview/llaurexatheme.cpp#L301) opens Docks and wheel. Its [Choose tools](source/indra/newview/llaurexatheme.cpp#L363) button opens the existing Classic picker. The picker's [Add handler](source/indra/newview/llaurexatheme.cpp#L574) passes a Classic toolbar location to [LLToolBarView::addCommand](source/indra/newview/lltoolbarview.cpp#L161), which returns immediately in Orbit mode. The handler refreshes the list without reporting that the add was rejected.

[Classic drag and drop](source/indra/newview/lltoolbarview.cpp#L919) targets an `LLToolBar` and persists through the Classic save path. Orbit clears those toolbar buttons when enabled. [Orbit's fixed action and context arrays](source/indra/newview/llrptopbar.cpp#L78) supply the visible buttons. [Saved Classic commands](source/indra/newview/lltoolbarview.cpp#L483) are flattened into a read-only list that [All tools](source/indra/newview/llrptopbar.cpp#L414) uses for discovery. Their original dock and rank are lost during that read. The command list exists and is searchable. Orbit lacks a placement model, drop targets, and a write path from the picker to its own controls.

## Dock and layout resizing

The [Dock size control](source/indra/newview/skins/default/xui/en/floater_aurexa_dock.xml#L5) writes `AurexaDockSize`, which the [Classic toolbar](source/indra/newview/lltoolbarview.cpp#L848) uses. [Orbit layout](source/indra/newview/llrptopbar.cpp#L999) computes different rectangles. Its action bar uses a [40 logical-pixel cap](source/indra/newview/llrphudlayout.h#L33), with rail and context sizes set directly in the layout pass. Orbit has mouse capture for [dragging Fast Travel slots](source/indra/newview/llrptopbar.cpp#L1531). There are no Orbit resize handles, hit rectangles, or saved dimensions feeding the layout.

Both [Docks and wheel](source/indra/newview/skins/default/xui/en/floater_aurexa_dock.xml#L2) and [Your tools](source/indra/newview/skins/default/xui/en/floater_aurexa_toolbar_tools.xml#L2) declare fixed sizes and lack authored minimum dimensions. The shared [floater resize fallback](source/indra/llui/llfloater.cpp#L858) can add handles, but it sets the minimum to the original size in this case. Most controls are positioned from the upper-left corner, so resizing the outside does little to reflow the lists. This explains why a visible window handle can stop at the opening size even though the global resize fallback is active.

## Sharpness

Orbit [loads PNG overlays](source/indra/newview/llrptopbar.cpp#L392), then `LLButton` [fits and draws each overlay](source/indra/llui/llbutton.cpp#L1112). The checked Move, View, Build, and Snapshot glyphs are 256×256. The Pose Studio action uses an 18×18 avatar fallback. The assets are therefore mixed quality, and none of these paths chooses a glyph raster for the actual output size.

The [HUD rings](source/indra/newview/llrptopbar.cpp#L120) and [rounded frames](source/indra/llui/llaurexacomponents.h#L16) use fixed segment counts and GL geometry. The layout uses logical rectangles and the frame inset is one logical pixel. A fractional UI scale can place those edges between device pixels. The shape path lacks device-space snapping and explicit analytic edge coverage.

The normal [UI pass](source/indra/newview/llviewerdisplay.cpp#L1502) follows scene post-processing. The viewer also [combines system DPI and UI scale](source/indra/newview/llviewerwindow.cpp#L6401) and refreshes its font setup when that value changes. Neither the draw order nor an absence of DPI awareness explains the source findings. There is a separate defect in the optional `RenderUIBuffer` path. [The pipeline divides the scene dimensions](build-work/viewer/indra/newview/pipeline.cpp#L873) and uses those reduced dimensions for the UI target, which is [then drawn across the window](source/indra/newview/llviewerdisplay.cpp#L1781). The shipped setting defaults off. The buffer explains blur when both options are enabled, while the mixed icon assets and edge geometry affect Orbit in the normal draw path too.

This is a source audit with asset dimensions checked from the PNGs. The size of the visual improvement and the cost of the new draw path need screenshots and frame timings in the viewer.

## Theme and inventory integration

[Orbit's action and context buttons](source/indra/newview/llrptopbar.cpp#L1624) share the same rounded geometry and icon choices across themes. The [shared surface](source/indra/llui/llaurexaglass.h#L181) changes its colors and tint. [Native window buttons](source/indra/llui/llbutton.cpp#L1020) also have a separate premium artwork branch. A shared Button Style has to cover both paths to make a change in silhouette and motion apply across docks and floaters.

[Vault cards](source/indra/newview/llfloateraurexarpinventory.cpp#L339), [classic tree rows](build-work/viewer/indra/llui/llfolderviewitem.cpp#L739), [classic gallery tiles](build-work/viewer/indra/newview/llinventorygallery.cpp#L3033), and [Outfit Gallery tiles](build-work/viewer/indra/newview/lloutfitgallery.cpp#L1131) have different activation paths. The classic row drops modifiers when calling `openItem()`. The gallery has its own bridge action. The existing [Inventory Settings floater](source/indra/newview/skins/default/xui/en/floater_inventory_settings.xml#L7) sets folder navigation behavior. It does not define an item action preference. The inspected source registers an Outfit Gallery and My Outfits, with no screen registered under the exact names Outfit Studio or Lookbook.

The [wardrobe gate](source/indra/newview/llappearancemgr.cpp#L1472) already guards native wear operations. The router should use native wear, attach, preview, and rez paths, including normal permission and parcel checks. The [native rez path](build-work/viewer/indra/newview/lltooldraganddrop.cpp#L1874) removes a no-copy object from inventory when it rezzes it. This needs a product decision because the requested double-click behavior also says to leave inventory in place. The viewer must preserve Second Life's permissions and native use limits. [Second Life Third Party Viewer Policy, section 2](https://secondlife.com/corporate/third-party-viewers#prohibited-features-and-functionality)

## Implementation order and files

Paths below are relative to the viewer's `indra/` directory. Existing upstream files found only in the prepared checkout will be included in the delivered source overlay if changed.

| Phase | Files to touch | Integration |
|---|---|---|
| 1. Sharpness | `newview/llrptopbar.cpp`, `newview/llviewerdisplay.cpp`, `newview/pipeline.cpp`, `llui/llaurexacomponents.h`, and UI shader resources if the coverage shader needs registration | Give the UI buffer framebuffer dimensions. Rasterize original vector glyphs by device-pixel size. Snap rect edges and hairlines at the final transform. Cache by glyph, style and physical size. Use analytic coverage for rings and arcs, with the existing DPI-aware font cache for text. |
| 2. Tool placement | `newview/llrptopbar.cpp/.h`, `newview/llrphudlayout.h`, `newview/lltoolbarview.cpp/.h`, `newview/llaurexatheme.cpp/.h`, `newview/skins/default/xui/en/floater_aurexa_toolbar_tools.xml`, and `newview/app_settings/settings_per_account.xml` | Route Orbit customization to a per-account layout profile. Read Classic locations for first-time migration. Use one ordered placement for each command and one mutation path for drop, Add to, reorder, remove, reset, and undo. Derive overflow from each dock's capacity. |
| 3. Resizers | `newview/llrphudlayout.h`, `newview/llrptopbar.cpp`, `newview/llaurexatheme.cpp/.h`, `newview/skins/default/xui/en/floater_aurexa_dock.xml`, and existing floater, layout-stack, and tab control integration points | Use the same geometry for drawing and hit testing. Capture input during drag, snap sizes, and reflow through the same solver. Restore dimensions by profile, display and scale. Use the native splitter and tab facilities wherever their semantics fit. |
| 4–5. Button Style and families | `newview/llaurexathemepalette.cpp/.h`, `newview/app_settings/aurexa_theme_manifests.json`, `llui/llaurexaglass.h`, `llui/llaurexacomponents.h`, `llui/llbutton.cpp`, `newview/llrptopbar.cpp`, and Preferences XUI | Share a component for shape, frame, fill, icon, states, label, badge and tooltip. Add Arcane, Holo, Soft Orb, Carbon, and Paper/Ink. Resolve the active theme with an optional family override and use the same renderer for the Preferences gallery. |
| 6. Inventory actions | `newview/llfloateraurexarpinventory.cpp/.h`, `newview/llinventorybridge.cpp`, `newview/llinventorygallery.cpp`, `newview/lloutfitgallery.cpp`, the `llui/llfolderviewitem.cpp` double-click hook, `newview/skins/default/xui/en/floater_preferences.xml`, Inventory preferences XUI, and per-account settings | Resolve item type and modifiers before invoking the native action. Check selection and permissions once per activation, preserve folder navigation, and keep the Wear undo scoped to the completed wardrobe change. Show the effective action in the tooltip and context menu. |
| 7. Verification and delivery | `tests/test_orbit_083.py`, focused render and inventory checks, and `source-lock.json` | Keep the new behavior behind flags and package the overlay for the regular incremental build. |

Everyday, Photo, Build, and RP will be selectable in Customize HUD. Persistent layout and action settings should load on account change and write off the draw path. A layout edit, viewport or DPI change, or visibility change should invalidate only the affected geometry. Hover animation can update render state without rebuilding layout. Ctrl+Z and Ctrl+Y should follow focus so editing a HUD profile does not consume a text field's undo or an inventory action's undo.

## Test checklist

- Capture identical HUD scenes at 1080p, 1440p, and 4K using 100%, 125%, 150%, 175%, and 200% UI scale. Compare edge transitions with the vector reference. Repeat with the world at native and reduced resolution and the UI buffer toggled. Move the window between displays with different DPI.
- Use both fresh and upgraded accounts. Add, move, reorder, group, unpin, remove, reset, undo, and redo tools in every dock. Fill a dock and verify overflow. Relog, switch profiles, and switch between Orbit and Classic live.
- Resize with fast drags, keyboard arrows, double-click reset, a drag outside the window, and a scale change during the drag. Check tab resizing and order with more than ten tabs. Verify each occupied region stays inside the viewport and the intended layout returns on the same monitor.
- Compare normal, hover, pressed, active, focus, and disabled states for all five families and their palette mixes. Include light and dark themes, reduced motion, and live changes in both HUD and window buttons.
- Exercise every inventory type and supported action on the same items across Vault, classic tree, gallery, and outfits. Verify Shift, preview, landmark confirmation, no-copy and occupied attachment cases, the Closet lock, multi-select confirmation, and undo after the wardrobe changes. Compare frame time with the same scene and UI before and after.

## Implementation and controls

- **Customize HUD** opens from **All tools** on the action bar or **Aelo Studio → Dock & layout**. Choose a profile and a destination. Search tools on the left and see their placement beside the name. The right list shows the saved order and overflow. Drag to the viewer rails or action bar to see the insertion marker. Add, Move, Remove, Up, and Down offer the same placement changes without dragging.
- **Resize Orbit** while Customize HUD is open. Drag the small handles at the inside of the rails and above the action bar. The size readout updates in four-pixel steps. Double-click the handle to restore its default, or set the size with the keyboard in the editor. Profile, size, and order are stored in per-account settings. Space is recalculated on resize and overflow is accessible through All tools.
- **Button Style** in Aelo Studio switches the family while keeping the active palette. The preview row shows standard, selected, and disabled controls. Hover, press, or focus a preview to see those states. Default follows the theme.
- **Preferences → Inventory** sets the common Wear/Add behavior and individual type overrides. Shift swaps Wear and Add. Alt opens an item preview or browses an outfit. Landmark teleport prompts before proceeding. Wear and Add use the native appearance manager, including the Closet lock and its body-part handling.

```text
Customize HUD
[Everyday ▾]                         [Action bar ▾]
[Search available tools]              Your order
 Pose Studio ✓ Action bar             1  Snapshot
 Graphics    ✓ Right rail            2  Pose Studio
 Watch Together                      3  Build · Overflow
[Add here →]                         [Remove] [Up] [Down]
 Tool size [40 ↑↓]   [Undo] [Redo]   [Reset dock] [Reset layout]
                         ─── 40 px ───
                     [Photo] │ [Build] […]
                              insertion marker
```

```text
Aelo Studio                           Preferences / Inventory
Theme  [Contact Sheet]                [✓] Customize double-click actions
Style  [Theme default ▾]              [ ] Add clothing and attachments
Palette [Theme colors ▾]              Shift switches Wear and Add
[Standard] [Selected] [Disabled]     Clothing [Default ▾]  Objects [Default ▾]
                                       Outfits [Default ▾]  Landmarks [Default ▾]
```

## Button Style manifest

Each theme can declare `button_style.family`, `button_style.shape`, and `button_style.detail`. Families define the edge, fill, hover, and press treatment. Shapes describe the outer contour. The detail index selects a small vector ornament. Missing style data defaults to a beveled Carbon surface. Premium manifests enable a family-specific moving accent. The existing reduced-motion setting freezes that accent.

| Family | Default silhouette | Frame and states |
|---|---|---|
| Arcane | Shield | Layered metal edge and inlay with a brighter active frame |
| Holo | Angled blade | Thin edge traces with a translucent center and luminous focus |
| Soft Orb | Capsule | Rounded highlight and soft animated edge lights |
| Carbon | Beveled rectangle | Matte face with short recessed edge marks |
| Paper / Ink | Offset stamp | Flat print surface with a displaced shadow and a press-in motion |

Orbit uses the framebuffer UI pass and the existing DPI-aware font renderer. The new primitives use reusable unit-circle samples, device-pixel snapping, and alpha coverage at the contour. Named Orbit glyphs are original vector paths. Tools with existing texture icons continue to use those assets. Decoration Shop atlas sampling stays within the current tile.

**Runtime verification pending.** Use the checklist above after an incremental build. Per-monitor layout storage, tab-strip resizing, arbitrary custom tool actions, click-to-rez, and wear undo are outside this implementation pass.
