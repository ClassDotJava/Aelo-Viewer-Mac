import unittest,subprocess,tempfile,json,xml.etree.ElementTree as E,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];NV=ROOT/'source/indra/newview'
class ExperienceTest(unittest.TestCase):
 def test_contact_response_is_bounded_and_converges(self):
  code='''#include "llaurexashoecontact.h"
#include <cassert>
#include <limits>
int main(){using AurexaShoeContact::advance;float x=0;for(int i=0;i<60;++i){float n=advance(x,.18f-x,0,.45f,.35f);assert(n>=x&&n<=.18f);x=n;}assert(x>.17f);assert(advance(.2f,0,0,.45f,.35f)==.2f);assert(advance(0,100,0,.45f,.35f)<=.45f);assert(advance(0,-100,0,.45f,.35f)>=-.3f);assert(advance(.2f,std::numeric_limits<float>::quiet_NaN(),0,.45f,.35f)==.2f);assert(advance(0,.2f,0,.45f,.1f)>advance(0,.2f,0,.45f,2.f));}'''
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'test.cpp').write_text(code);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(NV),str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_catalog_assets_and_audio_are_complete(self):
  cat=json.loads((ROOT/'Decoration-Shop/catalog.json').read_text());tex=NV/'skins/default/textures';entries={e.get('name'):e for e in E.parse(tex/'textures.xml').iter('texture')}
  for item in cat:
   if item['kind'] not in ['bundle','chat','theme','font_effect']:continue
   for frame in range(12):self.assertTrue((tex/entries['AurexaDecor_'+item['id']+'_'+str(frame)].get('file_name')).is_file())
   if item['kind']=='theme':
    for suffix in ['click','message']:
     with wave.open(str(NV/'app_settings/aurexa_audio'/('premium_'+item['collection']+'_'+suffix+'.wav'))) as w:
      self.assertEqual(w.getframerate(),44100);self.assertEqual(w.getnchannels(),1);self.assertGreater(w.getnframes(),1000)
 def test_settings_are_unique_and_control_names_exist(self):
  names=set()
  for name in ['settings.xml','settings_per_account.xml']:
   settings=E.parse(NV/'app_settings'/name).getroot().find('map');keys=[x.text for x in settings if x.tag=='key'];self.assertEqual(len(keys),len(set(keys)));names.update(keys)
  for node in E.parse(NV/'skins/default/xui/en/floater_aurexa_experience.xml').iter():
   if node.get('control_name'):self.assertIn(node.get('control_name'),names)
 def test_upload_limits_and_premium_keys_are_separate(self):
  text=(ROOT/'Decoration-Shop/server.py').read_text();self.assertIn('if kind not in ART_KINDS',text)
  ui=(NV/'llaurexachatfont.h').read_text();self.assertNotIn('owned',ui);self.assertNotIn('AurexaShop',ui)
if __name__=='__main__':unittest.main()
