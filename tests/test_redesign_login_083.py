from pathlib import Path
import array,json,unittest,wave,xml.etree.ElementTree as ET
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class LoginScenes(unittest.TestCase):
 def test_clock_caps_focus_reduced_and_resume(self):
  policy(r'''
#include "llaurexaloginanimationpolicy.h"
#include <cassert>
#include <cmath>
int main(){AurexaLoginAnimationPolicy::Clock c;assert(c.update(0,true,true)==0);assert(c.update(.01,true,true)==0);assert(c.update(.07,true,true)>0);const auto t=c.update(.08,false,true);assert(c.update(100,false,true)==t);assert(c.update(100.01,true,false)==t);assert(c.update(101,true,true)-t<.14);assert(c.update(NAN,true,true)==c.time());}
''')
 def test_original_loop_assets_and_poster_aliases(self):
  data=json.loads((N/'app_settings/aurexa_theme_manifests.json').read_text())
  aliases={e.get('name') for e in ET.parse(N/'skins/default/textures/textures.xml').getroot().iter('texture')}
  ids=set();total=0
  for key,theme in data['themes'].items():
   if not theme['premium']:continue
   scene=theme['login'];self.assertIn(scene['poster'],aliases);self.assertLessEqual(scene.get('max_fps',15),15)
   audio=scene.get('audio')
   if audio is None:
    self.assertNotIn('renderer',scene)
    continue
   self.assertNotIn(audio['uuid'],ids);ids.add(audio['uuid'])
   path=N/'app_settings'/audio['asset'];total+=path.stat().st_size
   with wave.open(str(path)) as wav:
    self.assertEqual((wav.getnchannels(),wav.getsampwidth(),wav.getframerate(),wav.getnframes()),(1,2,44100,352800))
    samples=array.array('h',wav.readframes(wav.getnframes()))
   self.assertLess(abs(samples[0]-samples[-1]),1000);self.assertLess(max(map(abs,samples)),10000)
  self.assertEqual(len(ids),12);self.assertLess(total,9*1024*1024)
 def test_login_preferences_have_no_authored_overlap(self):
  self.assertEqual(authored_collisions(N/'skins/default/xui/en/floater_aurexa_login_background.xml'),[])
if __name__=='__main__':unittest.main()
