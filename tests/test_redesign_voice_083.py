from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
def registration_case(text):
 # Use the production class/Params/constructor, leaving out its GL draw method.
 start=text.index('class VoiceScalePreview final:public LLPanel {')
 declaration=text[start:text.index(' void draw() override',start)]+'};\n'
 return r'''
#include <cassert>
#include <map>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <typeindex>
namespace LLInitParam{template<class Derived,class Base>struct Block:Base{};}
struct LLPanel{struct Params{};explicit LLPanel(const Params&){};};
''' + declaration + r'''
// LLUICtrlFactory's registry identity is typeid(T::Params), shared across
// child registries. Distinct widget aliases must not reuse a parameter key.
struct Registry{
 std::map<std::type_index,std::string> names;
 template<class T>void add(const std::string& name){
  auto found=names.emplace(std::type_index(typeid(typename T::Params)),name);
  if(!found.second&&found.first->second!=name)throw std::logic_error("duplicate Params alias");
 }
};
struct InheritedPanel:LLPanel{explicit InheritedPanel(const Params& p):LLPanel(p){}};
int main(){
 static_assert(!std::is_same<VoiceScalePreview::Params,LLPanel::Params>::value,"XUI preview must own its Params type");
 static_assert(std::is_base_of<LLPanel::Params,VoiceScalePreview::Params>::value,"Keep the standard panel options");
 for(int reverse=0;reverse<2;++reverse){
  Registry r;
  if(reverse){r.add<VoiceScalePreview>("aurexa_voice_scale_preview");r.add<LLPanel>("panel");}
  else{r.add<LLPanel>("panel");r.add<VoiceScalePreview>("aurexa_voice_scale_preview");}
  r.add<LLPanel>("panel");r.add<VoiceScalePreview>("aurexa_voice_scale_preview");
  assert(r.names.size()==2);
  assert(r.names.at(typeid(LLPanel::Params))=="panel");
  assert(r.names.at(typeid(VoiceScalePreview::Params))=="aurexa_voice_scale_preview");
  bool rejected=false;try{r.add<InheritedPanel>("wrong_alias");}catch(const std::logic_error&){rejected=true;}assert(rejected);
 }
 VoiceScalePreview preview(VoiceScalePreview::Params{});(void)preview;
}
'''
class VoiceScale(unittest.TestCase):
 def test_xui_registration_has_distinct_params_in_both_startup_orders(self):
  text=(N/'llaurexavoiceindicator.cpp').read_text()
  self.assertIn('LLDefaultChildRegistry::Register<VoiceScalePreview> preview("aurexa_voice_scale_preview")',text)
  policy(registration_case(text))
 def test_independent_finite_scales(self):
  policy(r'''
#include "llaurexavoiceindicatorpolicy.h"
#include <cassert>
#include <limits>
int main(){using AurexaVoiceIndicatorPolicy::scale;assert(scale(true,.5,3)==.5&&scale(false,.5,3)==3);assert(scale(true,-3,1)==.5&&scale(false,1,9)==3);assert(scale(true,std::numeric_limits<double>::quiet_NaN(),1)==1);for(int i=0;i<1000;++i){double x=scale(true,i/100.,1);assert(x>=.5&&x<=3);}}
''')
 def test_voice_preferences_do_not_overlap(self):
  self.assertEqual(authored_collisions(N/'skins/default/xui/en/floater_aurexa_overhead.xml'),[])
if __name__=='__main__':unittest.main()
