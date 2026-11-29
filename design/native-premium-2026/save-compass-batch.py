"""Copy built-in generated compass assets byte-for-byte and record provenance."""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
records_path = HERE / 'compass-refinement-art.json'
records = {r['id']: r for r in json.loads(records_path.read_bytes())}
specs = {r['id']: r for r in json.loads((HERE / 'compass-standard-batch.json').read_bytes())}
for output in json.loads((HERE / 'compass-standard-outputs.json').read_bytes()):
    spec = specs[output['id']]
    source, target = Path(output['source']), ROOT / spec['target']
    shutil.copyfile(source, target)
    records[spec['id']] = {**spec, 'source': source.as_posix(),
        'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
records_path.write_text(json.dumps(list(records.values()), indent=2) + '\n', encoding='utf-8')
print(f'Saved {len(specs)} exact new PNGs; {len(records)} generated compass records.')
