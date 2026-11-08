"""Check shipped vector frames and their upload atlas without a viewer build."""
from pathlib import Path
import hashlib,json,unittest,xml.etree.ElementTree as E
from PIL import Image
from generate_clean_nametags_083 import STYLES,svg
R=Path(__file__).resolve().parents[1];T=R/'source/indra/newview/skins/default/textures'

class CleanNametags(unittest.TestCase):
 def test_every_affected_frame_is_animated_and_has_no_inset_text_plate(self):
  registry={n.get('name'):n.get('file_name') for n in E.parse(T/'textures.xml').getroot()}
  for stem in STYLES:
   hashes=set()
   for frame in range(12):
    path=T/registry[f'AurexaDecor_{stem}_nametag_{frame}'];hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
    with Image.open(path) as im:
     self.assertEqual(im.size,(512,128));self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getpixel((0,0))[3],0)
     # The old plate had hard boundaries at y=19 and y=109. The new
     # central background remains continuous above and below those rows.
     for top,bottom in [(17,21),(107,111)]:self.assertLess(max(abs(a-b) for a,b in zip(im.getpixel((256,top))[:3],im.getpixel((256,bottom))[:3])),18,stem)
    art=E.fromstring(svg(stem,frame))
    for rect in art.findall('.//{http://www.w3.org/2000/svg}rect'):
     if rect.get('fill') not in (None,'none'):self.assertGreaterEqual(int(rect.get('width')),500)
   self.assertEqual(len(hashes),12,stem)
 def test_catalog_ids_and_prices_remain_the_original_products(self):
  rows=json.loads((R/'Decoration-Shop/catalog.json').read_text());tags={i['collection']:i for i in rows if i['kind']=='nametag'}
  self.assertEqual(len(tags),24);self.assertEqual(len(STYLES),17)
  for stem in STYLES:self.assertEqual(tags[stem]['id'],stem+'_nametag');self.assertGreater(tags[stem]['price'],0)
 def test_legacy_generator_calls_clean_generator_without_rewriting_catalog(self):
  text=(R/'tests/generate_name_tags.py').read_text();self.assertIn('generate_clean_nametags_083 import main',text);self.assertNotIn('write_text',text)

if __name__=='__main__':unittest.main()
