"""Validate an Aelo theme ZIP, or run the private audit against the shop DB."""
import argparse
import base64
import json
import os
from pathlib import Path

import hud_packs
import theme_quality


class LocalAPI:
    class Problem(ValueError):
        def __init__(self, status, message):
            super().__init__(message)


def archive_report(path, strict=False):
    try:
        with path.open('rb') as stream:
            data = stream.read(hud_packs.MAX_ZIP + 1)
        if len(data) > hud_packs.MAX_ZIP:
            raise ValueError('Theme archive exceeds the ZIP size budget.')
        product, payload, _ = hud_packs.prepare(
            dict(archive=base64.b64encode(data).decode(), access='free', price=0), LocalAPI)
        if strict and 'quality' not in json.loads(payload)['manifest']:
            return theme_quality.check({'id': product['pack'], 'name': product['name']}, {}, strict=True)
        return product['quality']
    except (ValueError, OSError) as exc:
        return theme_quality.report({'id': path.stem}, [str(exc)], [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', nargs='*', type=Path)
    parser.add_argument('--strict', action='store_true', help='Require quality fields for newly authored packs.')
    parser.add_argument('--database', type=Path, help='Private service only. Pass the mounted shop database path.')
    parser.add_argument('--output', type=Path, help='Write an atomic JSON report here.')
    options = parser.parse_args()
    if bool(options.zip) == bool(options.database):
        parser.error('Provide ZIP paths or a private database path.')
    results = (theme_quality.audit_database(options.database) if options.database else
               [archive_report(archive, options.strict) for archive in options.zip])
    payload = json.dumps({'ruleset': theme_quality.RULESET, 'items': results}, indent=2)
    if options.output:
        import tempfile
        options.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=options.output.parent, delete=False, mode='w', encoding='utf-8') as stream:
            stream.write(payload + '\n')
        try:
            os.replace(stream.name, options.output)
        finally:
            Path(stream.name).unlink(missing_ok=True)
    else:
        print(payload)
    return int(any(result['status'] == 'fail' for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
