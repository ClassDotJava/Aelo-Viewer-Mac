/** Region-bound photo scenes, no simulator objects or avatar teleports.
 * SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaelophotostudio.h"
#include "llaeloflycam.h"
#include "llaeloflycampolicy.h"
#include "llagent.h"
#include "llviewerregion.h"
#include "llviewercontrol.h"
#include "llviewercamera.h"
#include "llbutton.h"
#include "lllineeditor.h"
#include "llcombobox.h"
#include "llcheckboxctrl.h"
#include "llspinctrl.h"
#include "lltextbox.h"
#include "llfloaterreg.h"
#include "llframetimer.h"
#include "llfilepicker.h"
#include "llsdserialize.h"
#include "llsdutil_math.h"
#include "llenvironment.h"
#include "llsettingsvo.h"
#include "llviewerwindow.h"
#include "llimagepng.h"
#include "llselectmgr.h"
#include "llviewerobjectlist.h"
#include "llviewerobject.h"
#include "llsnapshotmodel.h"
#include <fstream>
#include <cmath>
namespace {
bool suppressTags=false;
LLSD path;
S32 segment=0;
F64 began=0.,pausedAt=0.;
bool moving=false,paused=false,looping=false;
LLUUID trackedObject;
const char* lookKeys[]={"RenderHDREnabled","RenderExposure","RenderCASSharpness","RenderDepthOfField","CameraFNumber",
 "AurexaGraphicsEnabled","AurexaGraphicsContrast","AurexaGraphicsSaturation","AurexaGraphicsWarmth","AurexaGraphicsStrength","AurexaGraphicsToneMix",
 "AurexaEffectsLUT","AurexaEffectsLUTStrength","AurexaEffectsVignette","AurexaEffectsGrain","AurexaEffectsChromatic","AurexaEffectsVibrance","AurexaEffectsBlackPoint","AurexaEffectsWhitePoint","AurexaEffectsGamma","AurexaEffectsFade"};
LLSD scenes(){auto s=gSavedPerAccountSettings.getLLSD("AeloPhotoScenes");return s.isMap()?s:LLSD::emptyMap();}
void store(const LLSD& s){gSavedPerAccountSettings.setLLSD("AeloPhotoScenes",s);}
std::string title(LLFloater* f){auto name=f->getChild<LLLineEditor>("scene_name")->getText();LLStringUtil::trim(name);return name;}
bool validFrame(const LLSD& s){
 if(!s.isMap() || s["region"].asUUID().isNull() || !s["position"].isArray() || s["position"].size()!=3 || !ll_vector3d_from_sd(s["position"]).isFinite())return false;
 for(const char* k:{"yaw","pitch","roll","fov","seconds","hold"})if(!s[k].isReal() || !std::isfinite(s[k].asReal()))return false;
 if(s.has("look")){
  if(!s["look"].isMap())return false;
  for(const char* key:lookKeys)if(s["look"].has(key)){
   const auto value=s["look"][key];auto control=gSavedSettings.getControl(key);
   if(!control || value.type()!=control->getValue().type())return false;
   if(value.isReal() && (!std::isfinite(value.asReal()) || std::abs(value.asReal())>1000.))return false;
  }
 }
 if(s.has("focus_distance") && (!s["focus_distance"].isReal() || !std::isfinite(s["focus_distance"].asReal()) || s["focus_distance"].asReal()<.1 || s["focus_distance"].asReal()>256.))return false;
 return std::abs(s["pitch"].asReal())<=1.5 && s["fov"].asReal()>=.1 && s["fov"].asReal()<=2.5 && s["seconds"].asReal()>=.1 && s["seconds"].asReal()<=120. && s["hold"].asReal()>=0. && s["hold"].asReal()<=120.;
}
void applyLook(const LLSD& frame){
 const LLSD values=frame["look"];
 for(const char* key:lookKeys)if(values.has(key))if(auto c=gSavedSettings.getControl(key))c->setValue(values[key]);
 if(frame["sky"].isMap()){
  auto sky=LLSettingsVOSky::buildSky(frame["sky"]);
  if(sky){auto& env=LLEnvironment::instance();env.setEnvironment(LLEnvironment::ENV_LOCAL,sky);env.setSelectedEnvironment(LLEnvironment::ENV_LOCAL,LLEnvironment::TRANSITION_INSTANT);}
 }
 gSavedSettings.setBOOL("AurexaEffectsCompare",false);
}
LLSD interpolate(const LLSD& a,const LLSD& b,F32 t){
 LLSD s=a;
 s["position"]=ll_sd_from_vector3d(ll_vector3d_from_sd(a["position"])*(1.-t)+ll_vector3d_from_sd(b["position"])*F64(t));
 for(const char* k:{"yaw","roll"})s[k]=AeloFlycamPolicy::angle(F32(a[k].asReal()),F32(b[k].asReal()),t);
 for(const char* k:{"pitch","fov"})s[k]=F32(a[k].asReal()*(1.-t)+b[k].asReal()*t);
 if(trackedObject.notNull()){
  if(auto* object=gObjectList.findObject(trackedObject)){
   const auto delta=gAgent.getPosGlobalFromAgent(object->getRenderPosition())-ll_vector3d_from_sd(s["position"]);
   const F64 distance=delta.length();if(distance>.1){s["yaw"]=std::atan2(delta.mdV[1],delta.mdV[0]);s["pitch"]=F64(AeloFlycamPolicy::pitch(F32(std::asin(llclamp(delta.mdV[2]/distance,-1.,1.)))));s["focus_distance"]=distance;}
  }
 }
 return s;
}
bool capturePNG(const std::string& file,S32 width,S32 height,bool cutout,F32 farLimit){
 struct TagGuard{bool before=suppressTags;TagGuard(){suppressTags=gSavedSettings.getBOOL("AeloPhotoHideTags");}~TagGuard(){suppressTags=before;}} tagGuard;
 LLPointer<LLImageRaw> rgb=new LLImageRaw;
 if(!gViewerWindow->rawSnapshot(rgb,width,height,false,false,false,false,true,false,false,LLSnapshotModel::SNAPSHOT_TYPE_COLOR))return false;
 LLPointer<LLImageRaw> output=rgb;
 if(cutout){
  LLPointer<LLImageRaw> depth=new LLImageRaw;
  if(!gViewerWindow->rawSnapshot(depth,width,height,false,false,false,false,true,false,false,LLSnapshotModel::SNAPSHOT_TYPE_DEPTH) || rgb->getWidth()!=depth->getWidth() || rgb->getHeight()!=depth->getHeight())return false;
  output=new LLImageRaw(rgb->getWidth(),rgb->getHeight(),4);
  const F32 nearPlane=LLViewerCamera::getInstance()->getNear(),farPlane=LLViewerCamera::getInstance()->getFar();
  for(S32 i=0;i<rgb->getWidth()*rgb->getHeight();++i){
   const U8* color=rgb->getData()+i*rgb->getComponents();U8* dst=output->getData()+i*4;
   dst[0]=color[0];dst[1]=color[1];dst[2]=color[2];
   const F32 metres=nearPlane+F32(depth->getData()[i*depth->getComponents()])/255.f*(farPlane-nearPlane);
   dst[3]=metres<=farLimit?255:0;
  }
 }
 LLPointer<LLImagePNG> png=new LLImagePNG;return png->encode(output,0.f) && png->save(file);
}
}
bool AeloPhoto::hidingTags(){return suppressTags;}
bool AeloPhoto::playing(){return moving && !paused;}
void AeloPhoto::pause(){if(moving&&!paused){paused=true;pausedAt=LLFrameTimer::getElapsedSeconds();}}
void AeloPhoto::stop(){moving=paused=false;path=LLSD();trackedObject.setNull();}
void AeloPhoto::tick(){
 if(!playing() || path.size()<2)return;
 if(trackedObject.notNull() && !gObjectList.findObject(trackedObject)){pause();return;}
 const auto& a=path[segment];const auto& b=path[segment+1];
 const F64 elapsed=LLFrameTimer::getElapsedSeconds()-began-a["hold"].asReal();
 const F32 fraction=llclamp(F32(elapsed/b["seconds"].asReal()),0.f,1.f);
 if(!AeloFlycam::restore(interpolate(a,b,b["ease"].asBoolean()?AeloFlycamPolicy::ease(fraction):fraction))){stop();return;}
 if(fraction>=1.f){
  if(segment==path.size()-2 && elapsed<b["seconds"].asReal()+b["hold"].asReal())return;
  ++segment;began=LLFrameTimer::getElapsedSeconds();
  if(segment>=path.size()-1){if(looping){segment=0;AeloFlycam::restore(path[0]);}else stop();}
 }
}
void LLFloaterAeloPhotoStudio::status(const std::string& message){getChild<LLTextBox>("status")->setText(message);}
void LLFloaterAeloPhotoStudio::refresh(){
 const auto selected=getChild<LLComboBox>("scenes")->getValue();auto* list=getChild<LLComboBox>("scenes");list->removeall();const LLSD all=scenes();
 for(auto i=all.beginMap();i!=all.endMap();++i)list->add(i->first,i->first);list->setValue(selected);
 auto* frames=getChild<LLComboBox>("frames");const auto frame=frames->getValue();frames->removeall();const auto data=all[title(this)]["frames"];
 for(S32 i=0;i<data.size();++i)frames->add(std::to_string(i+1)+" · "+data[i]["name"].asString(),LLSD(i));frames->setValue(frame);
}
void LLFloaterAeloPhotoStudio::saveFrame(){
 if(!gAgent.getRegion()){status("Sign in and wait for the region to load.");return;}
 const auto name=title(this);if(name.empty() || utf8str_to_wstring(name).size()>48){status("Name your scene (1–48 characters).");return;}
 auto all=scenes();if(all.size()>=32&&!all.has(name)){status("You have 32 scenes. Delete one first.");return;}
 auto& frames=all[name]["frames"];if(!frames.isArray())frames=LLSD::emptyArray();if(frames.size()>=64){status("Maximum 64 viewpoints per scene.");return;}
 auto s=AeloFlycam::capture();
 if(frames.size() && frames[0]["region"].asUUID()!=s["region"].asUUID()){status("Use a new scene for this region.");return;}
 s["name"]=getChild<LLLineEditor>("frame_name")->getText().substr(0,96);s["seconds"]=getChild<LLSpinCtrl>("seconds")->getValue().asReal();s["hold"]=getChild<LLSpinCtrl>("hold")->getValue().asReal();s["ease"]=getChild<LLCheckBoxCtrl>("easing")->getValue().asBoolean();
 for(const auto* key:lookKeys)if(auto c=gSavedSettings.getControl(key))s["look"][key]=c->getValue();
 if(auto sky=LLEnvironment::instance().getCurrentSky())s["sky"]=sky->getSettings();
 frames.append(s);store(all);refresh();getChild<LLComboBox>("frames")->setValue(frames.size()-1);status("Saved viewpoint with lens, roll, sky and color settings. Recall stays local to this region.");
}
void LLFloaterAeloPhotoStudio::recall(){
 const auto data=scenes()[title(this)]["frames"];const S32 n=getChild<LLComboBox>("frames")->getValue().asInteger();
 if(n<0||n>=data.size()){status("Select a saved viewpoint.");return;}
 AeloPhoto::stop();if(!AeloFlycam::restore(data[n])){status("Return to this viewpoint's region, within 256 m. Exit posing or native joystick flycam.");return;}
 if(getChild<LLCheckBoxCtrl>("restore_look")->getValue().asBoolean())applyLook(data[n]);
 status("Viewpoint recalled. Flycam holds your framing; Esc returns to your avatar.");
}
void LLFloaterAeloPhotoStudio::play(){
 if(moving && paused){began+=LLFrameTimer::getElapsedSeconds()-pausedAt;paused=false;return;}
 auto data=scenes()[title(this)]["frames"];if(data.size()<2){status("Save at least two viewpoints to make a camera path.");return;}
 for(const auto& s:llsd::inArray(data))if(!validFrame(s) || !gAgent.getRegion() || s["region"].asUUID()!=gAgent.getRegion()->getRegionID() || (ll_vector3d_from_sd(s["position"])-gAgent.getPositionGlobal()).length()>256.){status("All viewpoints must be in this region and within 256 m.");return;}
 if(!AeloFlycam::restore(data[0])){status("Exit posing, appearance editing or native joystick flycam first.");return;}
 if(getChild<LLCheckBoxCtrl>("restore_look")->getValue().asBoolean())applyLook(data[0]);
 trackedObject.setNull();
 if(getChild<LLCheckBoxCtrl>("track_selected")->getValue().asBoolean()){
  auto selected=LLSelectMgr::instance().getSelection();
  for(auto it=selected->begin();it!=selected->end();++it)if(auto* object=(*it)->getObject()){trackedObject=object->getID();break;}
  if(trackedObject.isNull()){status("Select a world object before enabling target tracking.");return;}
 }
 path=data;segment=0;began=LLFrameTimer::getElapsedSeconds();moving=true;paused=false;looping=getChild<LLCheckBoxCtrl>("loop")->getValue().asBoolean();status("Playing camera path. Pause to inspect; Stop holds the current view. Esc returns to avatar.");
}
void LLFloaterAeloPhotoStudio::transfer(bool importing){
 auto& picker=LLFilePicker::instance();
 if(importing){
  if(!picker.getOpenFile(LLFilePicker::FFLOAD_XML))return;
  std::ifstream in(picker.getFirstFile(),std::ios::binary|std::ios::ate);if(!in || in.tellg()>1024*1024){status("Scene file must be smaller than 1 MB.");return;}in.seekg(0);LLSD doc;
  if(LLSDSerialize::fromXML(doc,in)<=0 || doc["format"].asString()!="aelo-scene-1" || !doc["scene"]["frames"].isArray() || doc["scene"]["frames"].size()<1 || doc["scene"]["frames"].size()>64){status("Invalid Aelo scene file.");return;}
  for(const auto& s:llsd::inArray(doc["scene"]["frames"]))if(!validFrame(s)){status("Invalid camera values. Nothing imported.");return;}
  const auto name=title(this);auto all=scenes();if(name.empty()||name.size()>96||all.has(name)||all.size()>=32){status("Enter a new scene name; existing scenes are never overwritten on import.");return;}
  // Only allowlisted graphics values will ever be applied. No paths, commands or network URLs.
  all[name]=doc["scene"];store(all);refresh();status("Scene imported. Select a viewpoint to recall in its original region.");
 }else{
  const auto scene=scenes()[title(this)];if(!scene["frames"].isArray()){status("Save or select a scene first.");return;}
  if(!picker.getSaveFile(LLFilePicker::FFSAVE_XML,"Aelo-scene.xml"))return;
  std::ofstream out(picker.getFirstFile());LLSD doc;doc["format"]="aelo-scene-1";doc["scene"]=scene;LLSDSerialize::toPrettyXML(doc,out);status(out?"Scene exported. It contains camera locations and your saved sky settings.":"Could not write scene file.");
 }
}
bool LLFloaterAeloPhotoStudio::postBuild(){
 getChild<LLComboBox>("scenes")->setCommitCallback([this](LLUICtrl* c,const LLSD&){getChild<LLLineEditor>("scene_name")->setText(c->getValue().asString());refresh();});
 getChild<LLButton>("apply_lens")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  AeloPhoto::stop();auto state=AeloFlycam::capture();const F64 mm=getChild<LLSpinCtrl>("lens_mm")->getValue().asReal();
  state["fov"]=2.*std::atan(12./mm);state["roll"]=getChild<LLSpinCtrl>("roll")->getValue().asReal()*DEG_TO_RAD;state["focus_distance"]=getChild<LLSpinCtrl>("focus_distance")->getValue().asReal();
  status(AeloFlycam::restore(state)?"Lens applied. 35 mm-equivalent vertical sensor; enable depth of field in Graphics for focus blur.":"Cannot take camera control yet. Exit posing/native flycam and try again.");
 });
 getChild<LLButton>("save")->setClickedCallback([this](LLUICtrl*,const LLSD&){saveFrame();});
 getChild<LLButton>("recall")->setClickedCallback([this](LLUICtrl*,const LLSD&){recall();});
 getChild<LLButton>("play")->setClickedCallback([this](LLUICtrl*,const LLSD&){play();});
 getChild<LLButton>("pause")->setClickedCallback([](LLUICtrl*,const LLSD&){AeloPhoto::pause();});
 getChild<LLButton>("stop")->setClickedCallback([](LLUICtrl*,const LLSD&){AeloPhoto::stop();});
 getChild<LLButton>("remove")->setClickedCallback([this](LLUICtrl*,const LLSD&){auto all=scenes();const auto name=title(this);const S32 i=getChild<LLComboBox>("frames")->getValue().asInteger();if(!all.has(name)||i<0||i>=all[name]["frames"].size())return;AeloPhoto::stop();all[name]["frames"].erase(i);if(all[name]["frames"].size()==0)all.erase(name);store(all);refresh();status("Viewpoint removed; empty scenes are removed automatically.");});
 for(const auto* name:{"import","export"})getChild<LLButton>(name)->setClickedCallback([this,name](LLUICtrl*,const LLSD&){transfer(std::string(name)=="import");});
 for(const auto& p: {std::make_pair("flycam","aelo_flycam"),std::make_pair("graphics","aurexa_graphics"),std::make_pair("lighting","aurexa_environment"),std::make_pair("snapshot","snapshot")}){const std::string target=p.second;getChild<LLButton>(p.first)->setClickedCallback([target](LLUICtrl*,const LLSD&){LLFloaterReg::showInstance(target);});}
 getChild<LLButton>("capture")->setClickedCallback([this](LLUICtrl*,const LLSD&){auto& picker=LLFilePicker::instance();if(!picker.getSaveFile(LLFilePicker::FFSAVE_PNG,"Aelo-photo.png"))return;mCaptureFile=picker.getFirstFile();AeloPhoto::pause();mCaptureAt=LLFrameTimer::getElapsedSeconds()+getChild<LLSpinCtrl>("countdown")->getValue().asReal()+.01;});
 getChild<LLButton>("exit")->setClickedCallback([](LLUICtrl*,const LLSD&){AeloFlycam::stop();});
 return true;
}
void LLFloaterAeloPhotoStudio::onOpen(const LLSD& key){LLFloater::onOpen(key);refresh();}
void LLFloaterAeloPhotoStudio::draw(){
 if(moving && paused && mCaptureAt==0.)status("Camera path paused. Resume when ready; reselect a target if it is no longer loaded.");
 if(mCaptureAt>0.){
  const F64 remaining=mCaptureAt-LLFrameTimer::getElapsedSeconds();
  if(remaining>0.)status("Capture in "+std::to_string(S32(std::ceil(remaining)))+"…");
  else{mCaptureAt=0.;if(!mCaptureFile.empty()){
   const bool cutout=getChild<LLCheckBoxCtrl>("cutout")->getValue().asBoolean();
   const S32 size=llclamp(getChild<LLSpinCtrl>("resolution")->getValue().asInteger(),256,4096);
   const bool ok=capturePNG(mCaptureFile,size,size,cutout,F32(getChild<LLSpinCtrl>("cutout_distance")->getValue().asReal()));
   status(ok?"PNG saved. Use Snapshot for other aspect ratios and capture options.":"Capture failed. Reduce resolution and try again.");
  }}
 }
 LLFloater::draw();
}
void LLFloaterAeloPhotoStudio::onClose(bool quitting){mCaptureAt=0.;AeloPhoto::stop();LLFloater::onClose(quitting);}
