# Acceptance checklist

Unchecked means pending. Browser designs/static inventories do not certify
native restore behavior, permissions, GPU timing or performance.

## Completed source-level checks (2026-11-23)

- [x] Executable budget/aging/upload/crowd policies; collision/minimum geometry
  across requested scales and 100 repeated solves.
- [x] Actual schema round trips/private export; malformed XML/depth/size bounds;
  camera interpolation; isolated shared executor/draft preservation.
- [x] Resource/widget registration, default-off flags and fallback shortcut order.
- [x] Trace parser, negative/missing-data analysis and broad gate coverage checks.
- [x] MSVC SDK syntax-only checks of 26 units; no viewer build.
- [x] Source-XUI geometry: 1080p/1440p/4K, 60/80/100/125/150%, light/dark.

The sections below remain native acceptance. Do not check them off from policy,
syntax or browser fixtures; those do not execute native GL, inverse input,
relog, real drafts, gamepad or target-GPU performance.

## Data and ownership

- [ ] Shared RPModeManager transaction used by Spaces and modes.
- [ ] Runtime windows reconciled to the inventory, including direct/dynamic factories.
- [ ] Typed state capability round trips; unsupported cards say Layout only.
- [ ] Per-account isolation; exports contain layout/tabs, no private targets or images.
- [ ] Schema bounds/migration, async atomic replacement, valid backup recovery.
- [ ] Closed/missing-window, relog and monitor/DPI change recover safely.
- [ ] Drafts, text selections and native undo survive; no dirty editor recreation.
- [ ] Existing shortcuts, text input, AltGr and user gestures retain ownership.
- [ ] Optional hot corner dwell/escape works, initially off, suppressed during
  drag/modal/capture/Photo Studio/mouselook.
- [ ] Keyboard/gamepad search/select/pin/close/minimize/Add/Move/Esc parity.

## Overview, layouts and motion

- [ ] Twelve real windows -> Overview -> Shopping; no synchronous capture burst.
- [ ] 100 switches without geometry drift, lost state or stale focus.
- [ ] Pinned conversation persists; shared/per-space state and memberships work.
- [ ] Card close uses native canClose/dirty prompts; minimized/offscreen windows recover.
- [ ] Reverse/reselect/cancel during animation; inverse hit targets match visuals.
- [ ] Hosted tabs, missing launchers and uncapturable video use truthful fallback.
- [ ] Cold heavy first open remains usable while bounded cards fill.
- [ ] All templates respect safe area, native minimums and HUD reservations.
- [ ] 1920x1080/2560x1440/3840x2160 x 60/80/100/125/150% x light/dark.
- [ ] Narrow logical viewports page/reflow instead of shrinking text illegibly.
- [ ] Reduced motion/transparency and adaptive blur fallback; hidden cache stops work.
- [ ] Overview disabled in Photo Studio/mouselook; regular spaces do not move camera.
- [ ] Explicit mode/theme bindings preflight and show a chip; cancellation rolls back.

## Flow correctness

- [ ] Self/edit/focus priorities win discretionary work; aging prevents starvation.
- [ ] Shared assets retain protected detail; discard direction is correct.
- [ ] Hysteresis/dwell avoids camera/crowd oscillation; bounds enforced per frame.
- [ ] Common measured budget, bounded buffers, no per-frame allocations.
- [ ] Emergency memory relief and protocol/session processing keep progress.
- [ ] Adaptive FPS and Flow use one target/decision/effect order.
- [ ] Effective overlays respect user limits and preserve on-state user edits at disable.
- [ ] No extra invisible-avatar tier; complexity/mute/distance limits never exceeded.
- [ ] All captured subjects/selected objects protected; capture output quality unchanged.
- [ ] Replay/Rig Preview/Watch Together/RLV/Creator/Spaces integration contracts hold.
- [ ] Errors auto-disable once, release leases and cancel stale epochs cleanly.
- [ ] Teleport/relog/shutdown cleanup occurs before camera/GL/owner destruction.
- [ ] Truthful status/debug; unavailable samples explicit; DND/Photo/mouselook respected.
- [ ] Local calibration/reset and exclusions are reversible and bounded.

## Proof

- [ ] Collector overhead measured against instrumentation off.
- [ ] GTX 1650 five valid pairs per scene/profile; cold and warm groups separate.
- [ ] Mean/p95/p99/worst; >33/50/100 ms counts/rates; load-to-usable components.
- [ ] Stall-source ranking from real traces, with sample loss and uncertainty.
- [ ] <=0.3 ms p95 Flow overhead and <=4 ms GUI work verified natively.
- [ ] Feature-off parity and no feature-owned work/resources.
- [ ] Negative cases retained, confidence intervals and content drift disclosed.
- [ ] Three named hardware tiers and Intel/Apple Silicon coverage when available.
- [ ] Honest repeatable Spaces/Flow demos, same capture method and actual measurements.
