import unittest,tempfile,subprocess,xml.etree.ElementTree as E
from pathlib import Path
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class CompletionTests(unittest.TestCase):
 def test_decorations_cannot_override_local_theme_or_chat_choice(self):
  code=r'''#include "llaurexaexperiencepolicy.h"
#include <cassert>
int main(){using namespace AurexaExperiencePolicy;
 for(const auto* kind:{"banner","border","card","frame","nametag","font_effect","bundle"}){
  assert(!activateSlot("theme",kind,"decoration","previous_theme"));
  assert(!activateSlot("chat",kind,"decoration","previous_chat"));
 }
 assert(activateSlot("theme","theme","new_theme","new_theme"));
 assert(activateSlot("chat","chat","new_chat","new_chat"));
 assert(!activateSlot("theme","chat","new_chat","new_chat"));
 assert(!activateSlot("chat","theme","new_theme","new_theme"));
 assert(!activateSlot("theme","theme","",""));
 assert(!activateSlot("theme","theme","requested","different"));
 assert(notifyIncoming(true,false,false,false));
 assert(!notifyIncoming(false,false,false,false));
 assert(!notifyIncoming(true,true,false,false));
 assert(!notifyIncoming(true,false,true,false));
 assert(!notifyIncoming(true,false,false,true));
}'''
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'test.cpp').write_text(code);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(N),str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_notification_is_attached_to_delivery_not_history_rendering(self):
  history=(N/'llchathistory.cpp').read_text();self.assertNotIn('AurexaShop::notifyChat()',history)
  model=(N/'llimview.cpp').read_text();start=model.index('void LLIMModel::processAddingMessage(');end=model.index('LLIMModel::LLIMSession* LLIMModel::addMessageSilently(',start)
  body=model[start:end];self.assertIn('AurexaExperiencePolicy::notifyIncoming',body);self.assertEqual(body.count('AurexaShop::notifyChat()'),1)
  self.assertLess(body.index('if (!session)'),body.index('AurexaShop::notifyChat()'))
 def test_bloom_controls_do_not_overlap(self):
  tree=E.parse(N/'skins/default/xui/en/floater_aurexa_experience.xml');check=tree.find(".//check_box[@name='RenderGlow']");slider=tree.find(".//slider[@name='RenderGlowStrength']")
  self.assertLessEqual(int(check.get('left'))+int(check.get('width'))+8,int(slider.get('left')))
 def test_shop_response_must_match_request_and_avatar(self):
  text=(N/'llaurexashop.cpp').read_text();callback=text[text.index('fetch(base,path,mToken,data,'):text.index('void LLFloaterAurexaShop::result')]
  self.assertIn('LLUUID(answer["avatar"].asString())!=agent',callback)
  self.assertIn('activateSlot("theme",data["kind"]',callback);self.assertIn('activateSlot("chat",data["kind"]',callback)
  result=text[text.index('void LLFloaterAurexaShop::result'):];self.assertNotIn('setBOOL("AurexaUsePremiumTheme",true)',result)
 def test_color_fringe_uses_master_strength(self):
  shader=(N/'app_settings/shaders/class1/deferred/postDeferredTonemap.glsl').read_text();delta=next(line for line in shader.splitlines() if 'vec2 delta=' in line and 'aurexa_fx' in line)
  self.assertIn('aurexa_grade.x',delta)
 def test_studio_refreshes_on_reopen_and_explains_failed_saves(self):
  text=(N/'llaurexaexperience.cpp').read_text();body=text[text.index('void LLFloaterAurexaExperience::onOpen'):text.index('bool LLFloaterAurexaExperience::postBuild')]
  self.assertIn('refresh()',body);self.assertIn('AurexaMusicMode',body)
  for message in ['Enter a name','32 saved looks','Choose a saved look','no Color lab changes']:self.assertIn(message,text)
if __name__=='__main__':unittest.main()
