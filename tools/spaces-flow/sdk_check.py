"""Parse the changed native APIs with the existing SDK. No objects, linking or viewer launch."""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from test_contact_ui_083 import sdk_syntax


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, required=True, help='Existing prepared SDK; read only')
    parser.add_argument('--jobs', type=int, choices=(1, 2, 3), default=2)
    args = parser.parse_args()
    nv = ROOT / 'source/indra/newview'
    files = [*sorted((nv / 'rpspaces').glob('*.cpp')), *sorted((nv / 'rpflow').glob('*.cpp'))]
    files += [nv / name for name in (
        'rpmodemanager/llrpmodemanager.cpp', 'rpcreatormode/llrpcreatormode.cpp',
        'llaeloflycam.cpp', 'llaeloreplay.cpp', 'pipeline.cpp', 'llviewertexture.cpp', 'llviewertexturelist.cpp',
        'llmeshrepository.cpp', 'llinventoryfilter.cpp', 'llvoavatar.cpp', 'llviewerdisplay.cpp',
        'llappviewer.cpp', 'llviewerwindow.cpp', 'llviewerfloaterreg.cpp', 'llrptopbar.cpp')]
    files += [ROOT / 'source/indra/llui' / name for name in ('llfloater.cpp', 'llfolderview.cpp')]

    def check(path):
        name = 'spaces-flow-sdk-' + path.stem + '.log'
        try:
            sdk_syntax([path], name, str(args.checkout.resolve()))
            log = (ROOT / 'build-work' / name).read_text(encoding='utf-8')
            own_warnings = [line for line in log.splitlines()
                            if 'warning C' in line and line.casefold().startswith(str(path).casefold())]
            return dict(file=path.relative_to(ROOT / 'source').as_posix(),
                        sha256=hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
                        passed=not own_warnings, warnings=own_warnings)
        except Exception as error:
            return dict(file=path.relative_to(ROOT / 'source').as_posix(), passed=False, error=str(error))

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(check, files))
    out = ROOT / 'build-work/spaces-flow/sdk-results-final.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(viewer_built=False, mode='MSVC /Zs /Y-; no objects or linking',
                                   units=results), indent=2) + '\n', encoding='utf-8')
    print(f"SDK syntax: {sum(row['passed'] for row in results)}/{len(results)} units; {out}")
    if not all(row['passed'] for row in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
