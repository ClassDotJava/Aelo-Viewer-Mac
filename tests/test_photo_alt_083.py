"""Verify Photo Mode queues a native pick and fences canceled input."""
import os
import unittest

from test_contact_ui_083 import NV, compile_run


class PhotoAlt(unittest.TestCase):
    def test_studio_unclaimed_input_uses_native_camera(self):
        source = (NV / 'llviewerwindow.cpp').read_text(encoding='utf-8')
        start = source.index('bool LLViewerWindow::handleAnyMouseClick(')
        end = source.index('bool LLViewerWindow::handleMouseDown(', start)
        click = source[start:end]
        guard = click.index('if (AeloPhoto::cameraMode() || RPPoser::protectsScene())')
        self.assertLess(click.index('mRootView->handleAnyMouseClick'), guard)
        self.assertIn('getCurrentTool() == LLToolCamera::getInstance()', click[guard:])
        self.assertIn('clicktype == CLICK_LEFT || clicktype == CLICK_DOUBLELEFT', click[guard:])

        studio = (NV / 'llaelophotostudio.cpp').read_text(encoding='utf-8')
        start = studio.index('bool LLFloaterAeloPhotoStudio::handleScrollWheel(')
        end = studio.index('bool LLFloaterAeloPhotoStudio::postBuild(', start)
        self.assertIn('return LLPanel::handleScrollWheel(x,y,clicks);', studio[start:end])
        self.assertNotIn('AeloFlycam::orbit', studio[start:end])

    @unittest.skipUnless(os.name == 'nt', 'MSVC source harness')
    def test_self_mesh_pick_uses_native_occlusion_and_an_avatar_pivot(self):
        source = (NV / 'llviewerwindow.cpp').read_text(encoding='utf-8')
        start = source.index('if (studioCameraPick && !pick_rigged')
        fallback = source[start:source.index('if (found && !pick_transparent)', start)]
        compile_run(r'''
#include <cassert>
struct LLVector4a { float depth=0; };
struct LLViewerObject {
    LLViewerObject* wearer=nullptr;
    LLViewerObject* getAvatar(){return wearer;}
} wall,ownAttachment,otherAvatar;
struct Avatar : LLViewerObject {
    int attempts=0;
    float meshDepth=5.f;
    LLViewerObject* lineSegmentIntersectRiggedAttachments(
        LLVector4a,LLVector4a end,int,bool,bool rigged,bool unselectable,int*,LLVector4a* hit){
        ++attempts;
        assert(rigged&&unselectable);
        if(meshDepth>=end.depth)return nullptr;
        hit->depth=meshDepth;
        return &ownAttachment;
    }
} self;
bool isAgentAvatarValid(){return true;}
namespace AeloPhoto {bool hideObject(LLViewerObject*){return false;}}
LLViewerObject* pick(LLViewerObject* found, float& depth, bool studioCameraPick=true) {
    Avatar* gAgentAvatarp=&self;
    const bool pick_rigged=false,pick_unselectable=true,pick_transparent=false;
    const LLVector4a mw_start{},mw_end{512.f};
    LLVector4a closest{depth},*intersection=&closest;
    int face=1,node=2,primitive=3;
    int *face_hit=&face,*gltf_node_hit=&node,*gltf_primitive_hit=&primitive;
''' + fallback + r'''
    if(found==&self && depth!=closest.depth)assert(face==-1&&node==-1&&primitive==-1);
    depth=closest.depth;
    return found;
}
int main(){
    ownAttachment.wearer=&self;
    float depth=3.f;
    assert(pick(&wall,depth)==&wall && depth==3.f && self.attempts==1);
    depth=10.f;
    assert(pick(&wall,depth)==&self && depth==5.f && self.attempts==2);
    depth=2.f;
    assert(pick(&self,depth)==&self && pick(&ownAttachment,depth)==&ownAttachment && self.attempts==2);
    assert(pick(&otherAvatar,depth,false)==&otherAvatar && self.attempts==2);
    assert(pick(nullptr,depth)==&self && depth==5.f && self.attempts==3);
}
''')

    @unittest.skipUnless(os.name == 'nt', 'MSVC source harness')
    def test_passive_studio_preserves_native_zoom_and_never_republishes_camera(self):
        source = (NV / 'llaeloflycam.cpp').read_text(encoding='utf-8')
        start = source.index('bool AeloFlycam::controlsCamera(')
        navigation = source[start:source.index('bool AeloFlycam::mouseLooking(', start)]
        start = source.index('F32 AeloFlycam::fieldOfView(')
        lens = source[start:source.index('F32 AeloFlycam::focalDistance(', start)]
        compile_run(r'''
#include <cassert>
using F32=float;
bool running=false,navigation=false;
struct Axis { void clear(){} } axes,velocity;
F32 fov=1.f,studioLens=0.f,turn=0.f,tilt=0.f,inputUntil=0.f;
F32 yaw=0.f,pitch=0.f,roll=0.f,targetYaw=0.f,targetPitch=0.f,targetRoll=0.f;
int published=0;
void publishNative(){++published;}
struct LLViewerCamera {
    static LLViewerCamera& instance(){static LLViewerCamera camera;return camera;}
    F32 getView(){return .5f;}
};
namespace AeloPhoto {
    bool studio=true,playingScene=false,following=false;
    bool cameraMode(){return studio;}
    bool playing(){return playingScene;}
    bool followingTarget(){return following;}
}
namespace AeloFlycam {
    bool controlsCamera();
    void setNavigation(bool);
    void setMouseLook(bool){}
    F32 fieldOfView(F32,F32);
}
''' + navigation + lens + r'''
int main(){
    using namespace AeloFlycam;
    assert(fieldOfView(1.f,2.f)==.5f);
    running=true;
    setNavigation(false);
    assert(!controlsCamera() && published==0 && fieldOfView(1.f,2.f)==.5f);
    studioLens=.75f;
    assert(fieldOfView(1.f,2.f)==.375f);
    setNavigation(true);
    assert(controlsCamera() && fieldOfView(1.f,2.f)==.5f);
    setNavigation(false);
    assert(!controlsCamera() && published==1);
    setNavigation(false);
    assert(published==1 && fieldOfView(1.f,2.f)==.375f);
    AeloPhoto::playingScene=true;
    assert(controlsCamera());
}
''')

    @unittest.skipUnless(os.name == 'nt', 'MSVC source harness')
    def test_studio_uses_native_pick_queue_without_avatar_click_events(self):
        source = (NV / 'lltoolfocus.cpp').read_text(encoding='utf-8')
        start = source.index('bool LLToolCamera::handleMouseDown(')
        down = source[start:source.index('void LLToolCamera::pickCallback(', start)]
        start = source.index('void LLToolCamera::releaseMouse(')
        release = source[start:source.index('bool LLToolCamera::handleMouseUp(', start)]
        compile_run(r'''
#include <cassert>
#include <string>
using S32=int;
using MASK=unsigned;
constexpr MASK MASK_ALT=1;
bool localStudioGesture=false;
namespace AeloPhoto { bool studio=false; bool cameraMode(){return studio;} }
namespace RPPoser { bool protectsScene(){return false;} }
namespace AurexaVisibility { bool active(){return false;} }
struct Settings { bool getBOOL(const std::string&){return false;} } gSavedSettings;
struct LLPickInfo {};
struct Window {
    bool rigged=false, unselectable=false, queued=false;
    MASK mask=0;
    void hideCursor(){}
    void showCursor(){}
    void pickAsync(S32,S32,MASK keys,void(*)(const LLPickInfo&),bool,bool meshes,bool hidden){
        rigged=meshes; unselectable=hidden; mask=keys; queued=true;
    }
} window,*gViewerWindow=&window;
struct LLTool {
    int downs=0, ups=0;
    void handleMouseDown(S32,S32,MASK){++downs;}
    void handleMouseUp(S32,S32,MASK){++ups;}
};
struct LLFloaterCamera { static bool inFreeCameraMode(){return false;} };
struct LLToolMgr {
    static LLToolMgr* getInstance(){static LLToolMgr mgr;return &mgr;}
    void clearTransientTool(){}
};
struct LLToolCamera : LLTool {
    int mAccumX=0,mAccumY=0,mMouseUpX=0,mMouseUpY=0;
    bool mOutsideSlopX=false,mOutsideSlopY=false,mValidClickPoint=false;
    bool mClickPickPending=false,mMouseSteering=false;
    MASK mMouseUpMask=0;
    void setMouseCapture(bool){}
    static void pickCallback(const LLPickInfo&){}
    bool handleMouseDown(S32,S32,MASK);
    void releaseMouse();
};
''' + down + release + r'''
int main(){
    LLToolCamera camera;
    AeloPhoto::studio=true;
    const MASK altWithModifier=MASK_ALT|2;
    assert(camera.handleMouseDown(10,20,altWithModifier));
    assert(window.queued && !window.rigged && window.unselectable && window.mask==altWithModifier);
    assert(camera.mClickPickPending && localStudioGesture && camera.downs==0);
    camera.releaseMouse();
    assert(!camera.mClickPickPending && !localStudioGesture && camera.ups==0);

    AeloPhoto::studio=false;
    camera.handleMouseDown(10,20,MASK_ALT);
    assert(!localStudioGesture && camera.downs==1 && !window.rigged);
    camera.releaseMouse();
    assert(camera.ups==1);
}
''')


if __name__ == '__main__':
    unittest.main()
