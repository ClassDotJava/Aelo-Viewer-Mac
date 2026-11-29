# Aelo Spaces & Flow

Implemented in shared viewer source on 2026-11-23. Both features start off.
Build using the normal viewer build after updating the kit. This task did not
prepare, build or launch a viewer.

## Spaces

Open **Orbit → Spaces / window overview**, then **Enable Spaces**.
**Ctrl+Shift+Space** opens Overview. **Shortcuts…** changes keys, the dock-adjacent
switcher, login restoration and the optional mouse hot corner. Hot corner and
automatic login restoration start off. Tool search, radial and dock customization
also expose the tool. Native controls, menus, gestures and text entry retain
priority over fallback shortcuts.

Social, Shopping, Creating and Play are editable starting points. Creating has
an explicit Creator Mode binding; the others keep the current mode. **Save
arrangement** captures current windows. New/Edit/Duplicate and confirmed Delete
manage spaces. Default **Ctrl+Alt+1…9** selects the first nine spaces.

Cards represent real native windows or labeled placeholders. Select one to
return; Pin keeps it across spaces. Minimize/Close use native owners. Drag to
reorder or onto a space chip, then choose Add/Move and shared/per-space state.
The same membership actions have buttons. Search, arrows, Enter, Escape and
paging provide keyboard operation; gamepad follows native UI input mappings.

Switching hides live windows without closing dirty editors. Missing unsafe
editors remain placeholders. If native minimum sizes will not fit, Spaces asks
before using a compact arrangement; Cancel preserves the current layout. Escape
cancels an owned switch. Photo Studio, mouselook and modal/capture owners guard
entry. Disabling releases its overview/cache/switcher and restores the original
UI through the shared mode snapshot owner.

Storage is account-local `aelo-spaces.xml` with a validated backup. Bounds:
32 spaces, 64 memberships per space, 128 instances, 1 MiB metadata. Exports keep
layout/tabs and chosen space metadata; private targets, selections, drafts and
thumbnails stay local. Unsupported windows show **Layout only**.

The 2026-11-23 native follow-up fixes a dim layer covering cards when search has
focus. Internal status overlays are excluded, including old saved entries.
Preview filling is bounded/throttled during adaptive rendering; unavailable,
closed, minimized or media windows may still use labeled placeholders.

## Flow

Open **Orbit → Flow / smoothness** and choose **Balanced** or **Smooth**.
**Off / Legacy** removes Flow's scheduling/crowd overlays. **Ctrl+Shift+F7** opens
its panel while active. Advanced settings include FPS target, common work cap,
crowd strength, friends protection, mode/region exclusions and status visibility.
An active Adaptive FPS/Realism target takes priority.

Flow prioritizes native self/selected/interaction/visible resources, admits
optional work at safe native boundaries and gradually applies native crowd
cadence/impostor behavior. User quality/bandwidth limits remain authoritative.
Capture protects subjects; Replay reduces optional allowance. Flow cannot change
network or simulator performance.

The status/debug panel shows real timing, queues and tiers; missing timing is
Measuring/unavailable. **Learn this scene** samples five seconds to set the
starting allowance; Reset returns that cap to 3 ms. Calibration is not hardware
certification. Do not advertise fewer spikes before native paired runs prove it.

Trace export, camera path record/replay and the real-window Spaces demo are
explicit local tools. Nothing is uploaded. CSVs omit chat, inventory names,
UUIDs and images. Camera paths include region name/positions and should remain
private. See [native recipes](native-run-recipes.md).

## Verification

Policy/schema/privacy/executor tests, native API syntax checks and source-XUI
geometry fixtures accompany the source. Native GL, drafts/focus, relog, gamepad
and performance acceptance require the user's built viewer. GTX 1650 is the
first proof device; other GPUs/macOS performance are untested. See
[implementation status](implementation-status.md) for precise coverage/limits.
