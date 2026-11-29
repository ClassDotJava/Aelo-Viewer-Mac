# Native run recipes

No native measurements have been collected. Tests' synthetic inputs exercise
analysis logic only and must never become performance artifacts.

## Controlled pairs

Use the same user-built binary, hardware/driver/settings, resolution/UI scale,
target FPS, consenting scene/participants and capture method. Record these in a
private manifest. Start on the GTX 1650; success there does not certify another
GPU. First compare instrumentation-off against collector-only for observer cost.
Preserve the normal cache; explicitly choose a separate test cache if required.

Alternate Off/On and On/Off ordering. Keep cold/warm groups separate. Collect
five valid pairs per scene/cache/profile (Off paired with Balanced and Smooth).
Retain failures/content-drift exclusions. Preserve arrival samples; record any
steady-scene warmup. Do not pool different hardware/settings into one label.

| Canonical scene ID | Operator steps |
| --- | --- |
| `event-arrival` | Start trace before native teleport into the same consenting busy event, then hold arrival view 90 s |
| `busy-walk` | Walk the same marked route/speed for 90 s; camera replay does not move the avatar |
| `ui-loading` | Replay path with Inventory/Chat opens at 5 s; use a synthetic unsent draft and measure input-to-present readiness |
| `crowd-40` | 40+ consenting native avatars, same view/settings for 90 s; retain anonymous crowd counts/content drift |
| `rapid-turns` | Record alternating views/fixed dwells for 60 s, replay in the same region |

In Flow, **Record path**, navigate, **Stop**, then **Save path…**. Paths contain
private region/camera data, bounded to 601 points/60 s. **Replay saved path…**
starts a local trace if none is running. **Replay with Inventory and Chat…** opens
native windows at 5 s and restores prior visibility without closing drafts.
Escape stops/restores camera; native/RLV limits still apply. Paths neither
reproduce server state nor populate a crowd. Teleport/walking remain operator
actions; match them manually rather than claiming deterministic simulation.

Define load-to-usable first: input acknowledged, chat editable, inventory
responsive, self drawable ready and required nearby surfaces ready. Record
components/missing events in the manifest. Current CSV does not infer readiness;
pass only a measured total to the collector. Missing readiness cannot pass.

## Local analysis

Use **Record local trace / Stop and save CSV…**. Command syntax below contains
placeholders; replace time and labels with real observed values:

```text
py -3.12 tools/spaces-flow/collect.py --trace OFF.csv --out results/off.json --hardware GPU-CPU-driver-settings --scene event-arrival --cache cold --pair 01 --profile off --usable-ms MEASURED_TIME
py -3.12 tools/spaces-flow/collect.py --trace ON.csv --out results/on.json --hardware GPU-CPU-driver-settings --scene event-arrival --cache cold --pair 01 --profile balanced --usable-ms MEASURED_TIME
py -3.12 tools/spaces-flow/analyze.py results/off.json results/on.json --out comparison.json
py -3.12 tools/spaces-flow/gate.py --directory results --out comparison.json
```

CSV bounds: 64 MiB/100,000 rows. Native rings: 1,024 recent samples, 16,384
explicit trace samples; longer traces retain their bounded tail. Invalid samples
are counted; unavailable GPU samples are omitted rather than set to zero.
CSV covers full frame, available GPU/render CPU, Flow-owned CPU, measured task
scopes, upload/mesh counts and crowd tiers. It is not a full decoder/disk-worker
profiler. Use native profiling for uninstrumented stalls and distinguish unknown
from zero measured work. Export no private paths/manifests without review.

The analyzer separates hardware/scene/cache/profile, reports mean/p95/p99/worst
and 33/50/100 ms spikes, and bootstraps paired run deltas 2,000 times with a fixed
seed. A group needs five pairs, a negative upper 95% severe-spike interval,
Flow-owned p95 <=0.3 ms, measured UI max <=4 ms and measured load regression <=5%.
Unsuccessful pairs and p99 deltas remain visible. Investigate unexplained p99
regressions before broad claims even if the severe-spike test passes.

The manual workflow additionally requires all five scenes, cold/warm and both
On profiles on at least three hardware groups. Missing/unmatched/failed groups
cannot pass. No reports currently satisfy it. The workflow reads explicitly
provided files; it neither builds a viewer nor uploads private traces. Native
correctness and off-state parity are separate acceptance requirements.

## Spaces proof/demo

Save Shopping without mode/theme bindings in an arrangement that fits. Open
twelve actual native windows and enable Spaces. **Run native Spaces demo** in
Flow waits 1 s, opens real Overview, then selects Shopping after 2 s. It creates
no mock content; manual close/owner/region interruption cancels it.

Also exercise manual twelve-window → Overview → Shopping, 100 switches, pinned
IM, Add/Move, minimized/closed recovery, relog, monitor/resize/DPI changes,
reduced motion, media placeholders and 4K sharpness. Measure actual clicks,
keypresses, time-to-arrangement, capture memory and worst UI cost. Fill historical
null baselines only with observations. Keep [native acceptance](test-checklist.md)
separate from portable/source checks.
