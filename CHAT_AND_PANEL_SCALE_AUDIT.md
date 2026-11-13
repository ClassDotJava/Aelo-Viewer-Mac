# Aelo window scaling and local chat audit

Source audit and implementation plan. Managed HUD placement from the preceding layout audit is a dependency for zone snapping.

The resize pass covers every viewer GUI that opens as a window, including default Inventory, Wardrobe & Vault, and secondary windows, previews, settings, and dialogs. Every window gets native corner and edge drag-resizing, an independent UI scale for its content, and support for the shared panel scale. Roll out narrow layouts window by window so search, lists, editors, and primary actions stay usable when the frame gets smaller.

## Resize implementation status

| Window | Smallest size in this pass |
|---|---|
| Default Inventory | 460×420, with Quick Locations in a menu and the existing folder and Received Items views |
| Wardrobe & Vault | 740×624, with reflowed breadcrumbs and room for review and Tidy actions |
| Aelo Nearby Chat | 380×360, with the composer, chat controls and timeline reflowed |
| Your People | 460×470 |
| Decoration Shop | 650×460, with a resizable web viewport and scrolling native shop |

The shared floater code honors explicitly authored minimum dimensions for fixed tool windows that already receive Aelo resize handles. Windows with no smaller layout limit retain their current minimum. The remaining window-specific compact layouts, independent content scaling, and runtime verification across themes and resolutions are pending.

## Why the windows feel large

| Window | Default and minimum logical sizes before this pass | Root cause |
|---|---|---|
| Wardrobe & Vault | 1180×750 default, 920×630 minimum | The XUI floor reserves a three-pane layout. The folder rail starts at 192 and clamps to 168–226. The details drawer removes more width from the grid. The grid already recomputes column count, while card size, type, and spacing use separate controls. The existing density control changes the gap. |
| Aelo Nearby Chat | 620×610 default, 500×420 minimum | The XUI keeps wide search, font and range controls plus a fixed composer and footer. The timeline has a 180px content floor. Standard message rows reserve 76px of body width, at least 20px of body height, and fixed 24px row and header allowances. Its font menu changes the body font alone. |
| Default Inventory | 1120×760 default, 900×620 minimum | The `inventory` and `aurexa_inventory` registrations both use `floater_aurexa_inventory.xml`. Native drag-resizing is enabled. The XML floor, fixed 184px Quick Locations rail, 220px content inset, and tall intro and footer keep the layout wide. The embedded folder panel needs its own controls checked at narrow sizes. |

The viewer multiplies the global UI preference by the operating system’s UI size, then applies pixel aspect. At an effective 150% scale, Vault's default would occupy 1770×1125 physical pixels and its minimum 1380×945. Nearby would default to 930×915. Resolution alone does not inflate windows. All three floaters save a rectangle. None stores independent scale, density and a monitor-aware restore record together.

Sources include the three floater XUI definitions, `llviewerfloaterreg.cpp`, `llfloateraurexarpinventory.cpp`, `llaurexaconversation.cpp`, `llaurexaworkspace.cpp` and `llviewerwindow.cpp` under `source/indra/newview`, plus the native resize handles and constraints in `source/indra/llui/llfloater.cpp`.

## Quality findings

- Conversation surface, legacy chat bubble and name surface are 128×128 PNGs with nine-slice boundaries. Preserve sharp assets, upgrade visible soft edges to 2× or 4× where warranted, and keep Orbit’s existing procedural vector artwork.
- Nearby mixes XUI SansSerif sizes with fixed row heights. Its body uses the user’s font choice, while the sender and timestamps use their own smaller font. Vault combines XUI typography with manually positioned text and icons.
- Nearby already uses theme text tokens. The fallback for own messages has a literal blue tint. Move that tint into the theme and measure contrast against the rendered composite.
- Transparent chat can use a theme-selected text shadow or outline. Any world background can still erase contrast. An optional readability scrim makes that tradeoff controllable.
- The previous HUD audit traced the duplicate 99+ counters and the folded badge’s overhang. Consolidate their placement before taking polish screenshots.

## Current Enter and bubble paths

1. `LLViewerWindow` defers ordinary Enter to the Unicode event so typing finishes before submission. `LLViewerInput` binds Enter to `start_chat`, which opens or focuses the native `nearby_chat` floater. The letter-key setting is a separate path. Keypad Divide already has a gesture-entry binding.
2. Aelo Nearby is a different floater, `aurexa_nearby`. Its `LLChatEntry` calls the native `sendChatText` parser for channels, gestures, chat type triggers and send animation. Both chat editors use **Shift+Enter to whisper** and **Ctrl+Enter to shout**. **Ctrl+0** is also a global Zoom In shortcut in the menu XML.
3. `process_chat_from_simulator` checks sender and owner muting, receives typing start and stop, and forwards eligible live avatar lines into `LLVOAvatar::addChat`. It gates native speech bubbles on mute and DND. `UseChatBubbles` makes the avatar's existing nametag render speech and typing. The native per-speaker limit is 12 utterances and an aggregate text-length cap. There is no proposed eight-speaker crowd cap in that path.
4. History reaches Aelo Nearby through a separate native archive path. Subscribe to the accepted live event once and suppress the legacy speech drawing for that line while the new flag is active. Test that an accepted local echo produces one own-message bubble. Typing expires on stop, speech or a bounded timeout.

## Proposed window scaling

Reuse the native `LLFloater` resize handles and minimum-size constraints. Use a shared per-floater metrics helper for scale-aware content. Measure and lay out at the effective font and control size. Reuse the same resulting bounds for drawing, scrolling, click targets and drag targets. Invalidate those measurements and visible thumbnail sampling together when scale changes.

Effective panel scale combines viewer UI scale, shared panel factor and the window factor. Keep the shared factor separate. Clamp the result to the usable work area and minimum text and hit sizes. The slider and 75/100/125 presets operate within 60–150%. Ctrl+wheel applies to the hovered eligible panel. Scoped keyboard scaling preserves native shortcuts outside the eligible window.

Initial 100% size targets are **960×620** for Vault and **460×390** for Nearby. Prototype minima of **360×380** and **300×240** and derive final limits from the measured controls. Reflow Vault’s folder rail into a drawer and its details into a separate view at narrow widths, preserving the current desktop structure and adaptive grid. Compact Chat uses single-line rows, smaller avatar markers and timestamp tooltips. Keep the composer reachable. Opacity, body font size and old-line fade remain independent settings.

For Default Inventory, keep the folder tree, search, Received Items and item actions available in a narrow window. Collapse Quick Locations into a menu and move the long instructions behind the existing help affordance in the narrow layout. Derive the minimum from the native tree and toolbar controls. Keep Default Inventory and Vault independently sized, including when the inventory toggle is used.

Audit all window registrations and every other window-opening path, including nested tools, previews, and modal dialogs. Record each window's resize behavior, content constraints, scale support, and restore settings. Set each minimum from its usable compact layout. Keep modal confirmation and cancellation accessible while resizing, and preserve the input routing of the open dialog. HUD elements with no window frame use the HUD layout controls for size and placement.

Persist a versioned per-account record by window and monitor/DPI bucket. Store scale, density, last logical size, normalized work-area offset and optional snap zone. Restore to the current monitor if the saved monitor is missing. Clamp bounds and preserve title access. Reset window restores only that floater. Debounce writes on completed resize, docking and settings changes.

## Proposed Enter and bubble behavior

Route Enter through one resolver on the bound `start_chat` action after existing key and Unicode dispatch. Preserve focused editors, IME, menus, modal dialogs, drag capture, Photo/Flycam routing and the existing Enter preference. In Auto, prefer an open Aelo Nearby input, then an open native Nearby input, then Quick Chat. Treat minimized floaters or hidden tabs as closed. Focus the editor without sending. Keep an explicit Off option and the Classic fallback.

Quick Chat reuses `LLChatEntry`, native history recall and the native send handler. Reserve its bottom-center position above the action bar through `RPHudLayout`. Esc dismisses it, Up/Down recall recent lines, Ctrl+Enter shouts and optional five-second linger stays local. Plain Slash is opt-in and preserves the existing keypad Divide path.

Keep bounded local records from the existing received-chat filter. Resolve names from the display-name cache. Prefer the user's own accepted line and the nearest eligible speakers. Cap each speaker at three lines and the scene at eight stacks by default. Cache wrapped text and glyph runs. Reuse scratch storage for projection and placement and the native glyph atlas. The newest line sits closest to the head, above the measured nametag. Use the HUD layout's latest exclusion rectangles for packing.

Respect mute, block, DND, existing filtering, Photo Mode and distance. Objects require opt-in and a valid object anchor. Messages without a world anchor stay in Nearby Chat. Bubble input stays passive so click, Alt-click and the object picker keep their existing targets. Nearby Chat provides the full text. Expire records on account or region changes. This uses normal local chat traffic and adds no Aelo backend traffic. [Second Life Third-Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers)

## Art, type and spacing specs

| Component | Proposed spec |
|---|---|
| Body, secondary, title | 14/20, 12/16, 18/24 logical type size/line height at 100%, with a 12px readable floor for functional text. Tabular figures for status counts. |
| Controls and spacing | 32px standard, 28px compact and 24px hard floor for fine-pointer controls. Use 4/8/12/16/24px spacing and visible keyboard focus. |
| Icons | Original 24-unit vector masters with 16/20/24px outputs. Use 48/96px raster variants where a vector path is unavailable. |
| Panels and bubbles | Original vector shapes or 128/256/512 variants with 16/32/64 fixed nine-slice margins, pixel-snapped edges, and bounded shadows. Apply colors from the active theme. |
| Motion and contrast | 120–200ms transitions with reduced motion respected. Measure 4.5:1 for normal text and 3:1 for large text and required control indicators on controlled backgrounds. |

[W3C text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [W3C non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

## Files and phases before viewer edits

1. **Native resize, scale and defaults** — `llfloateraurexarpinventory.cpp/.h`, `llaurexaworkspace.cpp/.h`, `floater_aurexa_inventory.xml`, `floater_aurexa_rp_inventory.xml`, `floater_aurexa_nearby.xml`, a shared metrics helper, and feature flags in `settings.xml` and `settings_per_account.xml`. Check `sidepanel_inventory.xml`, `panel_main_inventory.xml`, and `llpanelmaininventory.cpp` for constraints on the embedded default tree and toolbar before changing them. Audit and name the exact files for subsequent window groups before each pass.
2. **Compact Chat and quality** — `llaurexaconversation.cpp/.h`, `llrptopbar.cpp`, `lltoolbar.cpp/.h`, `llaurexathemepalette.cpp/.h`, `textures.xml` and the affected theme assets. Wire snap and Quick Chat reservation into `RPHudLayout` when available.
3. **Enter and Quick Chat** — `llviewerinput.cpp`, `llviewerwindow.cpp`, `llfloaterimnearbychat.cpp/.h`, `llaurexaworkspace.cpp/.h` and Quick Chat XUI. Preserve existing keybinding defaults.
4. **Bubble rendering and crowd limits** — `llviewermessage.cpp`, `llvoavatar.cpp/.h`, `llhudnametag.cpp/.h`, conversation and HUD-render integration. Separate the Enter routing and bubble presentation flags.
5. **Settings and verification** — View and chat preferences XUI, targeted tests, `CMakeLists.txt` if needed and `source-lock.json`. Validate Windows incremental and Mac source kits.

## Test checklist

- Resize Default Inventory, Vault and Nearby Chat by the regular corners and edges at 100%. Check narrow search, folder expansion, Received Items, selection, menus and drag-and-drop. Verify both inventories remember independent rectangles when switched. Use the window audit as the coverage checklist and verify normal drag-resize, compact reflow, and UI scale in each window, including modal dialogs and secondary windows.
- Independent Ctrl+wheel and focused shortcuts, 60/75/100/125/150%, reset, global panel factor, narrow reflow, drag targets and preserved scroll position.
- Relog, restored window on a missing monitor, DPI change, and 4K-to-1080p moves.
- Enter with Aelo Nearby open, native Nearby open, both closed, minimized or hidden chat, an existing draft, Enter off, IME, a menu, a modal, movement, Flycam and Photo Mode.
- Existing emote, whisper, shout, numbered channel, gestures, Ctrl+Enter, recall, Esc and typing behavior. Check that Shift+Enter follows the approved preference.
- Own echo once, no history replay, muted and blocked speakers, DND, opt-in objects, three lines per speaker, eight visible stacks and a 30-avatar crowd.
- Photo Mode, mouselook, pass-through click, Alt-click and object picker. Compare before/after captures at 75/100/125/150%, 1080p/1440p/4K, and at least four light/dark theme presentations.
- Measure frame time and allocation behavior in the same scene with active chat. Native tests require a built viewer.
