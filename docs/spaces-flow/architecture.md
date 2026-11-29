# RPSpaces and RPFlow architecture proposal

Historical design: 2026-11-21. Source implementation was added 2026-11-23.
The proposal records original intent; actual coverage/limitations are in
[implementation status](implementation-status.md). It is not runtime proof.

## One owner per responsibility

RPModeManager remains the UI snapshot/transaction owner. Extend it with UI-only
capture, providers, preparation, commit and rollback. RPSpaces owns space data
and presentation, not another restoration loop. Creator/RP remain authoritative
for mode transitions and paused needs. RPHudLayout remains the shared geometry
and reservation owner. AeloOriginMotion/AeloMotionRender own motion, inverse
input and composition; the existing appearance sampler owns blur.

AeloRealism retains the sole query/metrics/governor lifetime. RPFlow contributes
observations and demand to it; Adaptive FPS and Flow cannot independently
control the same effective settings.

## Spaces format and restore providers

Store versioned data per account locally, asynchronously and atomically with
one valid backup. Proposed bounds: 32 spaces, 128 window instances, 64 windows
per space, 1 MiB metadata. Validate finite coordinates, schemas, enum/name
lengths and resource keys; reject excessive imports instead of truncating.

```json
{
  "schema": "aelo-spaces-1",
  "selected_space": "shopping",
  "spaces": [{
    "id": "shopping", "name": "Shopping", "icon": "shopping-bag",
    "color_token": "accent", "mode_binding": "none", "theme_binding": "inherit",
    "windows": [{
      "registry": "inventory", "local_instance": "window-7",
      "rect_normalized": [0.04, 0.10, 0.42, 0.78],
      "display_ref": "local-display-1", "dpi": 1.0, "panel_scale": 1.0,
      "host": null, "tab": "recent_items", "state_scope": "per_space",
      "private_state_ref": "local-state-12"
    }]
  }],
  "pinned": ["window-2"]
}
```

IDs above reference local metadata, not avatar UUIDs. Inventory/conversation
targets are held by private account-local owner adapters; labels resolve display
names. Export strips target/instance/display references, selections, drafts,
thumbnails and conversation hints, retaining layout/tabs and chosen names/icons/
mode/theme metadata. Import remaps local references and previews any optional
mode/theme binding. No backend transport or source-content export.

Providers declare eligibility, title/icon/hint, capability bits and operations:
capture -> validate -> prepare -> commit/rollback. Capabilities separately cover
geometry, docking/host, scale, tab, scroll anchor, selection, folder, conversation
and view mode. Unsupported state is marked Layout only. Do not inspect arbitrary
text controls to infer content. Preserve live instances, drafts and undo by
hiding rather than closing; unsafe destroyed editors are never recreated blank.
Saved safe windows may open through their native owner during preparation.

## Switching transaction and modes

1. Guard Photo Studio, mouselook, modals/pickers and protected mouse capture.
   Capture outgoing UI-only state and focus once.
2. Resolve providers, pins and explicit mode/theme bindings. Resolve dirty-work
   and mode prompts before changing layout; preparation cannot hide the old UI.
3. Solve all target rectangles from canonical normalized geometry and native
   minimums inside display/work-area/HUD reservations. Check all collisions.
   If the windows cannot fit, offer a supported compact/tabbed layout or cancel.
4. Commit on one viewer-thread boundary, tagged by a generation. Origin animates
   from each current sampled rectangle; input uses the same geometry. Esc rolls
   back. A superseding switch starts from the sampled pose, not rounded pixels.
5. On failure cancel callbacks, restore outgoing state/mode/theme and focus.
   Persist the selected-space change only after successful commit.

Account/region/logout cancels stale continuations. Display/DPI changes re-solve
canonical geometry rather than scaling the previous animation repeatedly. Viewer
floaters stay inside the viewer's OS window; external detached windows are not
implied by multi-monitor support. Shared/per-space state is an explicit window
membership choice; pinning overrides membership visibility.

Templates: Social, Shopping, Creating and Play, all editable. Creating offers an
explicit visible Creator binding. Others inherit the mode. Theme binding defaults
to inherit. Play preserves pins, notification access and dirty sessions. Delete
requires confirmation. Use native import/export file pickers.

## Overview, motion and accessibility

Default to a readable grid, with optional fan using the same Origin sampler.
Cards contain title/icon, content hint, pin state and restore capability. Native
canClose/dirty rules own close; hosted tabs stay with container adapters. A drop
onto a chip offers Add or Move and shared/per-space state. Keyboard menus offer
the same actions; gamepad uses existing controller ownership, not a new poller.
Type-to-find and Escape work from the first frame.

Create the card cache lazily as a bounded consumer of the shared capture system.
Provisional cap 32 MiB of actual allocated texture bytes, one capture per frame,
hover/focus refresh <=10 Hz. Other cards are cached. Choose density from displayed
card pixels and UI/device scale. Cold/heavy/oversized/uncapturable/media windows
show a labeled placeholder; never run twelve full window draws on entry. Return
to native rendering for sharp final windows. Reuse shared cached blur, with an
opaque themed dim fallback for reduced transparency/adaptive pressure/no GL.

Motion: real rectangles -> card slots -> target arrangement; interrupts reverse
from sampled state. Reduced motion uses the existing short fade. Existing Origin
tokens, readable light/dark surfaces, accessibility labels and non-color state
indicators apply. No custom art/sound assets are required for this first design.

Entry paths: configurable hotkey, dock/Orbit action, radial action and optional
hot corner. Hot corner is initially off, uses dwell/escape and cannot fire while
dragging, capturing mouse, in a modal, Photo Studio or mouselook. Candidate
Overview shortcut Ctrl+Shift+Space needs OS/user-gesture validation before
registration. Requested Ctrl+Alt+1..9 are remappable and cannot steal an existing
binding. F8 is already the radial trigger; Ctrl+Alt+K is command search and
Ctrl+Alt+E is Creator Mode. Choose debug hotkey only after the same collision audit.

## Flow metrics and sole governor

Extend the existing fixed query/sample rings with full-frame wall time,
main-thread task scopes, queue age/count/bytes and sample age/validity. Label
render-scope CPU and full-frame time separately. Never wait on a GPU query;
unsupported/delayed GPU values remain unavailable. CPU-only scheduling remains
possible with honest labels.

Shared response order: bounded loading work, gradual crowd steps, then the
existing reflection -> shadow -> AO reductions when the observed bottleneck
warrants them. Explicit limits always win. Flow off preserves existing Adaptive
FPS behavior and its target; Flow on contributes to that same governor.
Policies are effective overlays, not repeated writes to saved preferences.
Disabling removes owned overlays and preserves deliberate user edits made while
Flow was on. Snapshot only values actually leased by Flow.

## Load priorities and frame admission

Lexicographic order: mandatory protocol/memory relief; self/attachments; build
selection/photo focus; active interaction targets; visible nearby/front surfaces;
then normal native distance/pixel-size scoring. Active touch/sit/IM/picker targets
come from their native owners. Hover uses dwell, camera turns use hysteresis,
selection promotes immediately and demotion has a cooldown. A shared asset gets
the highest protection required by any legitimate use. Higher texture quality
means a lower numeric discard level. No extra requests, permissions bypass or
exceeding native bandwidth/concurrency/VRAM/user-detail caps.

Calculate a common token budget from target interval minus measured foreground
work and a guard band. Jobs declare urgency, bytes, estimate, sliceability and
epoch. Use bounded preallocated queues, measured charging and deficit-round-robin
aging so low-priority work advances. Charge overruns; do not give each subsystem
a separate whole-frame allowance. Network/session and memory emergency progress
cannot starve. Background decoding stays on existing safe workers; GL stays on
its legal context. Upload admission is bounded by count, bytes and time.

An in-flight driver call is not preemptible. Split work only with a safe owner
continuation contract; never arbitrarily interrupt inventory mutations, avatar
rebuilds or network callbacks. Loading screens permit a larger bounded allowance.
Photo capture protects required resources for all included subjects, without
an unlimited decode-all burst. Replay reduces optional background allowance.

## Crowd tiers and integrations

Compose with native complexity, visibility rank, impostor and update-period
decisions. Self, selected people and conversation targets receive no extra Flow
reduction; friends protection is optional. The user's existing limits still apply.
Tiers: ordinary native detail -> reduced native update/detail -> existing impostor
behavior. No extra invisible tier and no changes to simulator animation/AO state.
Bound tier transitions per frame and key results by account/region/appearance epoch.

Provisional hysteresis: protect within 250 ms; degrade after 2 s sustained pressure;
recover after 5 s headroom; 3 s minimum between ordinary tier changes. These are
test inputs, not measured optimal values.

| Context | Required behavior |
| --- | --- |
| Photo Studio | Protect all included subjects, preserve requested capture quality, hide status, release lease afterwards |
| Instant Replay | Account for recorder cost; lower optional work; preserve recording layers/consent |
| Creator/Edit | Protect selected objects/faces, active material and required inspector thumbnails |
| Rig Preview | Protect its local rig/output; leave renderer and asset permissions with the owner |
| Watch Together | Placeholder media card; no video-frame readback or playback interruption |
| RLV | Native restrictions and input/camera ownership remain authoritative |
| Spaces | Card refreshes consume the shared budget; no overview initialization burst |
| Teleport/logout | Cancel stale jobs and remove leases before camera/GL/owner destruction |

## Controls, truthful status and fallback

Independent feature flags default off and Legacy remains selectable. Flow offers
Off/Balanced/Smooth in Orbit. Advanced controls cover target FPS, work cap, crowd
strength, optional friends protection, exclusions and short local calibration/reset.
Calibration is a scene sample, not a certificate for every situation.

Status derives from real queues/actions: Loading surroundings (streaming work),
Balancing crowd (extra tier active), Catching up (overdue work), Smooth (valid
recent samples without pressure). Missing data shows Measuring or hides status.
No demo values in native status. Hide in Photo Studio/mouselook; respect DND and
reduced motion. Debug displays real queues, sample age, task timing/histogram and
tiers, with unavailable values marked explicitly.

An adapter error disables Flow once, cancels owned work and removes overlays on
the viewer thread with one notice. This does not recover arbitrary memory
corruption. Off creates no new instance, observer, timer, job, query, capture,
per-frame allocation or file write. A disabled dispatcher branch is possible;
literal zero instructions is not claimed. Measure feature-off parity.

## Proposed production files, by implementation phase

This is the historical phase list. The implemented candidate payload list is
`build-work/spaces-flow/payloads.json`. Only actual changed payloads enter shared
kit hashes; the user's prepared build remains untouched.

| Phase | Planned paths relative to source/indra/newview unless stated |
| --- | --- |
| Shared state | `rpmodemanager/llrpmodemanager.{h,cpp}`; new `rpspaces/llrpspacesstate.{h,cpp}`, `llrpspacesproviders.{h,cpp}` |
| Owner adapters | `llpanelmaininventory.{h,cpp}`, `llinventorypanel.{h,cpp}`, `llfloaterimcontainer.{h,cpp}`, `llfloaterimsessiontab.{h,cpp}`, `llsidepanelinventory.{h,cpp}`; other owners only after individual audit |
| Overview | New `rpspaces/llrpspacesoverview.{h,cpp}`, `llrpspaceslayout.h`; shared `source/indra/llui/llaelomotionrender.h`, `llaelooriginmotion.h`, `llfloater.{h,cpp}` for common APIs |
| Spaces/presets | New `rpspaces/llrpspaces.{h,cpp}`, `llrpspacesstore.{h,cpp}`; `llrphudlayout.h`, `rpcreatormode/llrpcreatormode.{h,cpp}` |
| Metrics/governor | New `rpflow/llrpflowmetrics.{h,cpp}`, `llrpflow.{h,cpp}`; `llaelorealism.h`, `pipeline.cpp`, `llappviewer.cpp`, `llviewerdisplay.cpp` |
| Priorities | New `rpflow/llrpflowpriority.{h,cpp}`; `llviewertexture.{h,cpp}`, `lltexturefetch.{h,cpp}`, `llmeshrepository.{h,cpp}` |
| Budgets | New `rpflow/llrpflowbudget.{h,cpp}`; `llviewertexturelist.{h,cpp}`, `llmeshrepository.cpp`, `llinventoryfilter.cpp`, `source/indra/llui/llfolderview.cpp`; thumbnail owners after scoped audit |
| Crowds | New `rpflow/llrpflowcrowd.{h,cpp}`; `llvoavatar.{h,cpp}`, `llvovolume.cpp` only at native effective-detail boundaries |
| Entry/integration | `llrptopbar.{h,cpp}`, `llrptoolcatalog.h`, `source/indra/llui/llaurexaradial.h`, `llviewerwindow.cpp`, `llviewerfloaterreg.cpp`, Spaces/Flow XUI; capture/replay/rig owners at audited boundaries |
| Registration | `CMakeLists.txt`, `app_settings/settings.xml`, `source-lock.json`; Mac kit fixtures use the same source, not a separate implementation |
| Proof/CI | Proposed `tools/spaces-flow/{collect,analyze}.py`, recorded scene manifests, policy/native fixtures and stable GPU-runner workflow |
