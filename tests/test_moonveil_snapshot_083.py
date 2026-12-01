"""Snapshot routes, actual subject filtering/input, and Moonveil assets. No viewer build."""
import build_test_support
import json,os,struct,unittest,xml.etree.ElementTree as E
from pathlib import Path
from test_contact_ui_083 import ROOT,NV,compile_run

class SnapshotMoonveil(unittest.TestCase):
 @unittest.skipUnless(os.name=='nt','MSVC source harness')
 def test_cutout_invalidates_shared_batches_and_flushes_before_export(self):
  src=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8');a=src.index('void rebuildSubjects(');code=src[a:src.index('class PhotoPreview',a)]
  compile_run(r'''
#include <cassert>
#include <set>
#include <vector>
using S32=int;
struct LLSpatialGroup {enum {GEOM_DIRTY=1};bool dead=false;int state=0,builds=0;
 bool isDead(){return dead;}void setState(int value){state|=value;}void rebuildGeom(){assert(state&GEOM_DIRTY);++builds;}
};
struct LLDrawable {enum EDrawableFlags{REBUILD_ALL=7};LLSpatialGroup* group=nullptr;LLSpatialGroup* getSpatialGroup(){return group;}};
struct LLViewerObject {bool dead=false;LLDrawable* mDrawable=nullptr;bool isDead(){return dead;}};
struct Objects {std::vector<LLViewerObject*> list;S32 getNumObjects(){return S32(list.size());}LLViewerObject* getObject(int i){return list[i];}}gObjectList;
struct Pipeline {int drawables=0,groups=0;void markRebuild(LLDrawable*,LLDrawable::EDrawableFlags){++drawables;}void markRebuild(LLSpatialGroup*){++groups;}}gPipeline;
'''+code+r'''
int main(){
 LLSpatialGroup shared,deadGroup;deadGroup.dead=true;LLDrawable a{&shared},b{&shared},dead{&deadGroup};
 LLViewerObject first{false,&a},second{false,&b},third{false,&dead},unloaded,removed{true,&a};
 gObjectList.list={&first,&second,&third,&unloaded,&removed,nullptr};rebuildSubjects();
 assert(shared.state==LLSpatialGroup::GEOM_DIRTY&&shared.builds==0&&gPipeline.groups==1&&gPipeline.drawables==3);
 shared.state=0;rebuildSubjects(true);assert(shared.state==LLSpatialGroup::GEOM_DIRTY&&shared.builds==1&&deadGroup.builds==0&&gPipeline.groups==2);
}
''')

 @unittest.skipUnless(os.name=='nt','MSVC policy harness')
 def test_keyboard_mode_ignores_controller_and_movement_requires_opt_in(self):
  compile_run(r'''
#include "llaeloflycampolicy.h"
#include <cassert>
int main(){using AeloFlycamPolicy::inputSources;
 for(bool navigation:{false,true})for(bool focused:{false,true})for(const char* device:{"keyboard","controller","unknown"}){
  auto s=inputSources(navigation,focused,device);assert(!(s.keyboard&&s.controller));
  if(!navigation||!focused)assert(!s.keyboard&&!s.controller);
  else if(std::string(device)=="controller")assert(s.controller&&!s.keyboard);
  else assert(s.keyboard&&!s.controller);
 }
}
''')
  settings=E.parse(NV/'app_settings/settings.xml').getroot().find('map');nodes=list(settings)
  value=nodes[next(i+1 for i,n in enumerate(nodes) if n.tag=='key' and n.text=='AeloFlycamInputDevice')]
  parts=list(value);values={parts[i].text:parts[i+1].text for i in range(0,len(parts),2)}
  self.assertEqual(values['Value'],'keyboard')
  studio=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  opening=studio[studio.index('void LLFloaterAeloPhotoStudio::onOpen('):studio.index('void LLFloaterAeloPhotoStudio::restoreSession(')]
  self.assertLess(opening.index('gAgentCamera.capturePhotoView()'),opening.index('AeloFlycam::start(false,true)'))
  self.assertIn('AeloFlycam::setNavigation(false)',opening)

 def test_every_changed_payload_is_in_guarded_overlay(self):
  manifest=json.loads((ROOT/'source-lock.json').read_text(encoding='utf-8'))
  import sys
  if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
  from aelo_theme_update import digest
  payload=manifest['prepared_083_themes_sha256']
  self.assertTrue(manifest['viewer_upstream_sha256'].keys() <= payload.keys())
  for name,expected in payload.items():
   self.assertEqual(digest(ROOT/'source'/name),expected,name)

 @unittest.skipUnless(os.name=='nt','MSVC source harness')
 def test_world_picker_retains_full_scene_until_rigged_hit_and_always_reapplies_filter(self):
  src=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8');a=src.index('bool LLFloaterAeloPhotoStudio::pickSubject(');code=src[a:src.index('void LLFloaterAeloPhotoStudio::startFraming(',a)]
  compile_run(r'''
#include <cassert>
#include <memory>
#include <string>
using S32=int;using MASK=int;bool choosingSubject=false;
struct LLViewerObject {
 bool attachment=false;LLViewerObject* avatar=nullptr;
 bool isAttachment(){return attachment;}LLViewerObject* getAvatar(){return avatar;}
};
struct LLCheckBoxCtrl {bool value=false;void setValue(bool v){value=v;}};
struct Pick {std::shared_ptr<LLViewerObject> object;auto getObject()const{return object;}};
struct Window {
 Pick result;
 Pick pickImmediate(int,int,bool transparent,bool rigged){assert(choosingSubject&&transparent&&rigged);return result;}
}window;
Window* gViewerWindow=&window;
struct LLFloaterAeloPhotoStudio {
 bool mSession=true,accept=true,lastExclude=false;int mSubjectPick=0,reapplied=0;
 LLViewerObject* last=nullptr;LLCheckBoxCtrl cutout;
 bool pickSubject(S32,S32,MASK);
 bool addSubject(LLViewerObject* o,bool exclude,bool update){assert(!update&&!choosingSubject);last=o;lastExclude=exclude;return accept;}
 template<class T>T* getChild(const char*){return &cutout;}
 void status(const std::string&){}void selectPage(const std::string& page){assert(page=="output");}
 void isolate(){assert(!choosingSubject);++reapplied;}
};
'''+code+r'''
int main(){
 LLFloaterAeloPhotoStudio studio;assert(!studio.pickSubject(1,2,0));
 auto avatar=std::make_shared<LLViewerObject>(),hat=std::make_shared<LLViewerObject>();
 hat->attachment=true;hat->avatar=avatar.get();window.result.object=hat;
 studio.mSubjectPick=1;choosingSubject=true;assert(studio.pickSubject(1,2,0));
 assert(studio.last==avatar.get()&&!studio.lastExclude&&studio.cutout.value&&studio.reapplied==1&&!choosingSubject&&!studio.mSubjectPick);
 studio.mSubjectPick=2;choosingSubject=true;studio.pickSubject(1,2,0);
 assert(studio.last==hat.get()&&studio.lastExclude&&studio.reapplied==2);
 studio.accept=false;studio.cutout.value=false;studio.mSubjectPick=1;choosingSubject=true;studio.pickSubject(1,2,0);
 assert(studio.reapplied==3&&!studio.cutout.value&&!choosingSubject);
 window.result.object.reset();studio.mSubjectPick=1;choosingSubject=true;studio.pickSubject(1,2,0);
 assert(studio.reapplied==4&&!choosingSubject&&!studio.mSubjectPick);
}
''')

 @unittest.skipUnless(os.name=='nt','MSVC source harness')
 def test_keep_list_exclusions_and_attachments_use_actual_filter(self):
  src=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8');a=src.index('bool AeloPhoto::hideObject(');code=src[a:src.index('bool AeloPhoto::pickSubject(',a)]
  compile_run(r'''
#include <cassert>
#include <set>
struct LLViewerObject {
 int id;bool attachment=false;LLViewerObject* parent=nullptr;LLViewerObject* avatar=nullptr;
 explicit LLViewerObject(int value):id(value){}virtual ~LLViewerObject()=default;
 int getID()const{return id;}LLViewerObject* getParent(){return parent;}
 LLViewerObject* getRootEdit(){auto* p=this;while(p->parent&&!p->parent->isAvatar())p=p->parent;return p;}
 bool isAttachment(){return attachment;}bool isAvatar(){return id==1||id==2;}
 LLViewerObject* getAvatar(){return avatar;}
};
bool studioActive=false,isolating=false,keepAttachments=true,choosingSubject=false;std::set<int> subjects,excludedSubjects;
namespace AurexaVisibility {bool active(){return false;}bool hidden(LLViewerObject*){return false;}}
namespace AeloPhoto {bool hideObject(LLViewerObject*);}
'''+code+r'''
int main(){
 using AeloPhoto::hideObject;LLViewerObject self(1),other(2),world(3),part(4),hat(5),rigged(6);
 part.parent=&world;hat.attachment=true;hat.parent=&self;hat.avatar=&self;
 rigged.attachment=true;rigged.avatar=&self;
 assert(!hideObject(&world));studioActive=isolating=true;subjects.insert(1);
 assert(!hideObject(&self)&&!hideObject(&hat)&&!hideObject(&rigged));assert(hideObject(&other)&&hideObject(&world));
 subjects.insert(3);assert(!hideObject(&world)&&!hideObject(&part));
 excludedSubjects.insert(4);assert(hideObject(&part)&&!hideObject(&world));
 excludedSubjects.insert(5);assert(hideObject(&hat)&&!hideObject(&self));excludedSubjects.clear();
 keepAttachments=false;assert(hideObject(&hat)&&hideObject(&rigged)&&!hideObject(&self));
 subjects.insert(5);assert(!hideObject(&hat)); // explicitly retained attachment overrides the broad attachment switch
 subjects.insert(6);excludedSubjects.insert(1);assert(hideObject(&self)&&hideObject(&hat)&&hideObject(&rigged));
 excludedSubjects.clear();subjects.clear();assert(hideObject(&self)&&hideObject(&world));
 choosingSubject=true;assert(!hideObject(&self)&&!hideObject(&world));choosingSubject=false;
 isolating=false;assert(!hideObject(&self)&&!hideObject(&world));assert(!hideObject(nullptr));
}
''')

 @unittest.skipUnless(os.name=='nt','MSVC source harness')
 def test_keyboard_routing_respects_typing_focus_and_modifiers(self):
  src=(NV/'llaeloflycam.cpp').read_text(encoding='utf-8');a=src.index('bool AeloFlycam::handlesKey(');code=src[a:src.index('bool AeloFlycam::beginWorldLook(',a)]
  compile_run(r'''
#include <cassert>
#include <initializer_list>
using KEY=int;using MASK=int;constexpr int MASK_CONTROL=1,MASK_ALT=2,KEY_LEFT=256,KEY_RIGHT=257,KEY_UP=258,KEY_DOWN=259;
bool running=false,navigation=false,accept=true;bool acceptsCameraInput(){return accept;}
namespace AeloFlycam {bool handlesKey(KEY,MASK);bool navigating(){return running&&navigation;}}
'''+code+r'''
int main(){using AeloFlycam::handlesKey;assert(!handlesKey('W',0));running=true;assert(!handlesKey('W',0));navigation=true;
 for(int key:{int('W'),int('A'),int('S'),int('D'),int('Q'),int('E'),int('R'),int('F'),KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN}){
  assert(handlesKey(key,0));assert(!handlesKey(key,MASK_CONTROL));assert(!handlesKey(key,MASK_ALT));
  accept=false;assert(!handlesKey(key,0));accept=true;
 }
 assert(!handlesKey('X',0));assert(!handlesKey(' ',0));
}
''')

 def test_snapshot_routes_and_scrollable_keep_list(self):
  commands=E.parse(NV/'app_settings/commands.xml').getroot()
  self.assertEqual(commands.find("command[@name='snapshot']").get('execute_parameters'),'aelo_photo_studio')
  self.assertEqual(commands.find("command[@name='view']").get('execute_parameters'),'camera')
  fly=E.parse(NV/'skins/default/xui/en/floater_aelo_flycam.xml').getroot();self.assertIsNone(fly.find(".//*[@name='look_pad']"))
  studio=E.parse(NV/'skins/default/xui/en/floater_aelo_photo_studio.xml').getroot()
  for name in ['keep_self','keep_attachments','subject_list','pick_subject','exclude_subject','remove_subject','scene_setup','standard_snapshot']:
   self.assertIsNotNone(studio.find(".//*[@name='"+name+"']"),name)
  self.assertEqual(studio.find(".//*[@name='keep_self']").get('initial_value'),'false')
  toolbar=E.parse(NV/'app_settings/toolbars-aurexa-moonveil.xml').getroot()
  names=[n.get('name') for n in toolbar.iter('command')];self.assertEqual(len(names),len(set(names)))
  self.assertTrue(set(names)<={n.get('name') for n in commands})
  self.assertIsNotNone(toolbar.find("bottom_toolbar/command[@name='snapshot']"))
  entries={e.get('name'):e.get('file_name') for e in E.parse(NV/'skins/default/textures/textures.xml').getroot()}
  for command in names:
   for prefix in ['AurexaDock_','AurexaGlyph_']:
    self.assertIn(prefix+command,entries)
    self.assertTrue((NV/'skins/default/textures'/entries[prefix+command]).is_file())

 @unittest.skipUnless(os.name=='nt','MSVC source harness')
 def test_free_mouse_uses_deltas_and_releases_on_focus_loss(self):
  src=(NV/'llaeloflycam.cpp').read_text(encoding='utf-8');a=src.index('bool beforeCursorHidden=false;');code=src[a:src.index('FreeLook* worldLook=nullptr;',a)]
  compile_run(r'''
#include <cassert>
using S32=int;using F32=float;using MASK=int;
struct LLPanel {
 struct Params{};explicit LLPanel(const Params&){}virtual ~LLPanel()=default;
 virtual bool handleHover(S32,S32,MASK){return false;}
 virtual bool handleMouseDown(S32,S32,MASK){return false;}virtual bool handleRightMouseDown(S32,S32,MASK){return false;}
 virtual bool handleMouseUp(S32,S32,MASK){return false;}virtual bool handleRightMouseUp(S32,S32,MASK){return false;}
 virtual bool handleScrollWheel(S32,S32,S32){return false;}virtual void onMouseCaptureLost(){}
};
struct Focus {void* capture=nullptr;void* getMouseCapture(){return capture;}}gFocusMgr;
struct Window {
 int dx=0,dy=0,warps=0;bool hidden=false,clipped=false,released=false;
 Window* getWindow(){return this;}void setMouseClipping(bool value){clipped=value;}void releaseMouse(){released=true;}
 int getCurrentMouseDX(){return dx;}int getCurrentMouseDY(){return dy;}
 void moveCursorToCenter(){++warps;dx=dy=0;}void hideCursor(){hidden=true;}void showCursor(){hidden=false;}
}window;
Window* gViewerWindow=&window;bool accept=true;bool acceptsCameraInput(){return accept;}
int looks=0;float lastX=0,lastY=0;
namespace AeloPhoto {void pause(){}}
namespace AeloFlycam {
 bool active(){return true;}void setMouseLook(bool enabled){if(!enabled)gFocusMgr.capture=nullptr;}
 void look(float x,float y){++looks;lastX=x;lastY=y;}void orbit(float,float,float){}
}
'''+code+r'''
int main(){
 FreeLook capture(LLPanel::Params{});gFocusMgr.capture=&capture;
 window.dx=10;window.dy=-4;assert(capture.handleHover(800,500,0));assert(looks==1&&lastX==10&&lastY==-4&&window.hidden);
 // Absolute cursor position can remain off-center when warping is disabled.
 capture.handleHover(900,500,0);assert(looks==1);assert(window.warps==1&&window.clipped);
 accept=false;capture.handleHover(900,500,0);assert(gFocusMgr.capture==nullptr);
 capture.onMouseCaptureLost();assert(!window.hidden&&!window.clipped&&window.released);
}
''')

 def test_every_moonveil_item_has_all_native_frames_and_web_preview(self):
  textures=NV/'skins/default/textures';entries={e.get('name'):e.get('file_name') for e in E.parse(textures/'textures.xml').getroot()}
  catalog=ROOT/'Decoration-Shop/catalog.json';has_web_catalog=catalog.is_file()
  # The Mac source kit intentionally excludes the hosted backend and its previews.
  if not has_web_catalog:catalog=ROOT/'tests/fixtures/moonveil-catalog-083.json'
  items=[i for i in json.loads(catalog.read_text(encoding='utf-8')) if i.get('collection')=='moonveil']
  self.assertEqual({i['kind'] for i in items},{'banner','border','card','frame','nametag','font_effect','theme','bundle','chat','text_effect','sticker'})
  ids={i['id'] for i in items};bundle=next(i for i in items if i['kind']=='bundle');self.assertTrue(set(bundle['components'].values())<=ids)
  for item in items:
   if has_web_catalog:self.assertTrue((ROOT/'Decoration-Shop/previews'/(item['id']+'.png')).is_file())
   if item["kind"]=="sticker":
    self.assertIn("AurexaSticker_"+item["id"],entries);continue
   for frame in range(12):
    name='AurexaDecor_'+item['id']+'_'+str(frame);self.assertIn(name,entries)
    self.assertTrue((textures/entries[name]).is_file(),name)
  for name,path in entries.items():
   if 'moonveil' in name.lower():self.assertTrue((textures/path).is_file(),name)
  gallery=E.parse(NV/'skins/default/xui/en/floater_aurexa_theme.xml').getroot()
  # The unified gallery lists Moonveil from the collection themes.
  self.assertIsNotNone(gallery.find(".//scroll_container[@name='theme_grid_scroll']"))
  self.assertIn('Theme{"moonveil", "Moonveil"',(ROOT/'source/indra/llui/llaeloappearance.h').read_text(encoding='utf-8'))

 @unittest.skipUnless(os.name=='nt','MSVC portable glyph harness')
 def test_moonveil_glyph_ink_is_distinct_bounded_and_still_when_reduced(self):
  header=str(ROOT/'source/indra/llrender/llaurexatextfx.h').replace('\\','/')
  compile_run('#include "'+header+'"\n'+r'''
#include <cassert>
int main(){using namespace AurexaTextFX;auto s=make("moonveil",1.f,1.f,true,true);assert(s.kind==Kind::Moonveil);
 auto a=ink(s,4,8);s.time=4.f;auto b=ink(s,4,8);assert(a!=b);
 for(float v:a)assert(v>=0&&v<=1);s.motion=false;auto c=ink(s,4,8);s.time=100.f;assert(c==ink(s,4,8));
 AuraMesh mesh;for(int i=0;i<500;++i)appendAura(mesh,s,0,16,10,0,1.f,i);assert(mesh.count==0);
 s.motion=true;for(int i=0;i<500;++i)appendAura(mesh,s,0,16,10,0,1.f,i);assert(mesh.count>0&&mesh.count<=MaxAuraVertices&&mesh.particles<=MaxAuraParticles);
}
''')

if __name__=='__main__':unittest.main()
