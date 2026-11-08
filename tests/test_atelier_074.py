"""Compile production atlas drawing and check clipping, corners, geometry and bindings."""
import json, subprocess, tempfile, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
from generate_premium_073 import build, STUB, R, T

class AtelierChecks(unittest.TestCase):
 def test_native_geometry_and_cache(self):
  import shutil
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'stub.h').write_text(STUB)
   for name in ['llui.h','lluiimage.h','llrender2dutils.h']:(p/name).write_text('#include "stub.h"\n')
   shutil.copyfile(R/'source/indra/llui/llaurexamacos.h',p/'llaurexamacos.h');shutil.copyfile(R/'source/indra/llui/llaurexaatelier.h',p/'llaurexaatelier.h');shutil.copyfile(R/'source/indra/llui/llaelomoonveil.h',p/'llaelomoonveil.h');shutil.copyfile(R/'source/indra/llui/llaurexarpstyle.h',p/'llaurexarpstyle.h');shutil.copyfile(R/'source/indra/llui/llaelocoastal.h',p/'llaelocoastal.h');shutil.copyfile(R/'source/indra/llui/llaurexamacos.h',p/'llaurexamacos.h')
   (p/'test.cpp').write_text('''#include "llaurexaatelier.h"
#include <cassert>
int main(){using namespace AurexaAtelier;
for(const std::string s:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse"}){
 for(int size:{32,48,72,96})for(int n:{1,2,3,8,25})for(int i=0;i<n;++i){assert(dockRise(s,i,n,size)>=0);assert(dockRise(s,i,n,size)<=18);assert(dockRise(s,i,n,size)==dockRise(s,n-1-i,n,size));}
 draw(s,"Frame",LLRect(0,420,360,0),1.f);draw(s,"Frame",LLRect(0,700,900,0),1.f);
 for(const std::string part:{"Tile","Button","Cradle"})draw(s,part,LLRect(0,48,160,0),1.f);
}assert(!draw("not-a-theme","Frame",LLRect(0,100,100,0),1.f));}
''')
   subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+d,str(p/'test.cpp'),'-o',str(p/'test')],check=True)
   rows=subprocess.check_output([str(p/'test')],text=True).splitlines()
   self.assertEqual(len(rows),8*(16*2+1+3+5))
   for row in rows:
    f=row.split();l,t,r,b=map(float,f[5:9]);u,vt,ur,vb=map(float,f[10:14])
    self.assertLess(l,r);self.assertLess(b,t);self.assertTrue(0<=u<ur<=1);self.assertTrue(0<=vb<vt<=1)
   # Same fixed top-left ornament size at two different window dimensions.
   for i in range(8):
    a=rows[i*41].split();b=rows[i*41+16].split()
    self.assertEqual(float(a[7])-float(a[5]),float(b[7])-float(b[5]))
    self.assertEqual(float(a[6])-float(a[8]),float(b[6])-float(b[8]))

 def test_registration_and_original_atlases(self):
  entries=ET.parse(T/'textures.xml').getroot();names=[e.get('name') for e in entries if e.get('name','').startswith('AurexaAtelier74_')]
  self.assertEqual(len(names),len(set(names)))
  meta=json.loads((T/'aurexa/atelier74/atlas.json').read_text());self.assertEqual(len(meta),9)
  for style,info in meta.items():
   with Image.open(T/'aurexa/atelier74'/f'{style}.png') as im:
    self.assertEqual(im.mode,'RGBA');self.assertGreaterEqual(min(im.size),1024)
   for part,n in [('Frame',25),('Tile',1),('Button',3),('Cradle',5)]:
    for index in range(n):self.assertIn(f'AurexaAtelier74_{style}_{part}_{index}',names)

 def test_native_hooks_and_layout(self):
  toolbar=(R/'source/indra/llui/lltoolbar.cpp').read_text()
  self.assertIn('button->setShape(rect)',toolbar);self.assertIn('mDockBaseRect = button->getRect()',toolbar)
  self.assertIn('mDockArtStyle!=premium',toolbar);self.assertIn('bounds,getDrawContext().mAlpha*mDockVisibility.amount',toolbar)
  glass=(R/'source/indra/llui/llaurexaglass.h').read_text();self.assertIn('AurexaPremium::panel(artStyle()',glass)
  button=(R/'source/indra/llui/llbutton.cpp').read_text();self.assertIn('AurexaAtelier::controlInk',button)
  login=(R/'source/indra/newview/llpanellogin.cpp').read_text();self.assertIn('AurexaAtelier::draw(AurexaGlass::artStyle(),"Frame",bounds',login)

if __name__=='__main__':unittest.main()
