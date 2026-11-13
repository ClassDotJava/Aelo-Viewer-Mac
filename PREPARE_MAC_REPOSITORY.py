#!/usr/bin/env python3
"""Create a clean GitHub-ready folder without changing existing repositories."""
import argparse, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXCLUDED={'.git','__pycache__','node_modules','.DS_Store'}
LOCAL_OUTPUTS={'AELO_SOURCE_REPORT.txt','aurexa-build-log.txt','aurexa-launch-output.txt','START_AUREXA.cmd'}
TREES=('tests','.github','blender_addon','repair-assets','NameTag-Art-Repair-0.83','design/premium-hud-packs')
SUFFIXES={'.py','.cmd','.command','.patch','.txt','.md'}
def prepare(root,destination):
    root=root.resolve();destination=destination.resolve()
    if destination==root or destination.is_relative_to(root):raise RuntimeError('Choose a destination outside the original kit.')
    if destination.exists():raise RuntimeError('Destination already exists. Choose a new path; existing work was not changed.')
    from build_macos import validate_kit
    payload=validate_kit(root)
    files=[]
    for p in root.iterdir():
        if p.is_symlink():raise RuntimeError('Refusing symlink: '+str(p))
        if p.name in LOCAL_OUTPUTS:continue
        if p.is_file() and (p.suffix in SUFFIXES or p.name in ('source-lock.json','LICENSE','.gitignore','.gitattributes')):files.append(p)
    # Only export the declared current source; exclude local backups and scratch files.
    files.extend(root/'source'/name for name in sorted(payload))
    for name in TREES:
        for p in (root/name).rglob('*'):
            if any(x in EXCLUDED for x in p.relative_to(root).parts):continue
            if p.is_symlink():raise RuntimeError('Refusing symlink: '+str(p))
            if p.is_file() and p.suffix not in ('.pyc','.log','.p12','.pfx') and p.name!='.env':files.append(p)
    largest=max((p.stat().st_size for p in files),default=0)
    if largest>=100*1024**2:raise RuntimeError('A file exceeds the GitHub 100 MiB limit; inspect the kit before publishing.')
    destination.mkdir(parents=True)
    for p in files:
        target=destination/p.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        if p.suffix=='.command':target.chmod(target.stat().st_mode|0o111)
    validate_kit(destination)
    print('READY:',destination)
    print('Create a GitHub Desktop repository in this folder, commit and publish. Open Actions > Build Aurexa for macOS > Run workflow.')
    return destination
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',type=Path,default=ROOT.parent/'Aurexa-Mac-Build-Repository')
    args=parser.parse_args()
    try:prepare(ROOT,args.destination)
    except (RuntimeError,OSError) as exc:parser.exit(1,'Stopped: '+str(exc)+'\n')
