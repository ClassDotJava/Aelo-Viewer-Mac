# Origin animation

## Audit

The reference clip shows the Conversations window opening from the bottom dock and disappearing when it closes. Orbit's left rail, its search drawer, and Inventory follow different animation paths. The recording is at approximately 20 fps, so it is useful for checking the trigger and destination, with limited precision for timing.

| Path | What happens in the existing viewer |
| --- | --- |
| `LLFloaterReg::showInstance`, `getInstance`, XUI `Floater.Show` | An instance is found or built synchronously from XUI, then `openFloater` positions it and runs its open callbacks. `setVisibleAndFrontmost` arms the draw transition. The shared clock for that window starts on its first draw, after this work. |
| Toolbar and XUI `ToggleOrBringToFront`, `ShowOrBringToFront` | Native toolbar buttons provide a temporary screen rectangle. The close branches call `closeHostedFloater` directly. Bringing an existing window forward uses its existing layout and focus rules. |
| `Floater.Toggle`, title-bar Close, Ctrl+W | These call `startCloseMotion` through different entry points. The docked, modal, chrome, hosted, and alternate-parent exclusions leave some windows with an instant close. The close timer and the draw sampler track separate progress values for standard windows, so reversal can jump. |
| `hideInstance`, direct `closeFloater`, `setVisible(false)`, `destroyInstance` | Normal hide and cleanup paths skip the visual transition. Group hide, shutdown, window destruction, mouselook, and tool teardown also use these paths. They require synchronous logical cleanup. |
| Direct `setVisible(true)` | The base visibility method does not arm an open animation. It also services dependent windows, global UI visibility, and other programmatic state changes. |
| `setMinimized` and tear-off | Minimize immediately replaces the current geometry with the minimized title-bar rectangle. Restore starts an opening transform from its current launcher context, if any. Tear-off reparents a tab and opens it as a window. |
| Ordinary XUI buttons and menu commands | The base button commits and menu callbacks normally supply no origin. Orbit and native toolbars use scoped rectangles. Chat media supplies its card rectangle explicitly. Keyboard, application URL, and notification handlers run the same factory or custom toggle paths, often without a launcher rectangle. |
| `LLFloaterView::drawWindow` | Shared renderer covers its immediate floater children. The current portrait-spring allowlist scales from 92% and travels only 12% of the way from its trigger. Other anchored windows scale from 16% regardless of icon size. The unanchored fallback scales from 90%. Reduced motion drops the transform outright. The modal attachment branch checks the retired modern appearance flag. |
| `LLMenuGL::showPopup`, menu branches, `LLContextMenu::show/hide`, combo lists | Menus arrange children, adjust to the screen, and change visibility immediately. They draw in the menu holder. Submenus may be positioned by the parent branch. |
| `LLToolTipMgr`, `LLToolTip::setVisible` | The tooltip manager creates and places the tooltip and draws it in its own view. The tooltip has its own fade and mouse-sticky behavior. |
| `LLTabContainer::selectTab`, `LLMultiFloater::showFloater`, custom panel switches | The selected panel is shown and the previous panel is hidden. Native tabs are sized in the container. Hosted conversation/profile panes and custom Orbit pages can have their own layout and content refresh callbacks. |
| Orbit rail, portrait, search, command wheel, notification bubble | Orbit draws surfaces and places live button children itself. The rail has a width animation. Drawers have a small portrait-style transform and draw a simplified shell on exit. Reduced and adaptive modes can drop the drawer transform. Some page changes leave the drawer immediately. |
| Snapshot and picker layers | Snapshot uses a separate floater view. Photo Mode, camera tools, modal editors, and object pickers have capture, focus, or visibility dependencies. A rendered rectangle alone cannot safely stand in for these input conditions. |

The factory builds and calls `postBuild` on a cache miss. Inventory and Wardrobe & Vault bind inventory data and lay out lists, Conversations restores its session layout, and Profile initializes subpanels on open. Preferences, the theme gallery, Edit/Build, Creator Workspace, Bulk Upload, Rig Preview, Watch Together, the Map, and browser-backed panels also have first-open work. Measure construction, open callbacks, first content update, and drawing separately before assigning the hitch to any one operation.

## Origin and token contract

Resolve an explicit origin first, then a relevant widget activation up to 500 ms old, a visible launcher registered to the window, the cursor, and finally the window center or screen center. Keyboard shortcuts with no focused launcher use the named launcher before the cursor. Store a screen rectangle, an optional shape, and a weak view handle for a live origin. Scope synchronous activation to its dispatch and consume any recent event at most once so asynchronous or unrelated opens do not borrow a stale click. Re-read a visible live anchor for close and while moving. A vanished temporary trigger falls back to the active dock or rail launcher, then the window center. Use viewer UI coordinates through layout and device-pixel rounding at composition.

| Token | Inherited default |
| --- | --- |
| Style | Scale, selectable alongside Genie and Fade |
| Geometry | A bounded spring from the real trigger rectangle or a small centered scale-fade when no live trigger resolves |
| Open / close | 300 ms / 200 ms |
| Stiffness / damping | 320 / 30 |
| Overshoot | Up to 2% in Standard, suppressed in reduced motion |
| Reduced motion | 80 ms fade at final geometry |
| Content reveal | 24 ms per row up to 96 ms, with a 4 UI pixel rise |
| Shadow / blur | Existing theme materials and cached blur, with a cheaper scale-fade under adaptive load |

Settings select Legacy or Origin via the feature flag, then Off, Subtle, Standard, or Rich, a theme default or explicit style, and speed. Both bundled and uploaded theme validation must validate the effective token set after applying inherited defaults. Existing `motion` in downloadable theme packs refers to ambient artwork and has a separate schema.

## Architecture and migration

1. Add shared origin capture and a reversible geometry/opacity sampler. Wire `LLFloaterView` to the sampler and retain the current path behind the feature flag. Route title, keyboard, dock, toolbar, and user-facing registry hide through a common close request. Preserve immediate shutdown and tool teardown.
2. Reuse the same sampler in Orbit and in the shared menu and popup hosts. Keep the rendered bounds and event mapping aligned. Use native popover placement and tab selection before computing the animation target. Measure outgoing and incoming surfaces independently when changing contents or height.
3. Composite a pooled, premultiplied render target for outgoing frames and expensive static opening frames. Use supported render-target APIs with a strict size and lifetime budget. Invalidate for input, resize, and data changes. Interactive surfaces use live controls and mapped coordinates from the first frame. True Genie uses a strip mesh and the corresponding inverse input map. Keep the live affine path for Scale and fallback.
4. Add labeled chips beside the dock for minimized windows without a registered shortcut. Preserve the saved expanded rectangle, task identity, focus and restore controls. Add indicators to existing launchers. Move heavy initialization into measured, main-thread-safe idle slices and cancel outstanding prewarm work on logout or feature change.
5. Implement preferences, token validation and replay. Sweep Inventory/Vault, Conversations, Preferences, Edit/Build, Creator Workspace, Bulk Upload, Rig Preview, Watch Together, theme gallery, Accounts, Land & Estate, Map, Profile, Photo, Go To, command palette, RLV, notifications, and media pop-out. Test legacy and keyboard paths alongside each themed variant.

Keep work in the shared layers. The first source phase touches `indra/llui/llaelooriginmotion.h`, `llaeloappearance.h`, `llbutton.cpp`, `llfloater.cpp`, `llfloater.h`, `llfloaterreg.cpp`, `lltoolbar.cpp`, `llmenugl.cpp` (action origin), `indra/newview/llrptopbar.cpp`, `app_settings/settings.xml`, and the source checksum manifests. Subsequent coverage phases add `lltooltip.cpp`, `lltabcontainer.cpp`, `llview.cpp`, `lllocalcliprect.cpp`, the shared render/composition code, the appearance preferences XML and callbacks, and the Decoration Shop validators. Test files follow each source phase.

## First source pass

`AeloOriginAnimation` selects the shared Scale transition for windows, with an 80 ms Fade under reduced motion and the current transition path available when the flag is off. The widget origin and shared window close paths cover the dock, toolbar and menu launches. Orbit drawers and the command wheel use the shared geometry. The new minimize path lands either on a registered launcher with an indicator or in a labeled native chip beside the dock. Standalone windows use inverse motion coordinates for pointer events, and title dragging settles an opening window before taking over. `llview.cpp`, `lllocalcliprect.cpp`, `lldraghandle.cpp`, and `llviewerwindow.cpp` carry these shared input and scaling changes. The Conversations override keeps Ctrl+W scoped to a session when appropriate.

## Compositor and preferences pass

A premultiplied RGBA render target caches each active surface at native pixel density, with four reusable slots and at most one capture per UI frame. Opening surfaces reuse their texture between input, size changes, and periodic refreshes. Closing surfaces keep a stable frame while input follows the live control tree. Genie draws a 24-strip mesh and uses its inverse to place input on the real controls. The final frame uses the regular UI draw. Adaptive motion skips render-target capture and motion blur, and reduces the curve to Scale when the viewer is under sustained load.

Native menu branches, context menus, combo lists and tooltips run through the same compositor as floaters. Tab containers animate outgoing and incoming content while keeping their current selection and keyboard semantics. Orbit uses the same texture and inverse geometry, including for its search drawer and command wheel. After login, the viewer prepares the Inventory, Preferences, Appearance, Creator Workspace and Bulk Upload layouts during idle time. It leaves data loading and open callbacks on their normal paths.

Open **Aelo Studio → Window animations** for Off, Subtle, Standard or Rich, Theme default, Scale, Genie or Fade, and the speed slider. Replay opens a native preview window from the button and animates it back when it closes. The legacy switch restores the previous paths. Follow system motion is enabled by default. When the system disables animations, Studio shows **System motion off · Fade**. Unchecking Follow system motion lets Origin use the selected animation inside Aelo. The viewer's Reduce interface motion setting still uses an 80 ms fade. Studio also shows when adaptive motion switches Genie to Scale.

Downloaded theme `theme.json` may set `window_motion`. Omitted values inherit the native defaults. The viewer and shop validate the same keys and ranges. Styles are `scale`, `genie`, and `fade`. Open duration is 120–540 ms, close duration is 100–440 ms, stiffness is 180–620, damping is 18–52, overshoot is 0–5%, stagger is 0–30 ms, and `shadow` is a boolean. Ambient artwork still uses `motion`.

The geometry tests cover the forward and inverse poses at 1080p, 1440p, and 4K and at 60%, 100%, and 150%. The nightly theme workflow runs those tests. Native visual checks and measured UI frame time require a running viewer. In the viewer profiler, compare the new snapshot zone and `prewarmWindowLayouts` with the Legacy path, then repeat the heavy-window and crowded-region checks below.

## Acceptance checks

- Compare opening, closing, minimizing and restoring the named windows from Orbit, classic toolbar, title bar, Ctrl+W, hotkey, menu, notification, and media card. Check that a move or reflow of the origin is followed mid-flight.
- Reverse and repeat the same action quickly, change windows during a transition, drag and resize while opening, test Alt-click and object tools, and confirm focus and z-order. Check a lost launcher, logout, and a modal with the parent destroyed.
- Test at 1080p, 1440p, and 4K with 60%, 100%, and 150% panel scale and both light and dark themes. Check clipping, real input targets, and the final rendered pixels.
- Test reduced motion, adaptive load, an unfocused viewer, mouselook, Photo Mode, and the Legacy flag. Check both a warm and cold open. Capture per-frame UI zones against the 4 ms target for the ten heaviest windows, rapid toggles, and a crowded region.
- Run native and hosted theme validation with inherited tokens, explicitly overridden tokens, and invalid values. Run an actual macOS build separately from manifest validation.
