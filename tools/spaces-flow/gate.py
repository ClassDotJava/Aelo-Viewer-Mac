"""Fail closed on missing or unsuccessful user-supplied native performance reports."""
from pathlib import Path
import argparse
import json
import sys

try:
    from .analyze import analyze
except ImportError:
    # Also support direct invocation and the isolated policy-test loader.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from analyze import analyze


SCENES = ('event-arrival', 'busy-walk', 'ui-loading', 'crowd-40', 'rapid-turns')
CACHES = ('cold', 'warm')
PROFILES = ('balanced', 'smooth')


def evaluate(reports, minimum_hardware=3):
    """Require complete scene/cache/profile groups; a good single scene is not proof."""
    if minimum_hardware < 3:
        raise ValueError('The broad native gate requires at least three hardware groups')
    result = analyze(reports)
    hardware = sorted({report['hardware'] for report in reports})
    measured = {(row['hardware'], row['scene'], row['cache'], row['profile']): row
                for row in result['results']}
    missing = []
    complete = []
    for device in hardware:
        passed = True
        for scene in SCENES:
            for cache in CACHES:
                for profile in PROFILES:
                    row = measured.get((device, scene, cache, profile))
                    if row is None or row['pairs'] < 5:
                        missing.append(dict(hardware=device, scene=scene, cache=cache, profile=profile))
                        passed = False
                    elif not row['accepted']:
                        passed = False
        if passed:
            complete.append(device)
    result.update(required_scenes=list(SCENES), missing_groups=missing,
                  complete_hardware=complete, hardware_gate=len(complete) >= minimum_hardware)
    result['accepted'] = (bool(result['results']) and result['hardware_gate'] and
                          not missing and not result['unmatched'] and
                          all(row['accepted'] for row in result['results']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--minimum-hardware', type=int, default=3)
    args = parser.parse_args()
    paths = sorted(args.directory.glob('*.json'))
    reports = [json.loads(path.read_text(encoding='utf-8')) for path in paths]
    reports = [report for report in reports if report.get('schema') == 'aelo-flow-result-1']
    result = evaluate(reports, args.minimum_hardware)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('Native performance gates:', 'PASS' if result['accepted'] else 'NOT MET / UNMEASURED')
    return 0 if result['accepted'] else 1


if __name__ == '__main__':
    sys.exit(main())
