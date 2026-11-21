"""Photo math, upload authorization and authored-layout regressions. No viewer build."""
from pathlib import Path
import itertools,os,unittest,xml.etree.ElementTree as ET
from test_contact_ui_083 import ROOT,NV,compile_run

UI=NV/'skins/default/xui/en'

def authored_collisions(path):
    root=ET.parse(path).getroot();result=[]
    tags={'text','button','check_box','spinner','slider','line_editor','combo_box','text_editor','scroll_list'}
    for parent in root.iter():
        nodes=[]
        for node in parent:
            if node.tag not in tags or node.get('visible')=='false':continue
            # Background buttons intentionally contain their card labels and stars.
            if node.tag=='button' and (node.get('name','').startswith(('page_','choose_'))):continue
            try:x,y,w,h=[int(node.get(k,'')) for k in ('left','top','width','height')]
            except ValueError:continue
            if min(w,h)>0:nodes.append((node,(x,y,x+w,y+h)))
        for (a,ra),(b,rb) in itertools.combinations(nodes,2):
            # Creator's different tool pages reuse this row and action positions.
            # page() sets visibility for one group at a time; these are alternatives.
            conditional={'name_label','project_name','saved_names','pattern_label','pattern','alignment','photo_guides'}
            actions={('action_0','upload_image'),('action_1','upload_model'),('action_1','upload_bulk_mesh'),('action_2','upload_sound'),('action_3','upload_animation')}
            pair=(a.get('name'),b.get('name'))
            if parent.get('name')=='creator_detail' and (set(pair)<=conditional or pair in actions or pair[::-1] in actions):continue
            if parent.get('name')=='tidy_panel':
                # Smart Tidy's stage controls reuse the same rows. Compare
                # controls within each stage and any controls shared by stages.
                groups = (
                    {'tidy_mode','tidy_preview','tidy_quick','tidy_cleanup','tidy_autorun'},
                    {'tidy_group_approve','tidy_group_skip','tidy_group_change','tidy_group_details','tidy_group_auto'},
                    {'tidy_autopilot','tidy_rule_pause','tidy_rule_edit','tidy_rule_add','tidy_rule_export','tidy_rule_import'},
                    {'tidy_undo'},
                )
                stages = [next((i for i, group in enumerate(groups) if name in group), None) for name in pair]
                if None not in stages and stages[0] != stages[1]:
                    continue
            if min(ra[2],rb[2])-max(ra[0],rb[0])>3 and min(ra[3],rb[3])-max(ra[1],rb[1])>3:result.append((parent.get('name'),*pair))
    return result

class CameraMesh(unittest.TestCase):
    @unittest.skipUnless(os.name=='nt','Standalone MSVC layout restoration harness')
    def test_workspace_restores_open_closed_and_dependent_windows_without_stale_handles(self):
        source=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8')
        remember=source[source.index('void LLFloaterAeloPhotoStudio::rememberView('):source.index('void LLFloaterAeloPhotoStudio::hideWorkspaceViews(')]
        restore=source[source.index('void LLFloaterAeloPhotoStudio::restoreWorkspace()'):source.index('void LLFloaterAeloPhotoStudio::selectPage(')]
        compile_run(r'''
#include <algorithm>
#include <cassert>
#include <functional>
#include <memory>
#include <set>
#include <vector>
using S32=int;
struct LLRect {int id=0;};
template<class T>struct LLHandle {
 T* ptr=nullptr;std::weak_ptr<bool> life;
 T* get()const{auto alive=life.lock();return alive&&*alive?ptr:nullptr;}
};
struct LLView {
 bool visible=true;LLRect rect{1};std::shared_ptr<bool> life=std::make_shared<bool>(true);
 LLView* parentView=nullptr;bool mouseOpaque=true;
 virtual ~LLView(){*life=false;}
 LLHandle<LLView> getHandle(){return {this,life};}
 bool getVisible(){return visible;}LLRect getRect(){return rect;}
 virtual void setVisible(bool value){visible=value;}
 bool isInVisibleChain(){return visible;}
 LLView* getParent(){return parentView;}void addChild(LLView* child){child->parentView=this;}void removeChild(LLView* child){child->parentView=nullptr;}
 void setMouseOpaque(bool value){mouseOpaque=value;}
};
struct LLFloater:LLView {
 bool minimized=false;LLFloater* dependee=nullptr;std::vector<LLFloater*> dependents;
 bool isMinimized(){return minimized;}void setMinimized(bool value){minimized=value;}
 LLFloater* getDependee(){return dependee;}void setShape(LLRect value){rect=value;}
 void setVisible(bool value)override{LLView::setVisible(value);for(auto* dependent:dependents)dependent->setVisible(value);}
};
struct LLUICtrl:LLView {bool focused=false;void setFocus(bool value){focused=value;}};
struct Agent {int id=42;int getID(){return id;}}gAgent;
bool uiFeature=true;
struct LLPipeline {
 static bool sShowHUDAttachments;enum {RENDER_DEBUG_FEATURE_UI=1};
 bool hasRenderDebugFeatureMask(int){return uiFeature;}static void toggleRenderDebugFeature(int){uiFeature=!uiFeature;}
}gPipeline;
bool LLPipeline::sShowHUDAttachments=true;
std::function<void()> toolSideEffect=[](){};
struct LLTool {};
struct LLToolset {LLTool* selected=nullptr;void selectTool(LLTool* tool){selected=tool;toolSideEffect();}};
struct LLToolMgr {
 LLToolset* selected=nullptr;static bool instanceExists(){return true;}
 static LLToolMgr& instance(){static LLToolMgr tools;return tools;}
 void setCurrentToolset(LLToolset* tools){selected=tools;toolSideEffect();}
};
struct LLModalDialog {static int activeCount(){return 0;}};
struct Focus {void setKeyboardFocus(std::nullptr_t){}}gFocusMgr;
struct Window {int updates=0;void updateWorldViewRect(){++updates;}}window;
Window* gViewerWindow=&window;
struct LLFloaterAeloPhotoStudio:LLFloater {
 struct ViewState {LLHandle<LLView> view;bool visible=false,floater=false,minimized=false;LLRect rect;};
 std::vector<ViewState> mBeforeViews;std::vector<LLHandle<LLView>> mHelpers;LLHandle<LLView> mBeforeFocus;
 std::vector<LLView*> mWorkspaceScratch;
 LLHandle<LLView> mBeforeParent,mStatusContainer;bool mBeforeStatusMouse=true;
 LLToolset* mBeforeToolset=nullptr;LLTool* mBeforeTool=nullptr;LLTool* mWorkspaceTool=nullptr;
 bool mWorkspace=true,mBeforeHUD=true,mBeforeUIFeature=true;int mAccount=42;
 void rememberView(LLView*,bool);void restoreWorkspace();
};
''' + remember + restore + r'''
int main(){
 LLFloaterAeloPhotoStudio studio;LLFloater parent,dependent,newWindow;LLView toolbar,closedToolbar,root,oldParent,status;LLUICtrl focus;
 root.addChild(&studio);studio.mBeforeParent=oldParent.getHandle();status.mouseOpaque=false;studio.mStatusContainer=status.getHandle();
 dependent.dependee=&parent;parent.dependents.push_back(&dependent);dependent.visible=false;closedToolbar.visible=false;
 parent.rect={10};parent.minimized=true;dependent.rect={20};
 // A dependent can precede its parent in the native view's front-to-back list.
 studio.rememberView(&dependent,true);studio.rememberView(&parent,true);studio.rememberView(&toolbar,true);studio.rememberView(&closedToolbar,true);studio.rememberView(&newWindow,false);
 auto destroyed=std::make_unique<LLView>();studio.rememberView(destroyed.get(),true);destroyed.reset();
 parent.setVisible(false);dependent.setVisible(true);parent.minimized=false;parent.rect={99};dependent.rect={88};toolbar.visible=false;
 const auto count=studio.mBeforeViews.size();studio.rememberView(&parent,false);assert(studio.mBeforeViews.size()==count);
 LLToolset tools;LLTool tool;studio.mBeforeToolset=&tools;studio.mBeforeTool=&tool;studio.mBeforeFocus=focus.getHandle();
 toolSideEffect=[&](){dependent.setVisible(true);};uiFeature=false;LLPipeline::sShowHUDAttachments=false;
 studio.restoreWorkspace();
 assert(parent.visible&&parent.minimized&&parent.rect.id==10);assert(!dependent.visible&&dependent.rect.id==20);
 assert(toolbar.visible&&!closedToolbar.visible&&!newWindow.visible);assert(focus.focused);
 assert(uiFeature&&LLPipeline::sShowHUDAttachments);assert(tools.selected==&tool);
 assert(studio.mBeforeViews.empty()&&!studio.mWorkspace&&studio.mBeforeToolset==nullptr);
 assert(studio.getParent()==&oldParent&&status.mouseOpaque);
 parent.visible=false;studio.restoreWorkspace();assert(!parent.visible); // idempotent
 parent.visible=true;studio.mWorkspace=true;studio.rememberView(&parent,true);gAgent.id=99;studio.restoreWorkspace();assert(!parent.visible);
}
''')

    @unittest.skipUnless(os.name=='nt','Standalone MSVC workspace geometry harness')
    def test_full_viewer_workspace_fits_and_clean_view_has_only_restore_strip(self):
        compile_run(r'''
#include "llaelophotopolicy.h"
#include <cassert>
#include <initializer_list>
int main(){using namespace AeloPhotoPolicy;
 for(int w:{320,480,640,760,1024,1280,1920,3840})for(int h:{480,600,720,1080,2160})for(bool open:{false,true})for(bool clean:{false,true}){
  const auto layout=workspace(w,h,open,clean);
  for(const auto& r:{layout.top,layout.bottom,layout.rail,layout.dock,layout.restore}){
   assert(r.left>=0&&r.bottom>=0&&r.width>=0&&r.height>=0);
   assert(r.left+r.width<=w&&r.bottom+r.height<=h);
  }
  assert(layout.top.width==w&&layout.bottom.width==w);
  assert(layout.rail.bottom>=layout.bottom.height);
  assert(layout.dock.bottom+layout.dock.height<=layout.top.bottom);
  assert(layout.showDock==(open&&!clean));
  if(clean)assert(!layout.showRail&&!layout.showDock);
  if(layout.showRail&&layout.showDock)assert(layout.rail.left+layout.rail.width<=layout.dock.left);
  if(open&&!clean&&w<760)assert(!layout.showRail);
 }
 assert(workspace(0,480,true,false).top.width==0);
}
''')

    def test_camera_toolbar_and_bulk_menu_are_wired_once(self):
        commands=ET.parse(NV/'app_settings/commands.xml').getroot()
        camera=commands.find("command[@name='snapshot']")
        self.assertEqual(camera.get('execute_parameters'),'aelo_photo_studio')
        self.assertEqual(camera.get('is_running_parameters'),'aelo_photo_studio')
        me=ET.parse(UI/'menu_viewer.xml').getroot().find("menu[@name='Me']")
        world=ET.parse(UI/'menu_viewer.xml').getroot().find("menu[@name='World']")
        cameras=[n for n in world if any(c.get('parameter')=='aelo_photo_studio' for c in n)]
        self.assertEqual(len(cameras),1)
        self.assertEqual(cameras[0].get('shortcut'),'control|shift|S')
        self.assertEqual(commands.find("command[@name='view']").get('execute_parameters'),'camera')
        names=[n.get('name') for n in me]
        self.assertLess(names.index('AeloBulkMesh'),names.index('Quit'))

    @unittest.skipUnless(os.name=='nt','Standalone MSVC callback harness')
    def test_cancelled_or_replaced_native_fee_cannot_apply_on_idle(self):
        source=(NV/'llfloatermodelpreview.cpp').read_text(encoding='utf-8')
        method=source[source.index('void LLFloaterModelPreview::onModelPhysicsFeeReceived('):source.index('void LLFloaterModelPreview::handleModelPhysicsFeeReceived()')]
        compile_run(r'''
#include <cassert>
#include <functional>
#include <map>
#include <string>
#include <vector>
using U64=unsigned long long;
using LLSD=std::map<std::string,std::string>;
struct LLFrameTimer {static double getElapsedSeconds(){return 42.;}};
std::vector<std::function<void()>> idle;
void doOnIdleOneTime(std::function<void()> task){idle.push_back(task);}
void drain(){auto tasks=std::move(idle);idle.clear();for(auto& task:tasks)task();}
struct Base {virtual ~Base()=default;};
struct Handle {Base* ptr;Base* get()const{return ptr;}};
namespace boost {template<class T>auto bind(void(T::*fn)(),T* self){return [self,fn](){(self->*fn)();};}}
struct LLFloaterModelPreview:Base {
 LLSD mModelPhysicsFee;bool mBatchReady=true;U64 mBatchTicket=1,mBatchRevision=1;double mBatchQuotedAt=0.;int applied=0;
 Handle getHandle(){return {this};}
 void handleModelPhysicsFeeReceived(){++applied;}
 void onModelPhysicsFeeReceived(const LLSD&,std::string);
};
''' + method + r'''
int main(){
 LLFloaterModelPreview p;
 p.onModelPhysicsFeeReceived({},"capability");assert(p.applied==0&&p.mBatchQuotedAt==42.);drain();assert(p.applied==1);
 p.onModelPhysicsFeeReceived({},"old");p.mBatchReady=false;drain();assert(p.applied==1);
 p.mBatchReady=true;p.onModelPhysicsFeeReceived({},"old");++p.mBatchTicket;drain();assert(p.applied==1);
 p.onModelPhysicsFeeReceived({},"old");++p.mBatchRevision;drain();assert(p.applied==1);
 p.onModelPhysicsFeeReceived({},"current");drain();assert(p.applied==2&&p.mModelPhysicsFee["url"]=="current");
 p.mBatchReady=false;p.onModelPhysicsFeeReceived({},"ordinary");drain();assert(p.applied==3);
}
''')

    @unittest.skipUnless(os.name=='nt','Standalone MSVC layout harness')
    def test_native_checkbox_long_labels_stay_inside_allocation(self):
        source=(ROOT/'source/indra/llui/llcheckboxctrl.cpp').read_text(encoding='utf-8')
        start=source.index('void boundCheckboxLabel(')
        method=source[start:source.index('\n}\n}',start)+2]
        compile_run(r'''
#include <algorithm>
#include <cassert>
#include <string>
template<class T>T llclamp(T value,T low,T high){return std::clamp(value,low,high);}
struct LLRect {
 int mLeft=0,mTop=0,mRight=0,mBottom=0;
 int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}
 void intersectWith(const LLRect& r){mLeft=std::max(mLeft,r.mLeft);mRight=std::min(mRight,r.mRight);mTop=std::min(mTop,r.mTop);mBottom=std::max(mBottom,r.mBottom);}
};
struct LLTextBox {
 LLRect rect;bool tooltip=false,reflow=false;
 LLRect getRect()const{return rect;}std::string getText(){return "A long label";}
 void setShape(LLRect r,bool flow){rect=r;reflow=flow;}void setToolTip(const std::string&){tooltip=true;}
};
''' + method + r'''
int main(){
 for(int width:{40,120,400})for(int height:{20,28,60})for(int textWidth:{10,80,600})for(int textHeight:{16,40,120})for(int left:{-40,18,500})for(int top:{-40,height-2,500}){
  LLTextBox label{{left,top,left+textWidth,top-textHeight}};const LLRect allocated{0,height,width,0};
  boundCheckboxLabel(&label,allocated);const auto rect=label.rect;
  assert(rect.mLeft>=0&&rect.mRight<=width&&rect.mBottom>=0&&rect.mTop<=height);
  assert(rect.getWidth()>=0&&rect.getHeight()>=0&&label.reflow);
  if(left<0||left+textWidth>width||top>height||top-textHeight<0)assert(label.tooltip);
 }
}
''')

    @unittest.skipUnless(os.name=='nt','Standalone MSVC policy harness')
    def test_mattes_keep_soft_edges_and_hdr_color(self):
        compile_run(r'''
#include "llaelophotopolicy.h"
#include <cassert>
#include <cmath>
#include <limits>
int main(){
 for(float alpha:{0.f,.001f,.05f,.25f,.5f,.75f,1.f}){
  float color[3]={4.f,.5f,.03f},black[3],white[3],rgb[3];
  for(int c=0;c<3;++c){black[c]=color[c]*alpha;white[c]=black[c]+1.f-alpha;}
  const float recovered=AeloPhotoPolicy::unmatte(black,white,rgb);
  assert(std::abs(recovered-alpha)<.00001f);
  for(int c=0;c<3;++c)assert(alpha==0?rgb[c]==0:std::abs(rgb[c]-color[c])<.001f);
 }
 float black[3]={0,0,0},white[3]={1,1,1},rgb[3];
 assert(AeloPhotoPolicy::unmatte(black,white,rgb)==0);
 black[0]=std::numeric_limits<float>::quiet_NaN();
 assert(AeloPhotoPolicy::unmatte(black,white,rgb)==0);assert(rgb[0]==0&&rgb[1]==0&&rgb[2]==0);
}
''')

    @unittest.skipUnless(os.name=='nt','Standalone MSVC policy harness')
    def test_composition_crop_stays_inside_window(self):
        compile_run(r'''
#include "llaelophotopolicy.h"
#include <cassert>
#include <limits>
int main(){
 for(int w:{640,1280,1920,2560})for(int h:{480,720,1080,1440})for(double aspect:{.75,.8,1.,1.5,16./9.}){
  const auto f=AeloPhotoPolicy::frame(w,h,aspect);
  assert(f.width>0&&f.height>0&&f.left>=0&&f.bottom>=0);
  assert(f.left+f.width<=w&&f.bottom+f.height<=h);
  assert(std::abs(double(f.width)-double(f.height)*aspect)<=aspect+1.);
  assert(std::abs(2*f.left+f.width-w)<=1&&std::abs(2*f.bottom+f.height-h)<=1);
 }
 assert(AeloPhotoPolicy::frame(0,720,1).width==0);
 const auto native=AeloPhotoPolicy::frame(1920,1080,std::numeric_limits<double>::quiet_NaN());
 assert(native.width==1920&&native.height==1080);
 for(int value:{-100,0,255,256,1001,4097,100000}){int size=AeloPhotoPolicy::pixels(value);assert(size>=256&&size<=4096&&size%4==0);}
 for(int value:{256,1000,2048,4096})for(double aspect:{.75,.8,1.,1.5,16./9.}){
  const auto size=AeloPhotoPolicy::dimensions(value,1000,aspect);
  assert(size.width>=256&&size.width<=4096&&size.height>=256&&size.height<=4096);
  assert(std::abs(double(size.width)-size.height*aspect)<4.+4.*aspect);
 }
 const auto custom=AeloPhotoPolicy::dimensions(1001,2003,0.);assert(custom.width==1000&&custom.height==2000);
}
''')

    @unittest.skipUnless(os.name=='nt','Standalone MSVC policy harness')
    def test_bulk_send_requires_all_guards_and_never_retries_unknown(self):
        compile_run(r'''
#include "llaelobulkmeshpolicy.h"
#include <cassert>
#include <initializer_list>
#include <limits>
int main(){using namespace AeloBulkMeshPolicy;
 for(State state:{State::Pending,State::Preparing,State::Ready,State::Uploading,State::Done,State::Failed,State::Uncertain,State::Cancelled})
  for(int bits=0;bits<32;++bits){
   bool session=bits&1,unchanged=bits&2,quote=bits&4,consent=bits&8,inflight=bits&16;
   bool expected=state==State::Ready&&session&&unchanged&&quote&&consent&&!inflight;
   assert(canSend(state,session,unchanged,quote,consent,inflight)==expected);
  }
 assert(!retryable(State::Done)&&!retryable(State::Uploading)&&!retryable(State::Uncertain));
 assert(retryable(State::Failed)&&retryable(State::Cancelled));
 assert(fresh(10,10)&&fresh(10,309.999));assert(!fresh(10,310)&&!fresh(10,9));
 assert(!fresh(10,std::numeric_limits<double>::infinity()));
 std::int64_t total=0;assert(addPrice(total,0));assert(addPrice(total,40));assert(addPrice(total,999960));
 assert(total==1000000);assert(!addPrice(total,1)&&total==1000000);
 assert(!addPrice(total,-1)&&total==1000000);assert(!addPrice(total,std::numeric_limits<std::int64_t>::max()));
}
''')

    def test_no_unconditional_authored_control_collisions(self):
        failures={path.name:authored_collisions(path) for path in UI.glob('floater_a*.xml')}
        self.assertFalse({name:rows for name,rows in failures.items() if rows})

    def test_camera_pages_scroll_and_do_not_repeat_names(self):
        root=ET.parse(UI/'floater_aelo_photo_studio.xml').getroot()
        names=[n.get('name') for n in root.iter() if n.get('name')]
        self.assertEqual(len(names),len(set(names)))
        pages=root.findall('.//tab_container/panel')
        self.assertEqual({p.get('name').removeprefix('tab_') for p in pages},{'camera','posing','composition','lighting','effects','scenes','output'})
        for p in pages:self.assertIsNotNone(p.find('scroll_container'))
        self.assertLessEqual(int(root.get('min_height')),620)
        self.assertEqual(root.get('mouse_opaque'),'false')
        self.assertEqual(root.get('background_visible'),'false')
        self.assertEqual(root.get('save_rect'),'false')
        self.assertEqual(root.get('title'),'')
        self.assertEqual(root.find('.//tab_container').get('hide_tabs'),'true')
        for name in ('workspace_topbar','workspace_rail','settings_dock','workspace_capturebar','workspace_restore'):
            self.assertIsNotNone(root.find("panel[@name='"+name+"']"))
        experience=ET.parse(UI/'floater_aurexa_experience.xml').getroot()
        for p in experience.findall('./tab_container/panel'):self.assertIsNotNone(p.find('scroll_container'))

if __name__=='__main__':unittest.main()
