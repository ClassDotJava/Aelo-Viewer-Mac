"""Exercise native Photo Studio exit code in isolation; never build a viewer."""
from pathlib import Path
import unittest

from test_contact_ui_083 import compile_run

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'source/indra/newview'


class PhotoShutdown(unittest.TestCase):
    def test_disconnect_finishes_studio_before_camera_avatar_and_world_cleanup(self):
        app = (NV / 'llappviewer.cpp').read_text(encoding='utf-8')
        disconnect = app[app.index('void LLAppViewer::disconnectViewer()'):]
        shutdown = disconnect.index('AeloPhoto::shutdown();')
        for later in ('AeloPoseStand::stop();', 'gAgentCamera.cleanup();',
                      'gAgent.cleanup();', 'LLWorld::getInstance()->resetClass();'):
            self.assertLess(shutdown, disconnect.index(later))
        cleanup = app[app.index('bool LLAppViewer::cleanup()'):]
        self.assertLess(cleanup.index('disconnectViewer();'),
                        cleanup.index('LLViewerCamera::deleteSingleton();'))
        self.assertIn('#include "llaelophotostudio.h"', app)

    def test_actual_restore_cancels_work_and_never_restores_a_disconnected_camera(self):
        source = (NV / 'llaelophotostudio.cpp').read_text(encoding='utf-8')
        start = source.index('void LLFloaterAeloPhotoStudio::restoreSession(')
        restore = source[start:source.index('void LLFloaterAeloPhotoStudio::draw()', start)]
        start = source.index('void AeloPhoto::shutdown()')
        shutdown = source[start:source.index('void AeloPhoto::tick()', start)]
        start = source.index('void LLFloaterAeloPhotoStudio::onClose(')
        closing = source[start:source.index('LLFloaterAeloPhotoStudio::~', start)]
        compile_run(r'''
#include <atomic>
#include <cassert>
#include <cmath>
#include <map>
#include <memory>
#include <string>
#include <vector>
using F64=double;using F32=float;
constexpr float RAD_TO_DEG=57.295779513f;
enum{CAMERA_MODE_THIRD_PERSON,AGENT_CONTROL_STOP};
struct LLVector3d{
 double x=0,y=0,z=0;
 LLVector3d()=default;LLVector3d(double a,double b,double c):x(a),y(b),z(c){}
 LLVector3d operator+(LLVector3d v)const{return {x+v.x,y+v.y,z+v.z};}
 LLVector3d operator-(LLVector3d v)const{return {x-v.x,y-v.y,z-v.z};}
 LLVector3d operator*(double s)const{return {x*s,y*s,z*s};}
};
struct LLSD{
 double value=0;std::map<std::string,LLSD> values;
 const LLSD& operator[](const char* key)const{auto i=values.find(key);static LLSD empty;return i==values.end()?empty:i->second;}
 LLSD& operator[](const char* key){return values[key];}
 bool has(const char* key)const{return values.count(key)!=0;}
 double asReal()const{return value;}bool asBoolean()const{return value!=0;}
};
LLVector3d ll_vector3d_from_sd(const LLSD&){return {1,2,3};}
struct NullID{void setNull(){}};
struct LLViewerCamera{static bool available;static bool instanceExists(){return available;}};
bool LLViewerCamera::available=true;
struct Region{int getRegionID(){return 1;}}region;
struct LLAgent{
 enum{TELEPORT_NONE};int account=42,teleport=0;Region* current=&region;
 int getID(){return account;}Region* getRegion(){return current;}int getTeleportState(){return teleport;}
 void stopAutoPilot(bool){assert(LLViewerCamera::available);}void setControlFlags(int){assert(LLViewerCamera::available);}
}gAgent;
int captures=0,restores=0,rolls=0,focuses=0,flyRestores=0,flyResets=0,stops=0,workspaces=0,rebuilt=0,environmentRestores=0,settingRestores=0;
bool lastNativeFocus=false;
struct LLAgentCamera{
 struct PhotoView{
  LLVector3d position,viewFocus,focus,focusTarget,focusOffset,focusOffsetTarget;
  bool focusOnAvatar=true,allowFollow=true,trackFocus=true,animating=true;
  NullID focusObject,trackingTarget;int mode=0;
 };
 PhotoView capturePhotoView(){assert(LLViewerCamera::available);++captures;return {};}
 bool restorePhotoView(const PhotoView& view){assert(LLViewerCamera::available);++restores;lastNativeFocus=view.focusOnAvatar;return true;}
 void setAurexaRoll(float){assert(LLViewerCamera::available);++rolls;}
 void setFocusOnAvatar(bool,bool,bool){assert(LLViewerCamera::available);++focuses;}
}gAgentCamera;
bool studioActive=true,phoneStudio=true,choosingSubject=true,isolating=true;
NullID focusObject;bool focusLocked=true,followSubject=true;
std::vector<int> subjects{1},excludedSubjects{1};std::vector<float> mattePixels[2];int readWidth=8,readHeight=8;
namespace AurexaVisibility{bool active(){return false;}}
namespace AeloPhoto{void stop(){++stops;}void shutdown();}
namespace AeloFlycam{
 LLSD capture(){assert(LLViewerCamera::available);LLSD camera;camera["focus_distance"].value=3;return camera;}
 void setNavigation(bool value){assert(!value&&!studioActive);}
 bool restore(const LLSD&){assert(LLViewerCamera::available);++flyRestores;return true;}
 void stop(bool reset=true){if(reset){assert(LLViewerCamera::available);++flyResets;}}
 void setMouseLook(bool value){assert(value&&LLViewerCamera::available);}
}
struct Canvas{};
struct CanvasHandle{Canvas* get(){return nullptr;}void markDead(){}};
struct LLToolCamera{static LLToolCamera* getInstance(){static LLToolCamera tool;return &tool;}};
struct Window{
 Window* getWindow(){return this;}void setMouseClipping(bool){}void releaseMouse(){}
}window;
Window* gViewerWindow=&window;
struct Focus{void* getMouseCapture(){return nullptr;}void setMouseCapture(std::nullptr_t){}bool childHasMouseCapture(Canvas*){return false;}}gFocusMgr;
namespace AurexaPose{struct Session{int generation=0,target=0;};Session& session(){static Session s;return s;}void stop(){}}
struct LLFloaterAurexaEnvironment{void cancelPendingPresets(){}};
struct Setting{void setValue(const LLSD&){++settingRestores;}}fixtureSetting;
struct Settings{Setting* getControl(const char*){return &fixtureSetting;}void setBOOL(const char*,bool){++settingRestores;}}gSavedSettings;
const char* lookKeys[]={"example"};
struct LLEnvironment{
 enum{ENV_LOCAL,TRANSITION_INSTANT};static bool available;
 static bool instanceExists(){return available;}
 static LLEnvironment& instance(){assert(available);static LLEnvironment env;return env;}
 void clearEnvironment(int){++environmentRestores;}
 template<class... Args>void setEnvironment(Args...){}
 void setSelectedEnvironment(int,int){}
};bool LLEnvironment::available=true;
struct Studio{
 bool enabled=true,keep=false;int finishes=0;
 bool active(){return enabled;}bool keepingView(){return keep;}
 struct Machine{int state(){return 0;}}machine;
 Machine& state(){return machine;}void requestExit(){assert(false);}
 void finish(){if(enabled){enabled=false;++finishes;}}
};
namespace RPPhotoStudio{enum class State{Exiting=0};}
struct LLCheckBoxCtrl{LLSD getValue(){return {};}};
struct LLFloater{int closed=0;void onClose(bool){++closed;}};
struct LLFloaterAeloPhotoStudio;
LLFloaterAeloPhotoStudio* registered=nullptr;
struct LLFloaterReg{template<class T>static T* findTypedInstance(const char*){
 if constexpr(std::is_same_v<T,LLFloaterAeloPhotoStudio>)return registered;
 else return nullptr;
}};
struct LLFloaterAeloPhotoStudio:LLFloater{
 Studio* mStudio=nullptr;bool mSession=true,mEncoding=true,mOwnPose=false,mRestoreNativeView=true,mWasFlycam=false,mBeforeNavigation=false,mBeforeMouseLook=false;
 int mAccount=42,mRegion=1,mPoseGeneration=0,mSubjectPick=1,mBeforeEnvironment=0;
 unsigned long long mLookRequest=0,mCaptureGeneration=0;
 std::shared_ptr<std::atomic<bool>> mEncodeCancel=std::make_shared<std::atomic<bool>>(false);
 double mCaptureAt=10,mBeforeDayLength=0,mBeforeDayOffset=0;
 std::vector<int> mPausedAvatars{1};CanvasHandle mPoseOverlay;
 LLSD mBeforeLook,mBeforeCamera;LLAgentCamera::PhotoView mBeforeNativeView;
 std::shared_ptr<int> mBeforeDay,mBeforeSky,mBeforeWater;void* mPhoto=nullptr;void* mPreview=nullptr;
 template<class T>T* getChild(const char*){static T checkbox;return &checkbox;}
 void restoreWorkspace(){++workspaces;}
 void restoreSession(bool disconnecting=false);void onClose(bool quitting);
};
void rebuildSubjects(){++rebuilt;}
''' + restore + shutdown + closing.replace('RPPhotoStudio::State::Exiting', '0') + r'''
void reset(){
 gAgent=LLAgent{};LLViewerCamera::available=LLEnvironment::available=true;
 captures=restores=rolls=focuses=flyRestores=flyResets=stops=workspaces=rebuilt=environmentRestores=settingRestores=0;
 studioActive=phoneStudio=choosingSubject=isolating=true;subjects={1};excludedSubjects={1};
}
void checkStopped(const LLFloaterAeloPhotoStudio& host,const std::shared_ptr<std::atomic<bool>>& cancel){
 assert(!host.mSession&&!host.mEncoding&&!host.mEncodeCancel&&cancel->load()&&host.mCaptureAt==0);
 assert(host.mCaptureGeneration==1&&host.mLookRequest==1&&host.mPausedAvatars.empty());
 assert(!studioActive&&!phoneStudio&&!choosingSubject&&!isolating);
}
int main(){
 for(bool phone:{false,true})for(bool keep:{false,true}){
  reset();LLFloaterAeloPhotoStudio host;Studio studio;studio.keep=keep;host.mStudio=phone?&studio:nullptr;
  auto cancel=host.mEncodeCancel;host.restoreSession();checkStopped(host,cancel);
  assert(captures==(phone&&keep?1:0)&&restores==(phone&&keep?2:1));
  assert(workspaces==1&&environmentRestores==1&&rebuilt==1);
  const int before=restores;host.restoreSession();assert(restores==before&&workspaces==1);
 }
 // Disconnect must not resume an earlier flycam or a Keep view camera.
 reset();LLFloaterAeloPhotoStudio host;Studio studio;studio.keep=true;host.mStudio=&studio;host.mWasFlycam=true;
 host.mBeforeLook["example"].value=1;auto cancel=host.mEncodeCancel;
 registered=&host;AeloPhoto::shutdown();checkStopped(host,cancel);
 assert(!captures&&!restores&&!rolls&&!focuses&&!flyRestores&&!flyResets&&!rebuilt);
 assert(environmentRestores==1&&settingRestores==1&&workspaces==1&&studio.finishes==1);
 // Later shutdown and destruction are harmless after the actual camera is gone.
 LLViewerCamera::available=LLEnvironment::available=false;AeloPhoto::shutdown();host.restoreSession();
 assert(studio.finishes==1&&workspaces==1&&!captures&&!restores);
 registered=nullptr;AeloPhoto::shutdown();
 // Defensive fallback if a late close is invoked without the early hook.
 reset();LLFloaterAeloPhotoStudio late;Studio lateStudio;lateStudio.keep=true;late.mStudio=&lateStudio;late.mWasFlycam=true;
 LLViewerCamera::available=LLEnvironment::available=false;late.restoreSession();
 assert(!captures&&!restores&&!rolls&&!focuses&&!flyRestores&&!flyResets&&!environmentRestores);
 reset();LLFloaterAeloPhotoStudio quitting;Studio q;q.keep=true;quitting.mStudio=&q;quitting.onClose(true);
 assert(quitting.closed==1&&!captures&&!restores&&!flyResets);
 // Camera restoration remains available during an ordinary in-world close.
 reset();LLFloaterAeloPhotoStudio normal;Studio n;normal.mStudio=&n;normal.mWasFlycam=true;normal.restoreSession();
 assert(flyRestores==1&&!captures&&!restores&&!flyResets);
 reset();LLFloaterAeloPhotoStudio lostRegion;Studio lost;lost.keep=true;lostRegion.mStudio=&lost;gAgent.current=nullptr;lostRegion.restoreSession();
 assert(!captures&&!restores&&!flyResets);
 reset();LLFloaterAeloPhotoStudio switched;Studio other;other.keep=true;switched.mStudio=&other;gAgent.account=99;switched.restoreSession();
 assert(!captures&&!restores&&!flyResets&&!environmentRestores);
}
''')


if __name__ == '__main__':
    unittest.main()
