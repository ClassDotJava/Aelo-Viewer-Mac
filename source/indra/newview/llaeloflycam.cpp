/** Aelo local keyboard/mouse flycam. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaeloflycam.h"
#include "llaeloflycampolicy.h"
#include "llagent.h"
#include "llagentcamera.h"
#include "llviewercontrol.h"
#include "llviewercamera.h"
#include "llviewerjoystick.h"
#include "llviewerwindow.h"
#include "llviewerregion.h"
#include "llwindow.h"
#include "v3dmath.h"
#include "llvoavatarself.h"
#include "llaurexapose.h"
#include "llkeyboard.h"
#include "llfocusmgr.h"
#include "llbutton.h"
#include "lltextbox.h"
#include "llframetimer.h"
#include "llsdutil_math.h"
#include "llfloaterreg.h"
#include "llaelophotostudio.h"
#include <cmath>
#include <cstring>
#if LL_WINDOWS
#include <windows.h>
#include <Xinput.h>
#endif
namespace {
bool running=false;
LLUUID region;
LLVector3d positionGlobal;
LLVector3 velocity,axes;
F32 yaw=0.f,pitch=0.f,turn=0.f,tilt=0.f,roll=0.f,targetYaw=0.f,targetPitch=0.f,targetRoll=0.f,fov=1.f,focusDistance=4.f;
F64 inputUntil=0.;
std::string controllerStatus="Controller disabled.";
struct GamepadInput { F32 forward=0.f,left=0.f,up=0.f,yaw=0.f,pitch=0.f,roll=0.f; };
bool readGamepad(GamepadInput& out){
 out=GamepadInput();
#if LL_WINDOWS
 using GetState=DWORD (WINAPI*)(DWORD,XINPUT_STATE*);
 static GetState getState=[](){
  GetState fn=nullptr;
  HMODULE module=LoadLibraryExW(L"xinput1_4.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
  if(!module)module=LoadLibraryExW(L"xinput9_1_0.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
  if(module){const FARPROC address=GetProcAddress(module,"XInputGetState");static_assert(sizeof(fn)==sizeof(address),"XInput pointer size");std::memcpy(&fn,&address,sizeof(fn));}
  return fn;
 }();
 // Missing devices are probed once a second; connected devices once a frame.
 static DWORD selected=XUSER_MAX_COUNT;static F64 nextProbe=0.;
 XINPUT_STATE state={};
 if(!getState)return false;
 if(selected<XUSER_MAX_COUNT && getState(selected,&state)!=ERROR_SUCCESS){selected=XUSER_MAX_COUNT;nextProbe=0.;}
 if(selected==XUSER_MAX_COUNT){
  const F64 now=LLFrameTimer::getElapsedSeconds();if(now<nextProbe)return false;nextProbe=now+1.;
  for(DWORD index=0;index<XUSER_MAX_COUNT;++index)if(getState(index,&state)==ERROR_SUCCESS){selected=index;break;}
  if(selected==XUSER_MAX_COUNT)return false;
 }
 const auto& pad=state.Gamepad;
 const F32 dead=gSavedSettings.getF32("AeloFlycamDeadZone");
 auto stick=[dead](SHORT value){return AeloFlycamPolicy::axis(F32(value)/(value<0?32768.f:32767.f),dead);};
 out.forward=stick(pad.sThumbLY);out.left=-stick(pad.sThumbLX);
 out.yaw=-stick(pad.sThumbRX);out.pitch=stick(pad.sThumbRY)*(gSavedSettings.getBOOL("AeloFlycamInvertY")?-1.f:1.f);
 out.up=AeloFlycamPolicy::axis(F32(pad.bRightTrigger)/255.f,.12f)-AeloFlycamPolicy::axis(F32(pad.bLeftTrigger)/255.f,.12f);
 out.roll=((pad.wButtons & XINPUT_GAMEPAD_LEFT_SHOULDER)?1.f:0.f)-((pad.wButtons & XINPUT_GAMEPAD_RIGHT_SHOULDER)?1.f:0.f);
 return true;
#else
 return false;
#endif
}
bool acceptsCameraInput(){
 auto* focused=dynamic_cast<LLUICtrl*>(gFocusMgr.getKeyboardFocus());
 return gFocusMgr.getAppHasFocus() && !(focused && focused->acceptsTextInput());
}
class LookPad final : public LLPanel {
 S32 lastX=0,lastY=0;
public:
 explicit LookPad(const LLPanel::Params& p):LLPanel(p){}
 bool handleMouseDown(S32 x,S32 y,MASK) override {
  if(!AeloFlycam::active())return false;
  lastX=x;lastY=y;gFocusMgr.setMouseCapture(this);gFocusMgr.setKeyboardFocus(nullptr);return true;
 }
 bool handleHover(S32 x,S32 y,MASK) override {
  if(gFocusMgr.getMouseCapture()!=this)return false;
  if(AeloFlycam::active())AeloFlycam::look(F32(x-lastX),F32(y-lastY));
  lastX=x;lastY=y;return true;
 }
 bool handleMouseUp(S32,S32,MASK) override {if(gFocusMgr.getMouseCapture()!=this)return false;gFocusMgr.setMouseCapture(nullptr);return true;}
 bool handleRightMouseUp(S32 x,S32 y,MASK mask) override {return handleMouseUp(x,y,mask);}
};
LookPad* worldLook=nullptr;
}
bool AeloFlycam::handlesKey(KEY key,MASK mask){
 if(!running || !acceptsCameraInput() || (mask & (MASK_CONTROL|MASK_ALT)))return false;
 return key=='W'||key=='A'||key=='S'||key=='D'||key=='Q'||key=='E'||key==KEY_LEFT||key==KEY_RIGHT||key==KEY_UP||key==KEY_DOWN;
}
bool AeloFlycam::beginWorldLook(S32 x,S32 y,MASK mask){
 if(!running || !gFocusMgr.getAppHasFocus())return false;
 if(!worldLook){LLPanel::Params p;p.name="aelo_world_look";p.rect=LLRect(0,0,0,0);worldLook=new LookPad(p);}
 return worldLook->handleMouseDown(x,y,mask);
}
bool AeloFlycam::active(){return running;}
bool AeloFlycam::start(){
 if(!gAgent.getRegion() || !isAgentAvatarValid() || gAgent.getTeleportState()!=LLAgent::TELEPORT_NONE ||
    gAgentCamera.cameraCustomizeAvatar() || LLViewerJoystick::instance().getOverrideCamera() || AurexaPose::movementLocked())return false;
 positionGlobal=gAgentCamera.getCameraPositionGlobal();
 const LLVector3 direction=LLViewerCamera::getInstance()->getAtAxis();
 yaw=std::atan2(direction.mV[1],direction.mV[0]);pitch=AeloFlycamPolicy::pitch(std::asin(llclamp(direction.mV[2],-1.f,1.f)));
 targetYaw=yaw;targetPitch=pitch;roll=targetRoll=gAgentCamera.getAurexaRoll()*DEG_TO_RAD;fov=LLViewerCamera::getInstance()->getView();
 gAgentCamera.changeCameraToThirdPerson(false);
 gAgentCamera.stopAurexaTracking();gAgentCamera.setFocusOnAvatar(false,false);
 gAgent.stopAutoPilot();gAgentCamera.clearGeneralKeys();
 velocity.clear();axes.clear();turn=tilt=0.f;region=gAgent.getRegion()->getRegionID();running=true;
 return true;
}
void AeloFlycam::stop(){
 if(!running)return;
 if(worldLook && gFocusMgr.getMouseCapture()==worldLook)gFocusMgr.setMouseCapture(nullptr);
 AeloPhoto::stop();running=false;axes.clear();velocity.clear();turn=tilt=0.f;
 gAgentCamera.clearGeneralKeys();
 gAgentCamera.changeCameraToThirdPerson(false);gAgentCamera.setFocusOnAvatar(true,true);
}
void AeloFlycam::input(F32 forward,F32 left,F32 up,F32 yawInput,F32 pitchInput){axes.setVec(forward,left,up);turn=yawInput;tilt=pitchInput;inputUntil=LLFrameTimer::getElapsedSeconds()+.15;}
void AeloFlycam::look(F32 dx,F32 dy){targetYaw-=dx*.004f;targetPitch=AeloFlycamPolicy::pitch(targetPitch+dy*.004f);}
F32 AeloFlycam::fieldOfView(){return fov;}
F32 AeloFlycam::focalDistance(){return focusDistance;}
LLSD AeloFlycam::capture(){
 LLSD s;s["region"]=gAgent.getRegion()?gAgent.getRegion()->getRegionID():LLUUID::null;
 s["position"]=ll_sd_from_vector3d(running?positionGlobal:gAgentCamera.getCameraPositionGlobal());
 const auto direction=LLViewerCamera::getInstance()->getAtAxis();
 s["yaw"]=running?yaw:std::atan2(direction.mV[1],direction.mV[0]);
 s["pitch"]=running?pitch:std::asin(llclamp(direction.mV[2],-1.f,1.f));
 s["roll"]=running?roll:gAgentCamera.getAurexaRoll()*DEG_TO_RAD;
 s["fov"]=running?fov:LLViewerCamera::getInstance()->getView();s["focus_distance"]=focusDistance;return s;
}
bool AeloFlycam::restore(const LLSD& s){
 if(!gAgent.getRegion() || s["region"].asUUID()!=gAgent.getRegion()->getRegionID() || !s["position"].isArray() || s["position"].size()!=3)return false;
 const LLVector3d pos=ll_vector3d_from_sd(s["position"]);
 if(!pos.isFinite() || (pos-gAgent.getPositionGlobal()).length()>256.)return false;
 for(const char* key:{"yaw","pitch","roll","fov"})if(!s[key].isReal() || !std::isfinite(s[key].asReal()))return false;
 if(s["fov"].asReal()<.1 || s["fov"].asReal()>2.5 || std::abs(s["pitch"].asReal())>1.5)return false;
 if(!running && !start())return false;
 positionGlobal=pos;velocity.clear();axes.clear();turn=tilt=0.f;
 yaw=targetYaw=F32(std::remainder(s["yaw"].asReal(),F_TWO_PI));pitch=targetPitch=F32(s["pitch"].asReal());
 roll=targetRoll=F32(std::remainder(s["roll"].asReal(),F_TWO_PI));fov=F32(s["fov"].asReal());if(s.has("focus_distance") && std::isfinite(s["focus_distance"].asReal()))focusDistance=llclamp(F32(s["focus_distance"].asReal()),.1f,256.f);return true;
}
void AeloFlycam::update(LLVector3& position,LLVector3& focus,LLVector3& up){
 if(!running)return;
 if(!gAgent.getRegion() || gAgent.getRegion()->getRegionID()!=region || gAgent.getTeleportState()!=LLAgent::TELEPORT_NONE ||
    gAgentCamera.cameraMouselook() || gAgentCamera.cameraCustomizeAvatar() || LLViewerJoystick::instance().getOverrideCamera()) {stop();return;}
 if(!gFocusMgr.getAppHasFocus()){if(worldLook && gFocusMgr.getMouseCapture()==worldLook)gFocusMgr.setMouseCapture(nullptr);axes.clear();velocity.clear();turn=tilt=0.f;targetYaw=yaw;targetPitch=pitch;targetRoll=roll;AeloPhoto::pause();}
 else if(LLFrameTimer::getElapsedSeconds()>inputUntil){axes.clear();turn=tilt=0.f;}
 F32 rollInput=0.f;LLVector3 frameAxes=axes;F32 frameTurn=turn,frameTilt=tilt;
 // Global camera input: independent of the floater draw/focus cycle.
 const bool accept=acceptsCameraInput();
 if(accept && gKeyboard && !(gKeyboard->currentMask(true)&(MASK_CONTROL|MASK_ALT))){
  auto down=[](KEY key){return gKeyboard->getKeyDown(key)?1.f:0.f;};
  frameAxes+=LLVector3(down('W')-down('S'),down('A')-down('D'),down('E')-down('Q'));
  frameTurn+=down(KEY_LEFT)-down(KEY_RIGHT);frameTilt+=down(KEY_UP)-down(KEY_DOWN);
 }
 auto& joystick=LLViewerJoystick::instance();
 if(gSavedSettings.getBOOL("AeloFlycamController")){
  GamepadInput pad;
  if(readGamepad(pad)){
   controllerStatus="Xbox-compatible controller connected.";
   if(accept){frameAxes+=LLVector3(pad.forward,pad.left,pad.up);frameTurn+=pad.yaw;frameTilt+=pad.pitch;rollInput=pad.roll;}
  }else if(joystick.isJoystickInitialized()){
   controllerStatus="Joystick connected: "+joystick.getDescription();
   if(accept){
    joystick.updateStatus();
    auto axis=[&](const char* key){const S32 index=gSavedSettings.getS32(key);return index<0||index>5?0.f:AeloFlycamPolicy::axis(joystick.getJoystickAxis(U32(index)),gSavedSettings.getF32("AeloFlycamDeadZone"));};
    frameAxes+=LLVector3(-axis("AeloFlycamAxisForward"),-axis("AeloFlycamAxisStrafe"),-axis("AeloFlycamAxisLift"));
    frameTurn-=axis("AeloFlycamAxisYaw");frameTilt+=axis("AeloFlycamAxisPitch")*(gSavedSettings.getBOOL("AeloFlycamInvertY")?1.f:-1.f);rollInput=axis("AeloFlycamAxisRoll");
   }
  }else controllerStatus="No supported controller detected. Connect an Xbox-compatible pad on Windows, or configure a joystick.";
 }else controllerStatus="Controller disabled: enable it below.";
 if(!accept){frameAxes.clear();frameTurn=frameTilt=rollInput=0.f;}
 if(AeloPhoto::playing()){AeloPhoto::tick();frameAxes.clear();frameTurn=frameTilt=rollInput=0.f;}
 const F32 dt=AeloFlycamPolicy::step(LLFrameTimer::getFrameDeltaTimeF32());
 const F32 rate=llclamp(gSavedSettings.getF32("AeloFlycamTurnSpeed"),.1f,4.f);
 targetYaw+=frameTurn*rate*dt;targetPitch=AeloFlycamPolicy::pitch(targetPitch+frameTilt*rate*dt);targetRoll+=rollInput*rate*dt;
 const F32 lookBlend=AeloFlycamPolicy::blend(dt,llclamp(gSavedSettings.getF32("AeloFlycamLookSmooth"),0.f,1.f));
 yaw=AeloFlycamPolicy::angle(yaw,targetYaw,lookBlend);pitch=lerp(pitch,targetPitch,lookBlend);roll=AeloFlycamPolicy::angle(roll,targetRoll,lookBlend);
 const LLVector3 forward(std::cos(pitch)*std::cos(yaw),std::cos(pitch)*std::sin(yaw),std::sin(pitch));
 const LLVector3 left(-std::sin(yaw),std::cos(yaw),0.f);
 LLVector3 wish=forward*frameAxes.mV[0]+left*frameAxes.mV[1]+LLVector3::z_axis*frameAxes.mV[2];
 if(wish.lengthSquared()>1.f)wish.normalize();
 wish*=llclamp(gSavedSettings.getF32("AeloFlycamSpeed"),.1f,30.f);
 velocity=lerp(velocity,wish,AeloFlycamPolicy::blend(dt,llclamp(gSavedSettings.getF32(wish.lengthSquared()<.00001f?"AeloFlycamBrake":"AeloFlycamSmooth"),0.f,1.f)));
 positionGlobal+=LLVector3d(velocity*dt);
 // Keep the camera within a useful local streaming radius. Never teleport the avatar.
 LLVector3d offset=positionGlobal-gAgent.getPositionGlobal();
 if(offset.lengthSquared()>256.0*256.0){offset.normalize();positionGlobal=gAgent.getPositionGlobal()+offset*256.0;velocity.clear();}
 position=gAgent.getPosAgentFromGlobal(positionGlobal);focus=position+forward*focusDistance;up=LLVector3::z_axis;up.rotVec(roll,forward);
 gAgentCamera.clearGeneralKeys();
}
bool LLFloaterAeloFlycam::postBuild(){
 getChild<LLButton>("studio")->setClickedCallback([](LLUICtrl*,const LLSD&){LLFloaterReg::showInstance("aelo_photo_studio");});
 getChild<LLButton>("controller_setup")->setClickedCallback([](LLUICtrl*,const LLSD&){LLFloaterReg::showInstance("pref_joystick");});
 auto* container=getChild<LLPanel>("look_pad");
 LLPanel::Params p;p.name="aelo_look_capture";p.rect=container->getLocalRect();p.follows.flags=FOLLOWS_ALL;
 container->addChild(new LookPad(p));
 getChild<LLButton>("start")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  if(AeloFlycam::start())setFocus(true);
  else getChild<LLTextBox>("status")->setText(std::string("Exit posing, joystick flycam or appearance editing first; wait for teleport/login to finish."));
 });
 getChild<LLButton>("stop")->setClickedCallback([](LLUICtrl*,const LLSD&){AeloFlycam::stop();});
 return true;
}
void LLFloaterAeloFlycam::draw(){
 const bool on=AeloFlycam::active();
 if(mWasActive && !on)getChild<LLTextBox>("status")->setText(std::string("Flycam stopped. Normal avatar controls restored."));
 mWasActive=on;
 getChild<LLButton>("start")->setEnabled(!on);getChild<LLButton>("stop")->setEnabled(on);
 if(on)getChild<LLTextBox>("status")->setText(std::string(acceptsCameraInput()?"Flycam active. Right-drag the world to look; Esc exits.":"Camera input paused while typing or app unfocused."));
 getChild<LLTextBox>("controller_status")->setText(controllerStatus);
 LLFloater::draw();
}
bool LLFloaterAeloFlycam::handleKeyHere(KEY key,MASK mask){
 if(AeloFlycam::active() && key==KEY_ESCAPE){AeloFlycam::stop();return true;}
 if(AeloFlycam::active() && (key=='W'||key=='A'||key=='S'||key=='D'||key=='Q'||key=='E'||key==KEY_LEFT||key==KEY_RIGHT||key==KEY_UP||key==KEY_DOWN))return true;
 return LLFloater::handleKeyHere(key,mask);
}
void LLFloaterAeloFlycam::onClose(bool quitting){AeloFlycam::stop();LLFloater::onClose(quitting);}
