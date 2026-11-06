"""Prevent platform-dependent theme filename collisions."""
import hashlib
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]

class CaseSafeAssets(unittest.TestCase):
    def test_current_source_paths_are_case_unique(self):
        names = [p.relative_to(ROOT / 'source').as_posix() for p in (ROOT / 'source').rglob('*') if p.is_file()]
        self.assertEqual(len(names), len({n.casefold() for n in names}))

    def test_current_manifest_and_repair_assets(self):
        m = json.loads((ROOT / 'source-lock.json').read_text())
        for key in ('prepared_067_sha256', 'prepared_0671_sha256'):
            self.assertEqual(len(m[key]), len({n.casefold() for n in m[key]}))
        for old, new in m['legacy_067_case_recovery']['renames'].items():
            self.assertNotIn(old, m['prepared_0671_sha256'])
            for name in (new, old.replace('/Card_0.png', '/card_0.png')):
                self.assertEqual(hashlib.sha256((ROOT / 'source' / name).read_bytes()).hexdigest(), m['prepared_069_sha256'][name])
        textures = ROOT / 'source/indra/newview/skins/default/textures'
        tree = ET.parse(textures / 'textures.xml')
        for item in tree.findall('texture'):
            name = item.get('file_name', '')
            if name.startswith('aurexa/premium/'):
                self.assertTrue((textures / name).is_file(), name)

if __name__ == '__main__':
    unittest.main()
