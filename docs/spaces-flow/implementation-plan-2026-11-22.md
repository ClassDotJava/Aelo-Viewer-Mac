# Spaces and Flow implementation

The user authorized implementation on 2026-11-22. The previous audit, architecture,
user decisions and wireframes remain the specification. This is source work;
the user builds and runs the viewer. Native baseline and performance gates stay
unmeasured until the local collector has actual samples. No faster-loading,
frame-time or multi-GPU acceptance claim follows from portable tests.

## Files announced before the first edits

- `source/indra/newview/rpspaces/llrpspacespolicy.h`
- `source/indra/newview/rpflow/llrpflowpolicy.h`
- `tools/spaces-flow/collect.py`, `tools/spaces-flow/analyze.py`
- `tests/test_spaces_flow.py`
- Implementation/validation notes in `docs/spaces-flow/`.

## Subsequent integration phases

Before editing each phase, announce its narrowed actual files. Planned owners:

1. Extend `rpmodemanager/llrpmodemanager.{h,cpp}` with UI-only capture/restore,
   sharing its window restore engine with modes. Add the isolated Spaces data,
   provider, local store and overview modules. Keep editors alive.
2. Reuse `llaelooriginmotion.h`, `llaelomotionrender.h` and `llfloater.{h,cpp}`
   for sampled geometry, bounded cached overview cards and inverse input.
3. Add the Flow runtime, shared full-frame/task metrics and safe admission at
   existing texture, mesh and inventory scheduling boundaries. Extend the sole
   Realism governor; preserve native Adaptive FPS decisions and user limits.
4. Add opt-in crowd/update overlays at native avatar detail boundaries; protect
   self, edit/focus subjects and optional friends. No new invisible tier.
5. Wire entry, preferences, status and lifecycle through the tool catalog,
   Orbit/radial, viewer keyboard/app owners, native floater registry, settings,
   CMake and the shared source manifest. Capture/replay guards use native owners.
6. Validate policies, persistence/privacy, SDK signatures and native UI fixtures;
   update the playbook/changelog and guarded Mac source payload. Never mutate
   the user's prepared build checkout, compile, install, launch, commit or push.

## Decisions preserved

- Independent flags default off, with existing/Legacy behavior available.
- Optional hot corner initially off; exports contain layout/tabs only.
- Existing Ctrl+K, Ctrl+Alt+K, Ctrl+Alt+E and F8 retain ownership. Any new binding
  must pass the source collision audit and remain configurable.
- Workspaces are account-local. Public labels use display names. No backend
  transport, copied inventory assets, message contents or exported snapshots.
- The GTX 1650 is the first native proof device; other devices remain untested.

## Progress

- [x] Re-read brief, prior audit and existing native owners.
- [x] Rechecked Linden Lab's TPV policy and Statistics Bar guide (2026-11-22).
- [ ] Portable policies and local collector/analyzer.
- [ ] Shared UI snapshot/provider ownership and local persistence.
- [ ] Native overview, saved spaces, pins, actions, shortcuts and motion.
- [ ] Flow metrics, common budget, native priorities/crowds and integrations.
- [ ] Settings/status, regression checks, source-kit delivery.
- [ ] Native user-build testing, recorded baseline, paired proof and GPU gates.
