# Implementation status

2026-11-23. Spaces and Flow are implemented in source, with independent flags
that default off. No viewer was prepared, built, installed or launched for this
work. Native acceptance and performance proof remain pending.

| Area | Delivered source and limits |
| --- | --- |
| Shared ownership | RPModeManager UI-only snapshots, live editor handles, docking/minimized geometry and Origin motion/input |
| Spaces | Native paged overview/cache, pins, presets, membership, shared/per-space state, switching/rollback, hot corner and dock-adjacent switcher |
| Providers | Stable tabs; native inventory folder/view/selection anchor/scroll; selection of an already open IM session. Unsupported state is Layout only |
| Storage | Bounded account-local XML, asynchronous atomic replacement/backup and private-free portable exports |
| Flow | Common admission policy, native texture request/upload priority, bounded mesh completion and inventory filtering, native crowd cadence/impostor overlay |
| Governor | Shared existing Realism GPU query ring/governor; Flow loading/crowd trial precedes effect reductions |
| Controls | Off/Balanced/Smooth, advanced exclusions/targets, real status/debug graph, local trace export and scene calibration/reset |
| Reproducibility | Local camera path record/replay, scripted Inventory/Chat opens, real-window Spaces demo; teleport/walk/crowd remain operator-controlled |
| Analysis/CI | Local normalizer, paired bootstrap analyzer and manual fail-closed report gate; no native reports have been collected |
| Verification | Executable policy/schema/privacy/executor tests, 26 native SDK syntax-only units and source-XUI browser geometry. None certifies native GL or performance |

## Scope boundaries

- Floaters remain inside the viewer's OS window. Normalized geometry is solved
  against current safe areas on resize/DPI/HUD changes. Detached OS windows and
  per-monitor placement identities are not implemented.
- Inventory selection is one native anchor, not a saved multi-selection. Private
  folder/conversation identifiers stay account-local; exports contain layout and
  tabs. Drafts and undo remain in live native owners.
- Cold/heavy/media windows may use labeled placeholders. The card cache admits
  at most one capture per frame and counts shared snapshots within its 32 MiB cap.
  Actual native capture latency still needs measurement.
- Scheduling is at safe native boundaries. The trace measures native fetch,
  upload, mesh completion, avatar, inventory, UI and protocol scopes; it is not
  a complete decoder/disk-worker profiler. Zero measured work is not proof that
  an uninstrumented subsystem costs nothing. Driver calls are not preemptible.
- Crowd handling uses native cadence/impostors, not a separate attachment LOD
  controller. Flow does not change AO state or override native complexity limits.
- Off removes owned runtime/cache/status work and effective overlays. A cached
  dispatcher branch remains. Literal zero CPU instructions and off-state parity
  have not been measured. Explicit controls/calibration/trace are opt-in work.
- Native draft/focus, relog, GL, OS/gamepad and multi-GPU acceptance remain pending.
  No faster-loading, sub-4-ms or fewer-spike claim is made.

See [README](README.md), [native recipes](native-run-recipes.md) and
[acceptance checklist](test-checklist.md). Final source hashes and checks are
recorded in `build-work/spaces-flow/delivery-validation.json` after delivery.

## Historical planning status (2026-11-21)

The table below is retained as pre-implementation evidence.

| Deliverable | Status |
| --- | --- |
| Source audit/root causes | Written, with ownership and coverage gaps |
| Window inventory | 245 registrations/243 names; 39 additional resources; native enumeration pending |
| Timing/click baseline | Unmeasured; baseline JSON values null |
| Hardware | GTX 1650 first; other GPU tiers/macOS untested |
| Hot corner and private exports | User decisions recorded |
| Architecture/restore hooks | Proposed, not implemented |
| Benchmark collector/analyzer | Plan only |
| Review/storyboard | Interactive light/dark designs; 34 browser geometry cases and 7 interactions passed; no native/performance claim |
| RPSpaces/RPFlow production changes | None in this phase |
| Flags/Legacy/settings | Proposed, not registered |
| Native tests/performance proof | Checklist, not executed |
| Viewer build/preparation/install/launch | None |

## Delivery sequence

1. Audit/design review; validate platform/user shortcut defaults and select the
   first consenting benchmark scene. Hot corner and export scope are settled.
2. Collector/local analyzer and the GTX 1650 Off baseline before behavior changes.
3. Shared mode/provider foundation and bounded account-local storage.
4. Overview/cached Origin motion, then templates, pins and transactional switching.
5. Shared metrics/governor, focus priorities, common budget, crowd adapters.
6. Orbit/settings/status plus Photo Studio/mode/capture integrations.
7. Paired proof runs, honest demo and stable native CI gates, platform/accessibility polish.

The same shared source/manifest feeds Windows and Mac kits. The Mac publishing
folder refresh requested during this phase is packaging existing updates, not
an implementation of Spaces or Flow.
