"""Web/native tokens, source payload and immutable-asset contract, no viewer build."""
from pathlib import Path
import hashlib,json,re,unittest
ROOT=Path(__file__).resolve().parents[1]

class Contract(unittest.TestCase):
    def test_native_and_web_use_the_same_generated_origin_defaults(self):
        tokens=json.loads((ROOT/'design-system/shop.tokens.json').read_text())
        native=(ROOT/'source/indra/llui/llaeloshopdesigntokens.h').read_text()
        origin=(ROOT/'source/indra/llui/llaelooriginmotion.h').read_text()
        for key in ('open','close','reduced','stagger'):
            self.assertIn(f'{key}Seconds={tokens["motion"][key]/1000}f;',native)
        for key in ('stiffness','damping','overshoot'):
            self.assertIn(f'{key}={float(tokens["motion"][key])}f;',native)
            self.assertIn('AeloShopDesign::'+key,origin)
        self.assertIn('AeloShopDesign::springTail',origin)

    def test_payload_hashes_cover_both_native_files(self):
        lock=json.loads((ROOT/'source-lock.json').read_text())
        for path in ('indra/llui/llaeloshopdesigntokens.h','indra/llui/llaelooriginmotion.h'):
            raw=(ROOT/'source'/path).read_bytes().replace(b'\r\n',b'\n')
            self.assertEqual(lock['prepared_083_themes_sha256'][path],hashlib.sha256(raw).hexdigest(),path)

    def test_asset_paths_and_licenses_are_self_contained(self):
        assets=ROOT/'Decoration-Shop/design-assets';manifest=json.loads((assets/'manifest.json').read_text())
        for name,digest in manifest['files'].items():
            self.assertRegex(name,r'^[\w.-]+$');self.assertEqual(hashlib.sha256((assets/name).read_bytes()).hexdigest(),digest)
        for name in ('inter-OFL.txt','manrope-OFL.txt','Lucide-LICENSE.txt'):
            self.assertGreater((assets/name).stat().st_size,100)
        self.assertEqual(manifest['token_sha256'],hashlib.sha256((ROOT/'design-system/shop.tokens.json').read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()
