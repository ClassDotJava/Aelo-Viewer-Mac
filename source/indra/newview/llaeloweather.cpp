// SPDX-License-Identifier: LGPL-2.1-only
#include "llviewerprecompiledheaders.h"
#include "llaeloweather.h"
#include "llaelophotostudio.h"
#include "llagent.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "llfocusmgr.h"
#include "llframetimer.h"
#include "llglslshader.h"
#include "lllineeditor.h"
#include "lltextbox.h"
#include "llviewercamera.h"
#include "llviewercontrol.h"
#include "llviewerobject.h"
#include "pipeline.h"
#include <cmath>
#include <glm/gtc/type_ptr.hpp>

namespace AeloWeather
{
namespace
{
constexpr const char* keys[]={"AeloWeatherEnabled","AeloWeatherRain","AeloWeatherSnow","AeloWeatherFog","AeloWeatherWetness","AeloWeatherWind","AeloWeatherSpeed","AeloWeatherShelter"};
LLUUID account,session;F64 previous=0.,nextShelter=0.;F32 phase=0.f;bool sheltered=false;
F32 amount(const char* key,F32 high=1.f){const F32 value=gSavedSettings.getF32(key);return std::isfinite(value)?llclamp(value,0.f,high):0.f;}
void preset(const std::string& id)
{
    F32 rain=0.f,snow=0.f,fog=0.f,wet=0.f;
    if(id=="rain"){rain=.65f;fog=.2f;wet=.65f;}
    else if(id=="storm"){rain=1.f;fog=.55f;wet=1.f;}
    else if(id=="snow"){snow=.75f;fog=.35f;}
    else if(id=="mist"){fog=.65f;wet=.25f;}
    else if(id!="clear")
    {
        const auto saved=gSavedPerAccountSettings.getLLSD("AeloWeatherPresets");restore(saved[id]);return;
    }
    gSavedSettings.setF32("AeloWeatherRain",rain);gSavedSettings.setF32("AeloWeatherSnow",snow);
    gSavedSettings.setF32("AeloWeatherFog",fog);gSavedSettings.setF32("AeloWeatherWetness",wet);
    gSavedSettings.setBOOL("AeloWeatherEnabled",id!="clear");
}
void choices(LLComboBox* box)
{
    box->removeall();
    for(const auto& entry:std::vector<std::pair<std::string,std::string>>{{"Clear","clear"},{"Rain","rain"},{"Storm","storm"},{"Snow","snow"},{"Drifting mist","mist"}})box->add(entry.first,entry.second);
    const auto saved=gSavedPerAccountSettings.getLLSD("AeloWeatherPresets");
    for(auto it=saved.beginMap();it!=saved.endMap();++it)box->add(it->first,it->first);
    box->setValue("clear");
}
}

LLSD snapshot()
{
    LLSD result=LLSD::emptyMap();for(const auto* key:keys)result[key]=gSavedSettings.getControl(key)->getValue();return result;
}
bool restore(const LLSD& value)
{
    if(!value.isMap())return false;
    for(const auto* key:keys)
    {
        const auto field=value[key];const bool flag=std::string(key)=="AeloWeatherEnabled"||std::string(key)=="AeloWeatherShelter";
        if(flag?!field.isBoolean():!field.isReal()||!std::isfinite(field.asReal())||field.asReal()<0.||field.asReal()>(std::string(key)=="AeloWeatherWind"?360.:std::string(key)=="AeloWeatherSpeed"?2.:1.))return false;
    }
    for(const auto* key:keys)gSavedSettings.getControl(key)->setValue(value[key]);return true;
}
void tick()
{
    const F64 now=LLFrameTimer::getElapsedSeconds();
    if(account!=gAgent.getID()||session!=gAgent.getSessionID())
    {account=gAgent.getID();session=gAgent.getSessionID();gSavedSettings.setBOOL("AeloWeatherEnabled",false);phase=0.f;nextShelter=0.;}
    if(gSavedSettings.getBOOL("AeloWeatherEnabled")&&gFocusMgr.getAppHasFocus()&&!gSavedSettings.getBOOL("AurexaReducedMotion"))
        phase+=F32(llclamp(now-previous,0.,.1))*amount("AeloWeatherSpeed",2.f);
    previous=now;
    if(!gSavedSettings.getBOOL("AeloWeatherEnabled")||!gAgent.getRegion()||now<nextShelter)return;
    nextShelter=now+.5;sheltered=false;
    if(gSavedSettings.getBOOL("AeloWeatherShelter"))
    {
        const auto camera=LLViewerCamera::instance().getOrigin();LLVector4a start,end;
        start.set(camera.mV[0],camera.mV[1],camera.mV[2]+.3f,0.f);
        end.set(camera.mV[0],camera.mV[1],camera.mV[2]+48.f,0.f);
        auto* roof=gPipeline.lineSegmentIntersectInWorld(start,end,false,false,true,false,nullptr);
        sheltered=roof&&!roof->isAvatar()&&!roof->isAttachment();
    }
}
bool bind(LLGLSLShader& shader,bool permitted)
{
    const bool enabled=permitted&&gAgent.getRegion()&&!gDisconnected&&gSavedSettings.getBOOL("AeloWeatherEnabled");
    const F32 rain=enabled&&!sheltered?amount("AeloWeatherRain"):0.f,snow=enabled&&!sheltered?amount("AeloWeatherSnow"):0.f;
    const F32 fog=enabled?amount("AeloWeatherFog"):0.f,wet=enabled&&!sheltered?amount("AeloWeatherWetness"):0.f;
    shader.uniform4f(LLStaticHashedString("aeloWeather"),rain,snow,fog,wet);
    if(rain+snow+fog+wet<=0.f)return false;
    const F32 heading=amount("AeloWeatherWind",360.f)*DEG_TO_RAD;
    shader.uniform4f(LLStaticHashedString("aeloWeatherWind"),std::cos(heading)*.35f,std::sin(heading)*.35f,phase,0.f);
    const auto& camera=LLViewerCamera::instance();
    const auto inverseProjection=glm::inverse(glm::make_mat4((const F32*)camera.getProjection().mMatrix));
    const auto inverseView=glm::inverse(glm::make_mat4((const F32*)camera.getModelview().mMatrix));
    shader.uniformMatrix4fv(LLStaticHashedString("aeloWeatherInvProjection"),1,GL_FALSE,glm::value_ptr(inverseProjection));
    shader.uniformMatrix4fv(LLStaticHashedString("aeloWeatherInvView"),1,GL_FALSE,glm::value_ptr(inverseView));
    return true;
}
bool Floater::postBuild()
{
    auto* box=getChild<LLComboBox>("preset");choices(box);
    box->setCommitCallback([this](LLUICtrl*,const LLSD&){preset(getChild<LLComboBox>("preset")->getValue().asString());});
    for(const char* name:{"rain","snow","fog","wet"})getChild<LLUICtrl>(name)->setCommitCallback([](LLUICtrl* control,const LLSD&){
        if(control->getValue().asReal()>0.)gSavedSettings.setBOOL("AeloWeatherEnabled",true);
    });
    getChild<LLButton>("apply_preset")->setClickedCallback([this](LLUICtrl*,const LLSD&){preset(getChild<LLComboBox>("preset")->getValue().asString());});
    getChild<LLButton>("clear")->setClickedCallback([](LLUICtrl*,const LLSD&){gSavedSettings.setBOOL("AeloWeatherEnabled",false);});
    getChild<LLButton>("save")->setClickedCallback([this](LLUICtrl*,const LLSD&)
    {
        auto name=getChild<LLLineEditor>("preset_name")->getText();LLStringUtil::trim(name);
        if(name.empty()||name.size()>48||name=="clear"||name=="rain"||name=="storm"||name=="snow"||name=="mist")return;
        auto saved=gSavedPerAccountSettings.getLLSD("AeloWeatherPresets");if(!saved.isMap())saved=LLSD::emptyMap();
        if(saved.size()>=32&&!saved.has(name))return;
        saved[name]=AeloWeather::snapshot();gSavedPerAccountSettings.setLLSD("AeloWeatherPresets",saved);choices(getChild<LLComboBox>("preset"));getChild<LLComboBox>("preset")->setValue(name);
    });
    getChild<LLButton>("delete")->setClickedCallback([this](LLUICtrl*,const LLSD&)
    {
        auto saved=gSavedPerAccountSettings.getLLSD("AeloWeatherPresets");saved.erase(getChild<LLComboBox>("preset")->getValue().asString());
        gSavedPerAccountSettings.setLLSD("AeloWeatherPresets",saved);choices(getChild<LLComboBox>("preset"));
    });
    return true;
}
void Floater::draw()
{
    std::string message;
    if(!gSavedSettings.getBOOL("AeloWeatherEnabled"))message="Weather off. Choose a preset or raise an effect slider to preview it.";
    else if(!LLPipeline::sRenderDeferred)message="Weather needs the deferred renderer. Enable graphics rendering, then retry.";
    else if(AeloPhoto::isolatingSubjects())message="Weather is hidden in transparent/isolation mode. Restore the full scene to preview it.";
    else if(sheltered&&gSavedSettings.getBOOL("AeloWeatherShelter"))message="Roof above camera: rain/snow paused. Uncheck Pause underneath shelter to preview them here.";
    else if(amount("AeloWeatherRain")+amount("AeloWeatherSnow")+amount("AeloWeatherFog")+amount("AeloWeatherWetness")<=0.f)message="Weather enabled, with all effects at zero. Choose Snow, Rain or another preset.";
    else {message=amount("AeloWeatherSnow")>0.f?"Snow active locally.":amount("AeloWeatherRain")>0.f?"Rain active locally.":"Local weather active.";
        if(gSavedSettings.getBOOL("AurexaReducedMotion")||amount("AeloWeatherSpeed",2.f)==0.f)message+=" Motion paused by Reduce Motion or speed zero.";
        else message+=" Included in normal photos and Replay.";}
    getChild<LLTextBox>("status")->setText(message);
    LLFloater::draw();
}
}
