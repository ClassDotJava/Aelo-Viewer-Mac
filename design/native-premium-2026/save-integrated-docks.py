"""Save exact generated dock PNGs and provenance. No pixel edits or viewer build."""
from pathlib import Path
import hashlib
import json
import shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
specs={row['id']:row for row in json.loads((HERE/'integrated-dock-prompts.json').read_bytes())}
outputs=json.loads((HERE/'integrated-dock-outputs.json').read_bytes())
if {row['id'] for row in outputs}!=set(specs):raise RuntimeError('Incomplete generated dock set')
records=[]
for output in outputs:
    spec=specs[output['id']]
    source=Path(output['source']);target=ROOT/spec['target']
    shutil.copyfile(source,target)
    records.append({**spec,**output,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
(HERE/'integrated-dock-provenance.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
print(f'Saved {len(records)} continuous illustrated docks, unchanged from generation.')
