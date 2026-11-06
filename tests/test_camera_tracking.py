"""Exercise actual tracker target lookup/update/stop methods with native API stubs."""
from pathlib import Path
import subprocess,sys,tempfile
r=Path(sys.argv[1]).resolve();source=(r/'indra/newview/llagentcamera.cpp').read_text()
def method(name,nextname):return source.split(name,1)[1].split(nextname,1)[0]
point='bool LLAgentCamera::aurexaTrackingPoint'+method('bool LLAgentCamera::aurexaTrackingPoint','bool LLAgentCamera::startAurexaTracking')
update='void LLAgentCamera::updateAurexaTracking'+method('void LLAgentCamera::updateAurexaTracking','void LLAgentCamera::smoothAurexaCamera')
stop='void LLAgentCamera::stopAurexaTracking'+method('void LLAgentCamera::stopAurexaTracking','void LLAgentCamera::updateAurexaTracking')
reset='void LLAgentCamera::resetView'+source.split('void LLAgentCamera::resetView',1)[1].split('    if (gDisconnected)',1)[0]+'}\n'
code=r'''
#include "llaurexacameramotion.h"
#include <cassert>
#include <map>
#include <string>
using F32=float;const int VZ=2,CAMERA_MODE_THIRD_PERSON=0;
struct LLUUID{int value=0;void setNull(){value=0;}};
struct LLVector3d{double mdV[3]{};bool isFinite(){return std::isfinite(mdV[0])&&std::isfinite(mdV[1])&&std::isfinite(mdV[2]);}LLVector3d operator-(const LLVector3d& o)const{LLVector3d v=*this;for(int i=0;i<3;++i)v.mdV[i]-=o.mdV[i];return v;}void operator+=(const LLVector3d& o){for(int i=0;i<3;++i)mdV[i]+=o.mdV[i];}};
struct LLJoint{LLVector3d pos{{1,2,3}};auto getWorldPosition(){return pos;}};
struct LLViewerObject{bool dead=false,hud=false;LLVector3d pos{{5,6,7}};virtual ~LLViewerObject(){}bool isDead(){return dead;}bool isHUDAttachment(){return hud;}auto getRenderPosition(){return pos;}};
struct LLVOAvatar:LLViewerObject{LLJoint joint;LLJoint* getJoint(const std::string& name){return name=="mHead"?&joint:nullptr;}};
struct Objects{std::map<int,LLViewerObject*> objects;LLViewerObject* findObject(LLUUID id){auto i=objects.find(id.value);return i==objects.end()?nullptr:i->second;}}gObjectList;
struct LLAgent{enum {TELEPORT_NONE=0};int teleport=0;int getTeleportState(){return teleport;}LLVector3d getPosGlobalFromAgent(LLVector3d p){p.mdV[0]+=256;return p;}}gAgent;
struct LLViewerJoystick{bool enabled=false;static LLViewerJoystick& instance(){static LLViewerJoystick j;return j;}bool getOverrideCamera(){return enabled;}};
struct LLToolMgr{bool build=false;static LLToolMgr& instance(){static LLToolMgr m;return m;}bool inBuildMode(){return build;}};
struct LLFrameTimer{static double getFrameDeltaTimeF32(){return 1./60;}};
bool gDisconnected=false;int gSavedSettings=0;
template<class T>struct LLCachedControl{T value=0;LLCachedControl(int,const char* n){value=std::string(n)=="AurexaTrackingResponse"?.25f:0.f;}T operator()(){return value;}};
struct LLAgentCamera{
 LLUUID mAurexaTrackID{1};std::string mAurexaTrackBone="mHead",mAurexaTrackStatus;
 bool mAurexaMotionValid=true;int mCameraMode=0;LLVector3d mFocusTargetGlobal,mPanFocusDiff,mFocusGlobal,mCameraFocusOffsetTarget,mCameraFocusOffset;
 LLVector3d getCameraPositionGlobal(){return LLVector3d{{10,11,12}};}
 AurexaCameraMotion::Spring mAurexaTrackSpring[3];
 bool isAurexaTracking()const{return mAurexaTrackID.value!=0;}
 bool aurexaTrackingPoint(LLVector3d&)const;void updateAurexaTracking();void stopAurexaTracking(const std::string& = "Stopped");void resetView(bool,bool);
};
'''+point+stop+update+reset+r'''
int main(){
 LLVOAvatar avatar;LLViewerObject object;gObjectList.objects[1]=&avatar;gObjectList.objects[2]=&object;
 LLAgentCamera c;LLVector3d point;
 assert(c.aurexaTrackingPoint(point));assert(point.mdV[0]==257 && point.mdV[2]==3);
 c.mAurexaTrackBone="missing";assert(!c.aurexaTrackingPoint(point));
 c.mAurexaTrackID.value=2;c.mAurexaTrackBone="";assert(c.aurexaTrackingPoint(point));assert(point.mdV[0]==261);
 object.hud=true;assert(!c.aurexaTrackingPoint(point));object.hud=false;
 for(int i=0;i<3;++i)c.mAurexaTrackSpring[i].reset(point.mdV[i]);
 c.mPanFocusDiff.mdV[0]=2;c.updateAurexaTracking();assert(c.mFocusTargetGlobal.mdV[0]==263);
 object.pos.mdV[2]+=1;c.updateAurexaTracking();assert(c.mFocusTargetGlobal.mdV[2]>7 && c.mFocusTargetGlobal.mdV[2]<8);
 const auto paused=c.mFocusTargetGlobal;LLToolMgr::instance().build=true;c.updateAurexaTracking();assert(c.mFocusTargetGlobal.mdV[2]==paused.mdV[2]);LLToolMgr::instance().build=false;
 object.dead=true;c.updateAurexaTracking();assert(!c.isAurexaTracking()&&!c.mAurexaMotionValid);assert(c.mCameraFocusOffset.mdV[0]==10);object.dead=false;
 for(int event=0;event<4;++event){
  c.mAurexaTrackID.value=2;gDisconnected=event==0;gAgent.teleport=event==1;c.mCameraMode=event==2?1:0;LLViewerJoystick::instance().enabled=event==3;
  c.updateAurexaTracking();assert(!c.isAurexaTracking());
 }
 gDisconnected=false;gAgent.teleport=0;c.mCameraMode=0;LLViewerJoystick::instance().enabled=false;
 c.mAurexaTrackID.value=99;c.updateAurexaTracking();assert(!c.isAurexaTracking());
 c.mAurexaMotionValid=true;c.resetView(true,false);assert(c.mAurexaMotionValid);
 c.mAurexaTrackID.value=2;c.resetView(false,false);assert(c.isAurexaTracking());
 c.resetView(true,true);assert(!c.isAurexaTracking()&&!c.mAurexaMotionValid);
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'test.cpp';p.write_text(code);exe=Path(t)/'test'
 subprocess.run(['g++','-std=c++17','-I'+str(r/'indra/newview'),str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
print('PASS production tracker: bone/object lookup, world coordinates, framing, smooth follow, Build pause, missing/dead/HUD rejection and camera/teleport/flycam/disconnect shutdown')
