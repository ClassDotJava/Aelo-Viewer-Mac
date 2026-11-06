"""Shape validation, delayed environment requests and XUI wiring; no viewer build."""
from pathlib import Path
import ast, unittest, xml.etree.ElementTree as E
from test_contact_ui_083 import compile_run,ROOT,NV


class EaseOfUse(unittest.TestCase):
 def test_shape_validation_is_atomic_and_shape_only(self):
  compile_run(r'''
#include "llaurexashapeimportpolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaShapeImport;std::map<int,float> result;int ignored;std::string error;
 assert(allowedDocument("<linden_genepool><archetype/></linden_genepool>"));
 assert(!allowedDocument("<!DOCTYPE a SYSTEM 'file.xml'><a/>"));
 assert(!allowedDocument("<!ENTITY a 'x'>"));assert(!allowedDocument(std::string(1024*1024+1,'x')));
 std::vector<Parameter> entries={{33,.5f,true,0.f,1.f},{34,.25f,false,0.f,1.f},{80,1.f,true,0.f,1.f}};
 assert(validate(entries,result,ignored,error));assert(result.size()==2&&ignored==1&&!result.count(34));
 entries.push_back({33,.1f,true,0.f,1.f});assert(!validate(entries,result,ignored,error));assert(result.empty());
 entries={{33,.4f,true,0.f,1.f},{34,75.f,true,0.f,1.f}};
 assert(!validate(entries,result,ignored,error));assert(result.empty());
 entries={{33,std::numeric_limits<float>::quiet_NaN(),true,0.f,1.f}};assert(!validate(entries,result,ignored,error));
 entries={{34,.2f,false,0.f,1.f}};assert(!validate(entries,result,ignored,error));
 entries={{33,1.00001f,true,0.f,1.f}};assert(validate(entries,result,ignored,error)&&result[33]==1.f);
 entries.assign(4097,Parameter{33,.5f,true,0.f,1.f});assert(!validate(entries,result,ignored,error)&&result.empty());
}
''')

 def test_rapid_environment_selection_and_instant_transition(self):
  parsed=ast.parse((ROOT/'tests/test_environment_cycle.py').read_text())
  strings={n.targets[0].id:ast.literal_eval(n.value) for n in parsed.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str)}
  harness=strings['harness'].replace('enum {ENV_LOCAL,TRANSITION_DEFAULT};','enum {ENV_LOCAL,TRANSITION_DEFAULT,TRANSITION_FAST,TRANSITION_INSTANT};int transition=-1;')
  harness=harness.replace('void setSelectedEnvironment(int env,int){assert(env==ENV_LOCAL);++selected;}','void setSelectedEnvironment(int env,int t){assert(env==ENV_LOCAL);transition=t;++selected;}')
  harness+='\nstruct Settings {bool instant=true;bool getBOOL(const char*)const{return instant;}}gSavedSettings;\n'
  source=(NV/'llaurexaworkspace.cpp').read_text()
  def method(signature):
   start=source.index(signature);pos=source.index('{',start)+1;depth=1
   while depth:depth+=(source[pos]=='{')-(source[pos]=='}');pos+=1
   return source[start:pos]+'\n'
  checks=strings['checks'].replace('assert(e.writes==e.selected && !f.mApplyingPreset);','''assert(e.transition==LLEnvironment::TRANSITION_INSTANT);
 gSavedSettings.instant=false;f.selectPreset(0,"file");assert(e.transition==LLEnvironment::TRANSITION_FAST);
 assert(e.writes==e.selected && !f.mApplyingPreset);''')
  compile_run(harness+''.join(method(s) for s in ['void LLFloaterAurexaEnvironment::selectPreset(', 'void LLFloaterAurexaEnvironment::clearPresetSelection()', 'void LLFloaterAurexaEnvironment::useSharedLighting()', 'void LLFloaterAurexaEnvironment::cyclePreset('])+checks)

 def test_nearby_focus_uses_quick_duration_without_changing_object_or_flycam(self):
  source=(NV/'llagentcamera.cpp').read_text();start=source.index('void LLAgentCamera::setCameraPosAndFocusGlobal(')
  pos=source.index('{',start)+1;depth=1
  while depth:depth+=(source[pos]=='{')-(source[pos]=='}');pos+=1
  method=source[start:pos]
  compile_run(r'''
#include <cmath>
#include <algorithm>
#include <cassert>
using F32=float;using F64=double;using LLUUID=int;
template<class T>T llmin(T a,T b){return std::min(a,b);}template<class T>T llmax(T a,T b){return std::max(a,b);}
struct LLVector3d {
 double x=0,y=0,z=0;bool isExactlyZero()const{return x==0&&y==0&&z==0;}
 double magVecSquared()const{return x*x+y*y+z*z;}
 LLVector3d operator-(const LLVector3d& b)const{return{x-b.x,y-b.y,z-b.z};}
 LLVector3d operator*(int)const{return *this;}
};
struct Object {bool avatar=false;bool isAvatar()const{return avatar;}LLVector3d getRenderPosition(){return{};}int getRenderRotation(){return 0;}};
Object avatar{true},object{false};struct Objects {Object*findObject(int id){return id==1?&avatar:id==2?&object:nullptr;}}gObjectList;
struct Settings {bool responsive=true;bool getBOOL(const char*)const{return responsive;}}gSavedSettings;
struct Agent {LLVector3d getPosAgentFromGlobal(LLVector3d v){return v;}}gAgent;
namespace AeloFlycam {bool playing=false;bool active(){return playing;}}
enum {LOOKAT_TARGET_FOCUS};
struct LLAgentCamera {
 LLVector3d mFocusTargetGlobal{1,1,1},mCameraFocusOffsetTarget,mCameraFocusOffset;Object*mFocusObject=nullptr;
 bool mCameraAnimating=false,notified=false;F32 duration=-1;
 void notifyAurexaCameraInput(){notified=true;}void startCameraAnimation(){mCameraAnimating=true;}
 void setFocusObject(Object*p){mFocusObject=p;}void setAnimationDuration(F32 value){duration=value;}
 void setLookAt(int,Object*,LLVector3d={}){}void updateFocusOffset(){}
 void setCameraPosAndFocusGlobal(const LLVector3d&,const LLVector3d&,const LLUUID&);
};
'''+method+r'''
int main(){
 LLVector3d position{210,210,12},focus{200,200,10};
 LLAgentCamera quick;quick.setCameraPosAndFocusGlobal(position,focus,1);assert(quick.duration<=.121f&&quick.notified);
 gSavedSettings.responsive=false;LLAgentCamera legacy;legacy.setCameraPosAndFocusGlobal(position,focus,1);assert(legacy.duration==10.f&&!legacy.notified);
 gSavedSettings.responsive=true;LLAgentCamera prop;prop.setCameraPosAndFocusGlobal(position,focus,2);assert(prop.duration==10.f&&!prop.notified);
 AeloFlycam::playing=true;LLAgentCamera path;path.setCameraPosAndFocusGlobal(position,focus,1);assert(path.duration==10.f&&!path.notified);
}
''')

 def test_chat_navigation_and_import_controls(self):
  x=NV/'skins/default/xui/en';root=E.parse(x/'floater_im_container.xml').getroot()
  names=[e.get('name') for e in root.iter() if e.get('name')]
  for name in ('aurexa_chats','aurexa_friends','aurexa_groups','aurexa_find','aurexa_offer_tp','aurexa_directory','im_box_tab_container','conversations_list_panel'):
   self.assertEqual(names.count(name),1)
  self.assertEqual(root.find(".//panel[@name='aurexa_directory']").get('class'),'panel_people')
  shape=E.parse(x/'floater_aurexa_shape_import.xml').getroot()
  for e in shape:
   if e.get('top') and e.get('height'):self.assertLessEqual(int(e.get('top'))+int(e.get('height')),int(shape.get('height')))
  keys=[e.text for e in E.parse(NV/'app_settings/settings.xml').getroot().find('map').findall('key')]
  self.assertEqual(len(keys),len(set(keys)))
  self.assertIn('AurexaResponsiveZoom',keys);self.assertIn('AurexaInstantEnvironment',keys)
  self.assertTrue(any(e.get('parameter')=='aurexa_shape_import' for e in E.parse(x/'menu_viewer.xml').iter('menu_item_call.on_click')))

if __name__=='__main__':unittest.main()
