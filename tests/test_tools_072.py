"""Native grid/reminder boundaries, Blender frame encoder, and XUI wiring."""
from pathlib import Path
import ast,math,tempfile,subprocess,unittest,uuid,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]
class Tools(unittest.TestCase):
 def test_native_grid_and_reminder_boundaries(self):
  src=r'''
#include "llaurexatoolspolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaToolsPolicy;assert(snap(100.13,100.,.25)==100.25);assert(snap(-.13,0.,.25)==-.25);assert(snap(1.,0.,0.)==1.);assert(snap(1.,0.,std::numeric_limits<double>::quiet_NaN())==1.);assert(!reminder(99,1000,15));assert(reminder(100,1000,15));assert(reminder(1000,1000,15));assert(!reminder(1600,1000,15));assert(!reminder(1000,0,15));}
'''
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'test.cpp').write_text(src);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(R/'source/indra/newview'),str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_actual_blender_encoder(self):
  tree=ast.parse((R/'blender_addon/aurexa_live_preview/animation.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='encode');scope=dict(math=math,uuid=uuid,ET=ET);exec(compile(ast.Module(body=[node],type_ignores=[]),'encoder','exec'),scope);encode=scope['encode']
  raw=encode({'mPelvis':(0.,0.,0.,1.)});self.assertEqual(ET.fromstring(raw).tag,'llsd');self.assertIn(b'AurexaAnimation',raw)
  for bad in [{},{'mPelvis':(0,0,math.nan,1)},{'mPelvis':(0,0,0,3)},{'mPelvis':(0,0,1)}]:
   with self.assertRaises(ValueError):encode(bad)
 def test_ui_controls_and_limits(self):
  import re
  nv=R/'source/indra/newview';tree=ET.parse(nv/'skins/default/xui/en/floater_aurexa_tools.xml');names={e.get('name') for e in tree.iter()};cpp=(nv/'llaurexatools.cpp').read_text()
  for name in re.findall(r'getChild<[^>]+>\("([^"]+)"\)',cpp):self.assertIn(name,names)
  for e in tree.iter():
   if e.tag=='button':self.assertLessEqual(int(e.get('left'))+int(e.get('width')),660)
  for name in ['settings.xml','settings_per_account.xml']:
   doc=ET.parse(nv/'app_settings'/name);keys=[e.text for e in doc.getroot().find('map') if e.tag=='key'];self.assertEqual(len(keys),len(set(keys)))
 def test_admin_js_syntax(self):
  html=(R/'Decoration-Shop/admin.html').read_text();js=html.split('<script>')[1].split('</script>')[0]
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'admin.js';p.write_text(js);subprocess.run(['node','--check',str(p)],check=True)
if __name__=='__main__':unittest.main()
