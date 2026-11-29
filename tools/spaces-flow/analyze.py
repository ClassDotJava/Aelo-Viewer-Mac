"""Compare matched local native Off/On runs; never substitute synthetic proof."""
from pathlib import Path
import argparse
from collections import defaultdict
import json
import random


def analyze(runs):
    groups = defaultdict(dict)
    for run in runs:
        if run.get('schema') != 'aelo-flow-result-1':
            raise ValueError('Unknown run schema')
        key = tuple(run[name] for name in ('hardware', 'scene', 'cache', 'pair'))
        if run['profile'] in groups[key]:
            raise ValueError('Duplicate profile in a paired run')
        groups[key][run['profile']] = run
    matched = defaultdict(list); unmatched = []
    for key, profiles in groups.items():
        off = profiles.get('off')
        for profile in ('balanced', 'smooth'):
            on = profiles.get(profile)
            if off is None or on is None:
                if on is not None or off is not None:
                    unmatched.append(dict(hardware=key[0], scene=key[1], cache=key[2], pair=key[3], profile=profile))
                continue
            matched[(*key[:3], profile)].append((off, on))
    results = []; randomizer = random.Random(0)
    for key, pairs in matched.items():
        changes = [on['spikes']['50']['rate']-off['spikes']['50']['rate'] for off, on in pairs]
        boot = sorted(sum(randomizer.choice(changes) for _ in changes)/len(changes) for _ in range(2000))
        enough = len(pairs) >= 5
        regressions = [dict(pair=on['pair'], spike_rate_delta=change,
                            p99_ms_delta=on['frames']['p99']-off['frames']['p99'])
                       for (off, on), change in zip(pairs, changes)]
        overhead_ok = all(on['overhead']['p95'] <= .3 for _, on in pairs)
        gui = [on['tasks'].get('ui_ms', {}).get('worst') for _, on in pairs]
        gui_ok = all(value is not None and value <= 4 for value in gui)
        load = [(off['usable_ms'], on['usable_ms']) for off, on in pairs]
        load_ok = all(before is not None and after is not None and before > 0 and after <= before*1.05 for before, after in load)
        ci = [boot[49], boot[1949]] if enough else None
        results.append(dict(hardware=key[0], scene=key[1], cache=key[2], profile=key[3], pairs=len(pairs),
                            severe_spike_rate_delta=sum(changes)/len(changes), confidence_95=ci,
                            overhead_gate=overhead_ok, gui_gate=gui_ok, load_to_usable_gate=load_ok,
                            accepted=enough and overhead_ok and gui_ok and load_ok and ci[1] < 0,
                            runs=regressions))
    return dict(schema='aelo-flow-comparison-1', results=results, unmatched=unmatched,
                explanation='Negative severe-spike deltas mean fewer spikes. Missing native data does not pass a gate. Hardware, scenes and cold/warm groups remain separate.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path, nargs='+'); parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--gate', action='store_true')
    args = parser.parse_args(); result = analyze([json.loads(path.read_text(encoding='utf-8')) for path in args.runs])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f"Compared {len(result['results'])} separate hardware/scene/profile groups; kept {len(result['unmatched'])} unmatched records.")
    if args.gate and (not result['results'] or not all(row['accepted'] for row in result['results'])):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
