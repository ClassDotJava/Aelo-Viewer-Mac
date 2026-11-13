"""HUD layout/animation and manifest contracts; no viewer build."""
from pathlib import Path
import json,unittest,xml.etree.ElementTree as E
from test_roleplay_stickers_083 import policy
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class HUD(unittest.TestCase):
 def test_fill_and_reduced_motion_are_bounded(self):
  policy(r'''
#include "llaurexarphudpolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaRPHUDPolicy;assert(fraction(-1)==0&&fraction(101)==1&&fraction(std::numeric_limits<double>::quiet_NaN())==0);assert(segments(0)==0&&segments(100)==12);assert(tween(10,20,0,false)==10&&tween(10,20,1,true)==20);for(int i=0;i<100;++i){double t=tween(10,20,i*.01,false);assert(t>=10&&t<=20);}assert(pulse(1,30,2,true)==1&&pulse(80,30,2,false)==1);}
''')
 def test_layout_fits_1080p_and_4k_at_scaled_ui(self):
  policy(r'''
#include "llaurexarphudpolicy.h"
#include <cassert>
int main(){using namespace AurexaRPHUDPolicy;for(int width:{1920,3840})for(double ui:{1.,1.5,2.})for(double scale:{.5,1.,2.})for(bool h:{false,true})for(bool compact:{false,true}){int w=int(width/ui),height=int((width==1920?1080:2160)/ui);int cols=std::clamp(int(w/scale/(compact?56:272)),1,4);auto logical=size(h,compact,1.,cols);double effective=fit(scale,w,height,logical);auto box=size(h,compact,effective,cols);assert(box.width<=w&&box.height<=height);}}
''')
 def test_all_premium_manifests_have_motion_and_static_fallback(self):
  data=json.loads((N/'app_settings/aurexa_theme_manifests.json').read_text())
  premium=[row for row in data['themes'].values() if row['premium']]
  self.assertGreaterEqual(len(premium),12)
  self.assertIn('contact_sheet',{row['id'] for row in premium})
  for row in premium:
   login=row['login']
   self.assertTrue(login['poster'])
   self.assertTrue(login.get('static_fallback',True));self.assertTrue(login.get('pause_unfocused',True))
   self.assertLessEqual(login.get('max_fps',15),15)
   self.assertIn(row['hud']['frame_style'],['organic','glossy','block'])
  controls=E.parse(N/'app_settings/settings_per_account.xml').getroot()
  self.assertIn('AurexaRPHUDOpacity',[n.text for n in controls.iter('key')])
  E.parse(N/'skins/default/xui/en/floater_aurexa_roleplay.xml')
if __name__=='__main__':unittest.main()
