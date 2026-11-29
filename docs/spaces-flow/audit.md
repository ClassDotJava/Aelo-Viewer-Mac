# Spaces and Flow source audit

2026-11-21. Audit/design phase. No viewer build, preparation, installation,
launch, native frame-time measurement or click/time baseline was performed.
`source/` takes precedence over the read-only pinned checkout under
`build-work-26.5.0.42122621216/viewer/`. Evidence below is relative to the workspace.

This is the pre-implementation audit. Changes added 2026-11-23 are tracked in
[implementation status](implementation-status.md); historical gaps below do
not mean those delivered modules are still absent.

## Decisions

- Optional mouse hot corner; initially off.
- Portable exports contain layout and tabs only. Saved inventory folders,
  conversation targets, selections and drafts stay private to the account.
- First proof device is this PC's GTX 1650, driver 32.0.16.1742. Other hardware
  tiers and macOS remain untested. Success on one GPU does not certify others.
- The user builds the viewer; runtime baselines await a user-run collector.

## Window coverage

`window-inventory.json` contains 245 registration entries, 243 distinct registry
names and 39 additional floater resources not found in literal registrations.
It scans 795 effective newview translation units, includes conditional branches,
resolves the motion-preview constexpr and conditional build-options resource,
and resolves every registered English XUI. Direct factories and runtime plugin
surfaces still need live enumeration; static coverage is not reachability proof.

Each entry records the resource, factory, registration evidence, explicit
geometry/persistence flags, relevant controls and owner-state markers. All
Spaces-specific content adapters are currently absent. A tab or scroll widget
alone does not establish safe serialization or relog restoration.

| State | Existing owner/storage | Gap for Spaces |
| --- | --- | --- |
| Position and size | `source/indra/llui/llfloater.cpp:2312`, `llfloaterreg.cpp:382`; native rect/position controls | Expose through shared UI snapshots, reuse native clamp/minimums |
| Visibility and docking | `llfloater.cpp:570`, `:3971`; per-account controls via `getControlGroup()` at `:626` | Host/dependent relationships need typed owners; no generic tab reparenting |
| Panel scale and DPI | `llfloater.cpp:1801`, `:1826`, `:1851`; AurexaWindowViews | Only an inventory/chat/build whitelist supports this today |
| Monitor identity | Windows monitor device plus system scale in aurexaDisplay | Other platforms use default here; no portable display owner exists yet |
| Tab and scroll | Owner tab container/scroller, sometimes owner settings | Stable tab names and model-ready scroll anchors require adapters |
| Inventory | `llpanelmaininventory.cpp:235`, `:500`; filters file, single-folder/selection APIs | Folder/view/selection state is not a generic workspace record |
| Conversation | `llfloaterimcontainer.cpp`, `llfloaterimsessiontab.cpp:1252`; live keyed sessions | Preserve drafts by keeping instances; relog resolution belongs to IM owner |
| Profile/search/media | Owning floater keys, tabs and plugins | Typed providers; media/non-capturable windows use placeholders |
| Script/notecard/editor | Native dirty checks and undo buffers | Never close/recreate dirty editors to switch layouts |
| Modal/picker/notification | Native transient lifetime | Exclude from generic arrangement; defer switch while modal interaction owns input |

## Root causes found before implementation

### S1: live mode snapshots cannot restore a persistent workspace

`rpmodemanager/llrpmodemanager.cpp:15` stores window handles, rectangles,
visibility/minimized state, focus, camera, toolset and Orbit profile. Restore
uses those handles and then clears them. It has no serializable provider
registry for tabs, folders, selection, scroll or conversations. A live hidden
window preserves its own contents, but a destroyed window or relog cannot be
recreated from its handle. Extend this owner with UI-only snapshots/providers;
do not implement a second window-restoration engine inside RPSpaces.

### S2: mode, geometry and content ownership are distinct

`rpcreatormode/llrpcreatormode.cpp:448` uses that Snapshot, pauses RP needs,
and restores on leave. Its saved layout mainly covers editor dimensions and
compactness per work-area/preset. `llaurexarp.cpp:299` owns RP enabled/account
state and existing HUD settings, not another generic window snapshot manager.
`llrphudlayout.h` provides Orbit geometry/collision helpers, not content state.
Spaces must request transitions through these owners. A Creating binding must
be explicit and resolve dirty-note/modal prompts before layout commit.

### S3: the current compositor cannot capture twelve live cards at entry

`source/indra/llui/llaelomotionrender.h:26` has four targets and at most one
capture per UI frame; snapshots have 2048-axis and 1,572,864-pixel limits and
are unavailable under adaptive motion. A twelve-card overview needs bounded
incremental caching as a consumer of this shared service. Cold/unsupported
cards need honest placeholders. Drawing twelve heavy windows immediately would
contradict the GUI budget. `llviewerdisplay.cpp:1489` already owns the cached
appearance blur; reuse it with opaque tint fallback.

### F1: existing timing coverage misses non-render frame work

`pipeline.cpp:662` owns AeloRealism's asynchronous six-frame GPU query ring,
four pass scopes and sole Governor. Its CPU duration wraps that render scope,
not the whole UI/input/inventory/streaming frame. `llaelorealism.h:47` increases
quality reduction only for sustained GPU-bound observations. An inventory or
completion stall outside that scope can be invisible. This is a coverage gap,
not evidence that a particular task caused a measured stall.

### F2: independent budgets do not produce one shared frame budget

Pinned `llviewertexturelist.cpp:808` already budgets fast cache, fetch and create,
but gives later phases a minimum share after earlier overrun. At `:1085`, texture
creation checks elapsed time after createTexture; an indivisible upload can
exceed the soft limit. Memory-pressure downscaling intentionally performs a
minimum amount beyond its budget to avoid exhaustion. Preserve that progress.
Pinned `llmeshrepository.cpp:3359`/`:4474` stages completed meshes separately;
`llinventoryfilter.cpp:1739` already has a timeout. Native art/thumbnail loaders
also own bounded worker queues. Flow needs shared admission/accounting at safe
boundaries, not removal of existing threads or arbitrary callback interruption.

### F3: texture priority and crowd tiers already have native owners

`llvoavatar.cpp:4408` selects update periods; `:8725` enforces complexity;
`:11077` decides impostors. Native texture fetching already scores screen size,
distance, discard and memory pressure. Flow must influence those decisions
within user limits. An independent LOD controller could oscillate against them.
Protecting an avatar means no additional Flow degradation, not bypassing the
user's complexity, visibility or render-distance choices.

## Metrics and control boundaries

The [Statistics bar guide](https://community.secondlife.com/knowledgebase/english/statistics-bar-guide-r68/)
was opened and verified on 2026-11-21. Viewer FPS is local display refresh;
Sim FPS and time dilation concern the region. Packet loss/Ping Sim concern
network delivery/round trips. Texture GL memory differs from raw CPU image
memory. The Simulator Total Frame Time is not local viewer frame time. Its
older descriptive FPS examples are not modern product targets.

| Factor | Viewer can influence | Cannot promise |
| --- | --- | --- |
| Texture/mesh | Existing legitimate request priority and completion order | Asset availability, new unauthorized requests or higher user bandwidth limits |
| Decode/upload | Admission, worker scheduling, legal GL completion | Preemption of an in-flight driver call |
| Avatars/LOD | Existing update cadence, detail and impostor paths | Exceeding explicit complexity/mute/distance limits or changing others' experience |
| Shadows/distance | Effective local render cost through one governor | Altering saved preferences or fixing simulator load |
| Inventory/UI | Safe slices, bounded completions and thumbnails | Arbitrarily splitting a mutation or starving input/protocol work |
| Network | Measurement and obeying configured caps | Improving routing, latency or packet loss |
| Simulator/content | Observe region metrics | Repair physics/scripts or change other residents' content |

The [Third Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers)
was checked on 2026-11-21. Preserve permissions, privacy options, normal request
limits, viewer identity and mandatory statistics. Export only UI metadata;
do not export cached content/messages. Flow changes local rendering/scheduling.
Reports remain local unless explicitly shared through a separate consent flow.
This design review is not Linden Lab certification.

`baseline.json` leaves native timing/click fields null. The stall categories
are unranked candidates until traces exist. `benchmark-plan.md` defines the
first user-run baseline and proof requirements.
