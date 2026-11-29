from pathlib import Path
import re,subprocess,tempfile,unittest,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview';X=N/'skins/default/xui/en'
class Workspace(unittest.TestCase):
 def test_events_and_tools_bindings(self):
  cpp=(N/'llaurexatools.cpp').read_text()
  for filename in ['floater_aurexa_tools.xml','floater_aurexa_avatar_tools.xml','floater_aurexa_decorate.xml']:
   root=E.parse(X/filename).getroot();names=[e.get('name') for e in root.iter() if e.get('name') and e.tag!='scroll_list.columns'];self.assertEqual(len(names),len(set(names)))
   for name in re.findall(r'getChild<[^>]+>\("([^"]+)"\)',cpp):self.assertIn(name,names)
   for name in ['opens','ends','booths','setup']:self.assertIn('date_'+name,names)
 def test_navigation(self):
  bindings=[e.get('parameter') for e in E.parse(X/'menu_viewer.xml').iter('menu_item_call.on_click')]
  for name in ['aurexa_tools','aurexa_avatar_tools','aelo_decor_grid']:self.assertIn(name,bindings)
  for filename in ['panel_preferences_aurexa_region.xml','panel_preferences_alerts.xml']:self.assertTrue(any(e.get('control_name')=='AurexaRegionArrivals' for e in E.parse(X/filename).iter()))
 def test_motion_contact_and_reminders(self):
  code=r'''
#include "llaurexaoverhead.h"
#include "llaurexatoolspolicy.h"
#include "llaurexashoecontact.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaChat;
 float offset=arrivalOffset(0,false),alpha=arrivalAlpha(0);
 for(int i=1;i<=400;i++){float t=i/1000.f;float o=arrivalOffset(t,false),a=arrivalAlpha(t);assert(o<=offset&&o>=0);assert(a>=alpha&&a<=1);assert(arrivalOffset(t,true)==0);offset=o;alpha=a;}
 assert(offset==0&&alpha==1);assert(arrivalAlpha(-1)==0);
 for(float gap:{12.f,18.f,36.f}){auto box=overheadLayout(120,20,200,40,gap);assert(box.speech_bottom-.35f*arrivalOffset(0,false)-7>box.name_height);}
 assert(AurexaToolsPolicy::reminder(100000,704800,10080));assert(!AurexaToolsPolicy::reminder(99999,704800,10080));assert(!AurexaToolsPolicy::reminder(705400,704800,10080));
 assert(AurexaShoeContact::sampleFoot(.01f,.25f,-.4f,-.4f)==0);assert(AurexaShoeContact::sampleFoot(.25f,.01f,-.4f,-.4f)==1);assert(AurexaShoeContact::sampleFoot(1.f,1.f,0.f,0.f)==-1);assert(AurexaShoeContact::sampleFoot(.01f,.25f,-1.1f,-1.1f)==-1);assert(AurexaShoeContact::sampleFoot(.01f,.25f,.8f,.8f)==-1);assert(AurexaShoeContact::sampleFoot(.01f,.25f,std::numeric_limits<float>::quiet_NaN(),0.f)==-1);
 float hover=0.f;for(int i=0;i<40;i++)hover=AurexaShoeContact::advance(hover,.2f-hover,0.f,.5f,.4f);assert(hover>.19f&&hover<=.2f);
}
'''
  self.compile_run(code)
 def compile_run(self,code):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'test.cpp').write_text(code);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(N),str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_inventory_pending_retry(self):
  source=(N/'llfloateraurexa.cpp').read_text();draw=source[source.index('void LLFloaterAurexa::draw()'):]
  code=r'''
#include <cassert>
#include <string>
using F64=double;struct LLFrameTimer{static double now;static double getTotalSeconds(){return now;}};double LLFrameTimer::now=0;
struct LLUUID{bool valid;bool notNull()const{return valid;}};namespace LLFolderType{enum EType{FT_INBOX};}
struct Inventory{bool ready=false,inbox=false;bool isInventoryUsable(){return ready;}LLUUID findCategoryUUIDForType(LLFolderType::EType){return {inbox};}}gInventory;
struct LLInventoryModelBackgroundFetch{int fetches=0;static LLInventoryModelBackgroundFetch&instance(){static LLInventoryModelBackgroundFetch x;return x;}void start(LLUUID){++fetches;}};
struct LLTextBox{std::string text;void setText(const std::string&s){text=s;}};
struct Side{int initialized=0,opened=0;void initInventoryViews(){++initialized;}void openInbox(){++opened;}};
struct LLFloaterSidePanelContainer{void draw(){}};
struct LLFloaterAurexa:LLFloaterSidePanelContainer{Side side;Side*mInventory=&side;bool mAwaitingInventory=true,mPendingInbox=true;double mNextReady=0;int applied=0;LLTextBox status;template<class T>T*getChild(const char*){return &status;}void applyOpenRequest(){++applied;}void draw();};
'''+draw+r'''
int main(){LLFloaterAurexa w;w.draw();assert(w.side.initialized==0);gInventory.ready=true;LLFrameTimer::now=.5;w.draw();assert(w.side.initialized==1&&w.applied==1&&w.mPendingInbox);for(int i=0;i<1000;i++)w.draw();assert(w.side.initialized==1);gInventory.inbox=true;LLFrameTimer::now=1;w.draw();assert(!w.mPendingInbox&&w.side.opened==1);LLFrameTimer::now=100;w.draw();assert(w.side.opened==1&&w.applied==1);}
'''
  self.compile_run(code)
if __name__=='__main__':unittest.main()
