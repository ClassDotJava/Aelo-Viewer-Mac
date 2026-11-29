# Benchmark harness plan

Historical specification: 2026-11-21. Collector/analyzer, manual report gate and
native camera tools were implemented 2026-11-23. No native improvement has been
measured. See [native recipes](native-run-recipes.md) for the actual interface,
metric coverage, missing instrumentation and gate scope.

## Hardware and privacy

Start with the user's GTX 1650, driver 32.0.16.1742. Record CPU, RAM, OS,
resolution, GPU/renderer/driver, VRAM budget, graphics/target/bandwidth settings,
binary/source hashes and capture method. Do not treat Win32 AdapterRAM alone as
a reliable dedicated-VRAM measurement. Other GPU tiers and Intel/Apple Silicon
Macs are deferred; the brief's three-tier proof remains outstanding.

The user builds and enters a consenting test scene. No unattended build/launch.
An explicit Start begins bounded local capture. CSVs contain no credentials,
UUIDs, names, chat text, inventory names, URLs or screen images. Public reports
require explicit export; no backend upload is added by this phase.

## Collector/analyzer contract

Proposed collector: fixed-size native frame/task rings with asynchronous writing,
sample-loss counts, queue bounds and self-overhead measurement. Proposed analyzer:
read-only paired comparison, JSON/CSV and time-series/spike plots.

Per frame record raw monotonic interval, full main-thread work, available GPU
frame/pass timings with age, Flow overhead, UI event/layout/capture durations,
deferred depth/oldest age, completion bytes/counts, crowd tier counts and memory
pressure. Record vsync/focus/warmup state. Simulator time is a separate field.

Per admitted task record owner enum, queue/start/end time, budget, actual/estimated
duration, bytes, urgency/aging reason and canceled/finished status. IDs are local
run handles, never resident identities. Categories: decode, upload, mesh,
avatar, inventory, thumbnail, UI, disk completion and network completion.

Load-to-usable is a defined readiness set: input acknowledged, chat editable,
inventory responsive, self drawable ready and required nearby surfaces ready.
Record components and missing events separately; this is not all assets reaching
final quality. Task timing must distinguish worker time, wall wait and GL stall.

## Scenes and task baselines

| Fixture | Sequence and measurement |
| --- | --- |
| Event arrival | Same destination/arrival view, teleport start/arrival markers, 90 s; consenting 40+ avatar region |
| Busy walk | Same marked route/speed and region-bound camera path, 90 s |
| UI while loading | Fixed-offset Inventory/Chat opens and a synthetic unsent draft after arrival; event-to-present latency |
| Crowd | Same fixed view, 40+ consenting native clients, 90 s; record identity-free crowd distribution |
| Rapid turns | Recorded alternating views/dwell, 60 s; cache/hysteresis behavior |
| Spaces | Twelve real windows -> Overview -> Shopping, return, pin chat and 100 switches; state/focus/geometry checks |

For Shopping, Social and Creating, start from the same twelve-window arrangement
and measure actual clicks, keypresses and elapsed time until the defined usable
arrangement. Baseline JSON remains null until observed. Do not substitute a
wireframe click count for a native result.

Private region/path data stays outside published artifacts. Camera replay does
not recreate server content. Reject mismatched pairs when crowd/content/network
drift is uncontrolled. Use consenting participants, not unauthorized bots or
synthetic crowd sprites presented as real avatar cost.

## Repeated paired method

1. First compare instrumentation off against collector-only to bound observer cost.
2. Same binary/hardware/settings/scene, alternating Off/On and On/Off order.
   Separate cold-cache arrival and warm-cache navigation. Never compare cold Off
   with warm On. Do not delete the normal cache; an optional test cache is explicit.
3. At least five valid paired runs per scene/profile. Steady scenes warm for
   ten seconds; retain the arrival segment for teleport results. Retain missing
   samples, failures and content-drift exclusions in the report.
4. Report mean/p95/p99/worst raw frame interval; counts and rates over
   33/50/100 ms; load-to-usable; per-task p95/max; overhead/memory/oldest-job age.
   Document nearest-rank percentiles and sample count.
5. Paired bootstrap 95% intervals over run statistics, with small-sample limits
   stated. Retain scenes where Balanced/Smooth hurts. Headline severe-spike
   reduction, never faster loading, guaranteed FPS or universal GPU support.

## Proposed gates

- Flow-owned CPU overhead p95 <=0.3 ms/frame; maximum reported separately.
- GUI-owned task maximum <=4 ms in controlled native runs; no assertion that an
  indivisible OS/driver operation can always be preempted.
- Feature-off parity within measured noise; no feature-owned observers, timers,
  jobs, captures, queries or allocations while off.
- Provisional load-to-usable regression ceiling 5% for matched runs; validate
  the threshold with the first baseline, never silently relax it to pass.
- Confidence supports fewer severe spikes in targeted scenes; unexplained p99
  regressions elsewhere block broad claims.
- Queue byte/depth/age caps and starvation/memory-relief progress hold.

Portable CI covers schemas/math/aging/hysteresis/cancellation. Native gates
require stable GPU runners/content/driver; generic hosted runners cannot certify
them. Hardware/driver results are separate, not averaged into a universal score.

## Honest demo capture

Spaces: actual twelve-window setup, open Overview, show incremental card fill,
select Shopping and the real final arrangement; include reduced motion and 4K.
Flow: complete matched Off/On scenes with truthful frame-time graph, hardware,
target/cache/method labels and repeated-run result. Keep unsuccessful pairs.
Disclose Instant Replay's cost or use the same external capture path throughout.
