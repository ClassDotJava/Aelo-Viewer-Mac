from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
N=Path(__file__).resolve().parents[1]/'source/indra/newview'
def selection_callback_case(text):
 start=text.index(' auto* list=getChild<LLScrollListCtrl>("checklist");',text.index('bool LLFloaterAurexaOnboarding::postBuild()'))
 callback=text[start:text.index(' return true;',start)]
 start=text.index('void LLFloaterAurexaOnboarding::refresh(){')
 refresh=text[start:text.index('void LLFloaterAurexaOnboarding::tool()',start)]
 return r'''
#include "llaurexaonboardingpolicy.h"
#include <algorithm>
#include <functional>
#include <map>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>
using S32=int;
template<class T>T llclamp(T value,T low,T high){return std::clamp(value,low,high);}
struct LLSD{
 int integer=0;std::string text;std::map<std::string,LLSD> fields;std::map<int,LLSD> elements;
 LLSD& operator[](const char* key){return fields[key];}LLSD& operator[](int key){return elements[key];}
 LLSD& operator=(int value){integer=value;return *this;}
 LLSD& operator=(const char* value){text=value;return *this;}
 S32 asInteger()const{return integer;}
};
struct LLView{void setVisible(bool){}};
struct LLUICtrl:LLView{};
struct LLTextBox:LLUICtrl{void setText(const std::string&){}};
struct LLButton:LLUICtrl{void setEnabled(bool){}void setLabel(const std::string&){}};
struct LLCheckBoxCtrl:LLUICtrl{void setValue(bool){}};
namespace AurexaRP{bool enabled(){return false;}}
namespace AurexaShopAccount{bool linked(){return false;}}
struct LLScrollListCtrl:LLUICtrl{
 bool commit=false;int selected=-1,commits=0;std::vector<LLSD> rows;
 std::function<void(LLUICtrl*,const LLSD&)> callback;
 void setCommitOnSelectionChange(bool value){commit=value;}
 void setCommitCallback(std::function<void(LLUICtrl*,const LLSD&)> value){callback=std::move(value);}
 void deleteAllItems(){rows.clear();selected=-1;}
 void addElement(const LLSD& row){rows.push_back(row);}
 LLSD* getFirstSelected(){return selected<0?nullptr:&rows.at(size_t(selected));}
 LLSD getSelectedValue(){return rows.at(size_t(selected))["value"];}
 void notify(){if(++commits>30)throw std::runtime_error("recursive selection callback");if(callback)callback(this,LLSD{});}
 void selectByValue(S32 step){selected=step;if(commit)notify();}
};
class LLFloaterAurexaOnboarding{
public:
 AurexaOnboardingPolicy::State mState;bool mLinked=false;int saved=0;
 LLScrollListCtrl checklistControl;LLTextBox text;LLButton button;LLCheckBoxCtrl check;LLView view;
 template<class T>T* getChild(const char*){
  if constexpr(std::is_same<T,LLScrollListCtrl>::value)return &checklistControl;
  else if constexpr(std::is_same<T,LLTextBox>::value)return &text;
  else if constexpr(std::is_same<T,LLButton>::value)return &button;
  else if constexpr(std::is_same<T,LLCheckBoxCtrl>::value)return &check;
  else return &view;
 }
 void save(){++saved;}
 void refresh();void setup();
};
void LLFloaterAurexaOnboarding::setup(){
''' + callback + '\n}\n' + refresh + r'''
int main(){try{
 LLFloaterAurexaOnboarding self;self.setup();self.refresh();
 if(self.checklistControl.rows.size()!=AurexaOnboardingPolicy::count||self.checklistControl.selected!=0||self.checklistControl.commits!=0||self.saved!=0)return 1;
 for(int i=0;i<100;++i)self.refresh();
 if(!self.checklistControl.commit||self.checklistControl.commits!=0||self.saved!=0)return 2;
 self.checklistControl.selectByValue(3);
 if(self.mState.step!=3||self.saved!=1||self.checklistControl.commits!=1||self.checklistControl.selected!=3)return 3;
 self.checklistControl.selectByValue(3);
 if(self.saved!=1||self.checklistControl.commits!=2)return 4;
 self.checklistControl.selectByValue(7);
 if(self.mState.step!=7||self.saved!=2||self.checklistControl.commits!=3)return 5;
 self.checklistControl.deleteAllItems();self.checklistControl.notify();
 if(self.mState.step!=7||self.saved!=2)return 6;
 self.refresh();if(self.checklistControl.selected!=7||self.checklistControl.rows.size()!=AurexaOnboardingPolicy::count)return 7;
 return 0;
}catch(const std::runtime_error&){return 8;}}
'''
class OptionalSetup(unittest.TestCase):
 def test_real_refresh_and_selection_callback_do_not_reenter(self):
  policy(selection_callback_case((N/'llaurexaonboarding.cpp').read_text()))
 def test_skip_complete_resume_and_corrupt_state(self):
  policy(r'''
#include "llaurexaonboardingpolicy.h"
#include <cassert>
int main(){using namespace AurexaOnboardingPolicy;State a;a.mark(false);assert(a.step==1&&a.done()==1);a.mark(true);assert(a.step==2&&a.skipped==2);State resumed=a;resumed.step=1;resumed.mark(false);assert(resumed.done()==2&&resumed.skipped==0);resumed.step=-20;resumed.completed=~0u;resumed.skipped=~0u;resumed.normalize();assert(resumed.step==0&&resumed.done()==count&&resumed.skipped==0);for(int i=0;i<count+10;++i)resumed.mark(true);assert(resumed.step==count-1);}
''')
 def test_responsive_ui_and_replay_target(self):
  self.assertEqual(authored_collisions(N/'skins/default/xui/en/floater_aurexa_onboarding.xml'),[])
  text=(N/'llaurexatheme.cpp').read_text();self.assertIn('AurexaOnboarding::open(true)',text)
if __name__=='__main__':unittest.main()
