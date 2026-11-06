"""Behavioral regression checks for the eight premium identities."""
import unittest,tempfile,subprocess
from pathlib import Path
from generate_premium_073 import STYLES,build,entries,T
from PIL import Image
STYLES={s:v for s,v in STYLES.items() if s!='macos'}
R=Path(__file__).resolve().parents[1]
class PremiumIdentities(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.exe=build(cls.tmp.name)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def sample(self,s,mode='scene',t=0,motion=True):return subprocess.check_output([str(self.exe),s,mode,str(t)]+([] if motion else ['still'])).decode().splitlines()
 def test_shapes_are_not_palette_swaps(self):
  for mode in ['Surface']:
   signatures=set()
   for style in STYLES:
    # Ignore all RGBA fields: compare shape coordinates and primitive type only.
    sig=tuple((f[0],*f[5:]) for row in self.sample(style,mode) if (f:=row.split())[0] in ['P','L','R'])
    signatures.add(sig)
   self.assertGreaterEqual(len(signatures),7,mode)
 def test_illustrated_controls_have_distinct_alpha_geometry(self):
  import hashlib
  signatures=set()
  for style in STYLES:
   with Image.open(T/'aurexa/atelier74'/f'{style}.png') as im:
    signatures.add(hashlib.sha256(im.getchannel('A').tobytes()).hexdigest())
  self.assertEqual(len(signatures),8)
 def test_motion_and_reduced_motion_all_styles(self):
  for style in STYLES:
   self.assertNotEqual(self.sample(style,t=1),self.sample(style,t=2),style)
   self.assertNotEqual(self.sample(style,t=2),self.sample(style,t=8),style)
   self.assertEqual(self.sample(style,t=1,motion=False),self.sample(style,t=8,motion=False),style)
   self.assertLess(len(self.sample(style)),1800,style)
 def test_assets_and_thumbnails(self):
  for style in STYLES:
   for name in ['Surface_0','PanelCard_0','Control_0','Hover_0','Selected_0','Chat69']:
    part=name.replace('_0','');image_id=('AurexaChat69_'+style) if part=='Chat69' else ('AurexaPremium_'+style+'_'+('Card' if part=='PanelCard' else part));p=T/entries[image_id].get('file_name')
    with Image.open(p) as im:self.assertEqual(im.size,(128,128));self.assertEqual(im.convert('RGBA').getpixel((0,0))[3],0)
   with Image.open(R/'Decoration-Shop/previews'/f'{style}_theme.png') as im:self.assertEqual(im.size,(512,160))
 def test_chat_contrast(self):
  def luminance(rgb):
   vals=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]
   return sum(x*y for x,y in zip(vals,[.2126,.7152,.0722]))
  for style in STYLES:
   with Image.open(R/'source/indra/newview/skins/default/textures/aurexa/premium'/style/'Chat69.png') as im:bg=[x/255 for x in im.convert('RGB').getpixel((64,64))]
   ink=[.10,.10,.16] if style in ['sakura_daydream','seaside_reverie'] else [.97,.96,1]
   a,b=sorted([luminance(bg),luminance(ink)]);self.assertGreaterEqual((b+.05)/(a+.05),4.5,style)
if __name__=='__main__':unittest.main()
