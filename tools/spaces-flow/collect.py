"""Normalize an explicitly exported local native Flow CSV. No network or viewer launch."""
from pathlib import Path
import argparse
import csv
import json
import math


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered)*fraction)-1)] if ordered else None


def summarize(values):
    return dict(samples=len(values), mean=sum(values)/len(values) if values else None,
                p95=percentile(values, .95), p99=percentile(values, .99), worst=max(values) if values else None)


def read_trace(path):
    path = Path(path)
    if path.stat().st_size > 64*1024*1024:
        raise ValueError('Trace exceeds 64 MiB')
    with path.open(encoding='utf-8', newline='') as source:
        if source.readline().strip() != '# aelo-flow-1':
            raise ValueError('Not a native Aelo Flow trace')
        rows = []; lost = 0
        for index, row in enumerate(csv.DictReader(source)):
            if index >= 100000:
                raise ValueError('Trace exceeds 100,000 frames')
            try:
                values = {key: float(value) for key, value in row.items()}
                if not all(math.isfinite(value) for value in values.values()) or values['wall_ms'] <= 0:
                    raise ValueError('Invalid frame')
                if values['flow_ms'] < 0:
                    raise ValueError('Invalid overhead')
                if values.get('valid', 1) == 0:
                    raise ValueError('Native sample marked unavailable')
                rows.append(values)
            except (TypeError, ValueError, KeyError):
                lost += 1
    if not rows:
        raise ValueError('No valid native frame samples')
    wall = [row['wall_ms'] for row in rows]
    tasks = {key: summarize([row[key] for row in rows if row.get(key, -1) >= 0])
             for key in rows[0] if key.endswith('_ms') and key not in ('wall_ms', 'flow_ms')}
    return dict(schema='aelo-flow-result-1', frames=summarize(wall),
                overhead=summarize([row['flow_ms'] for row in rows]), tasks=tasks,
                spikes={str(limit): dict(count=sum(value > limit for value in wall),
                                        rate=sum(value > limit for value in wall)/len(wall)) for limit in (33, 50, 100)},
                invalid_samples=lost, usable_ms=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    for key in ('hardware', 'scene', 'pair'):
        parser.add_argument('--'+key, required=True)
    parser.add_argument('--profile', choices=('off', 'balanced', 'smooth'), required=True)
    parser.add_argument('--cache', choices=('cold', 'warm'), required=True)
    parser.add_argument('--usable-ms', type=float)
    args = parser.parse_args()
    result = read_trace(args.trace)
    result.update({key: getattr(args, key) for key in ('hardware', 'scene', 'pair', 'profile', 'cache')})
    if args.usable_ms is not None:
        if not math.isfinite(args.usable_ms) or args.usable_ms < 0:
            parser.error('--usable-ms must be a measured nonnegative time')
        result['usable_ms'] = args.usable_ms
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f"Collected {result['frames']['samples']} native frames; {result['invalid_samples']} invalid samples retained as a count.")


if __name__ == '__main__':
    main()
