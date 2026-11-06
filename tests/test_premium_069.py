"""Asset/layout regressions behind the stretched-border and chat-contrast bugs."""
import unittest,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]/'source/indra'
T=R/'newview/skins/default/textures'
class PremiumAssets(unittest.TestCase):
 def test_nine_slice_schema_and_bounds(self):
  entries=[e for e in ET.parse(T/'textures.xml').getroot() if e.get('name','').startswith(('AurexaPremium_','AurexaChat69_')) and 'scale.left' in e.attrib]
  self.assertEqual(len(entries),72)
  for e in entries:
   self.assertFalse(any(k.startswith('scale_') for k in e.attrib))
   with Image.open(T/e.get('file_name')) as im:
    self.assertLess(int(e.get('scale.left')),int(e.get('scale.right')));self.assertLess(int(e.get('scale.right')),im.width)
    self.assertLess(int(e.get('scale.bottom')),int(e.get('scale.top')));self.assertLess(int(e.get('scale.top')),im.height)
 def test_all_eight_effects_are_distinct_and_transparent(self):
  entries=[e for e in ET.parse(T/'textures.xml').getroot() if e.get('name','').startswith('AurexaEffect69_')]
  self.assertEqual(len(entries),8);pixels=set()
  for e in entries:
   with Image.open(T/e.get('file_name')).convert('RGBA') as im:
    self.assertEqual(im.size,(64,64));self.assertEqual(im.getpixel((0,0))[3],0);self.assertIsNotNone(im.getbbox());pixels.add(im.tobytes())
  self.assertEqual(len(pixels),8)
 def test_chat_surface_has_safe_text_area(self):
  for e in ET.parse(T/'textures.xml').getroot():
   if not e.get('name','').startswith('AurexaChat69_'):continue
   with Image.open(T/e.get('file_name')).convert('RGBA') as im:
    center=im.getpixel((64,64));self.assertGreater(center[3],240)
    for x in (24,48,96):self.assertEqual(im.getpixel((x,64)),center)
 def test_shop_preview_is_in_reserved_row(self):
  tree=ET.parse(R/'newview/skins/default/xui/en/floater_aurexa_shop.xml');nodes={e.get('name'):e for e in tree.iter()}
  for name in ('preview_message','aurexa_pack_text_preview'):
   e=nodes[name];self.assertGreaterEqual(int(e.get('top')),702);self.assertLessEqual(int(e.get('top'))+int(e.get('height')),732)
 def test_text_remains_native_and_does_not_inherit_hud_recolor(self):
  code=(R/'llui/lltextbase.cpp').read_text();self.assertIn('mEditor.getName().find("aurexa_pack_text") != 0',code)
  code=(R/'newview/llaurexashop.cpp').read_text();self.assertIn('AurexaPremium::textInk(mPreviewStyle',code);self.assertIn('AurexaPremium::textInk(activeChat',code)
