/** Isolated RP manager. No simulator writes, teleports, or shared needs. LGPL-2.1-only. */
#include "llviewerprecompiledheaders.h"
#include "llaurexarp.h"
#include "llviewercontrol.h"
#include "llsdutil.h"
#include "llaurexarpobjects.h"
#include "llaurexarpfood.h"
#include "llaurexarpwardrobe.h"
#include "llaurexatheme.h"
#include "llaurexarpstyle.h"
#include "llagent.h"
#include "llvoavatarself.h"
#include <memory>
#include "workqueue.h"
#include "llviewerregion.h"
#include "llviewercontrol.h"
#include "llframetimer.h"
#include "llfloaterreg.h"
#include "llsdjson.h"
#include "lldir.h"
#include "llfile.h"
#include "llchat.h"
#include "llui.h"
#include "lluicolortable.h"
#include "llfloaterimnearbychat.h"
#include "llrender2dutils.h"
#include "llviewercamera.h"

namespace {
LLUUID account;LLSD state,configuration;AurexaRPStats::Values values{{100,100,100,100}};
bool running=false,dirty=false,saving=false,saveAgain=false;F64 nextTick=0,lastTick=0,nextSave=0;std::string message="Roleplay is off.";
std::map<std::string,LLColor4> colorsBefore;LLColor4 startupBefore;
std::array<int,4> warningState{{0,0,0,0}};
std::string path(){return gDirUtilp->getExpandedFilename(LL_PATH_PER_SL_ACCOUNT,"aurexa-roleplay.json");}
LLSD array(const AurexaRPStats::Values& v){LLSD out=LLSD::emptyArray();for(double n:v)out.append(n);return out;}
void skin(bool on){
 if(on){startupBefore=gSavedSettings.getColor4("AurexaStartupAccent");for(const char* key:{"AurexaText","AurexaMuted","AurexaControl","AurexaSelected","AurexaSelectedInk","AurexaSurfaceTint","AurexaFocus","AurexaGlassTint","InventoryMouseOverColor","InventoryFocusOutlineColor","ScrollBGStripeColor","ScrollBgWriteableColor","ScrollBgReadOnlyColor"})colorsBefore[key]=LLUIColorTable::instance().getColor(key).get();}
 if(on){const auto palette=configuration["skin"];const auto read=[&](const char* key,LLColor4& color){if(palette[key].isArray()&&palette[key].size()==4)for(int i=0;i<4;++i)color.mV[i]=F32(std::clamp(palette[key][i].asReal(),0.,1.));};read("surface",AurexaRPStyle::surfaceColor);read("raised",AurexaRPStyle::raisedColor);read("accent",AurexaRPStyle::accentColor);read("ink",AurexaRPStyle::inkColor);read("muted",AurexaRPStyle::mutedColor);}
 gSavedSettings.setBOOL("AurexaRoleplayActive",on);AurexaTheme::apply();if(!on){for(const auto& pair:colorsBefore)LLUIColorTable::instance().setColor(pair.first,pair.second);colorsBefore.clear();gSavedSettings.setColor4("AurexaStartupAccent",startupBefore);}}
}
LLSD AurexaRP::readJSON(const std::string& file,size_t limit){
 std::unique_ptr<FILE,decltype(&fclose)> input(LLFile::fopen(file,LLFILE_MODE("rb")),&fclose);if(!input)return LLSD();if(fseek(input.get(),0,SEEK_END)!=0)return LLSD();const long size=ftell(input.get());if(size<0||size>long(limit)||fseek(input.get(),0,SEEK_SET)!=0)return LLSD();std::string text(size_t(size),char(0));if(fread(text.data(),1,text.size(),input.get())!=text.size())return LLSD();
 boost::system::error_code error;auto json=boost::json::parse(text,error);return error?LLSD():LlsdFromJson(json);
}
bool AurexaRP::writeJSON(const std::string& file,const LLSD& value){
 const auto tmp=file+".tmp",backup=file+".bak";{FILE* stream=LLFile::fopen(tmp,LLFILE_MODE("wb"));if(!stream)return false;const auto text=boost::json::serialize(LlsdToJson(value));const bool written=fwrite(text.data(),1,text.size(),stream)==text.size();const bool closed=fclose(stream)==0;if(!written||!closed){LLFile::remove(tmp);return false;}}
 const bool exists=LLFile::isfile(file);if(exists){LLFile::remove(backup);if(LLFile::rename(file,backup)!=0){LLFile::remove(tmp);return false;}}
 if(LLFile::rename(tmp,file)!=0){if(exists)LLFile::rename(backup,file);return false;}return true;
}
bool AurexaRP::enabled(){return gAgent.getID().notNull()&&gSavedPerAccountSettings.getBOOL("AurexaRPEnabled");}
bool AurexaRP::active(){return running&&account==gAgent.getID();}
void AurexaRP::setEnabled(bool on){gSavedPerAccountSettings.setBOOL("AurexaRPEnabled",on);nextTick=0;update();}
LLSD& AurexaRP::data(){dirty=true;return state;}
const LLSD& AurexaRP::config(){return configuration;}
const AurexaRPStats::Values& AurexaRP::stats(){return values;}
std::string AurexaRP::status(){return message;}
void AurexaRP::setStatus(const std::string& value){message=value.substr(0,300);}
void AurexaRP::notice(const std::string& text){
 setStatus(text);LLChat chat;chat.mText="Roleplay: "+text;chat.mSourceType=CHAT_SOURCE_SYSTEM;if(auto* floater=LLFloaterReg::getTypedInstance<LLFloaterIMNearbyChat>("nearby_chat"))floater->addMessage(chat,false,LLSD());
}
void AurexaRP::setStats(const AurexaRPStats::Values& next){values=next;for(auto& n:values)n=AurexaRPStats::finite(n);dirty=true;}
void AurexaRP::restore(const LLSD& effects,double scale){if(!active()||!std::isfinite(scale)||scale<0||!effects.isArray()||effects.size()!=4)return;auto v=values;for(int i=0;i<4;++i){const double n=effects[i].asReal();if(std::isfinite(n))v[i]=AurexaRPStats::finite(v[i]+std::clamp(n,-100.,100.)*scale);}setStats(v);}
void AurexaRP::save(){
 if(account.isNull()||account!=gAgent.getID()||!dirty)return;
 if(saving){saveAgain=true;return;}
 auto main=LL::WorkQueue::getInstance("mainloop"),worker=LL::WorkQueue::getInstance("General");if(!main||!worker)return;
 state["version"]=1;state["avatar"]=account;state["stats"]=array(values);
 const auto snapshot=state;const auto file=path();const auto owner=account;saving=true;dirty=false;
 if(!main->postTo(worker,[file,snapshot](){return writeJSON(file,snapshot);},[owner](bool ok){saving=false;const bool again=saveAgain;saveAgain=false;if(!ok&&account==owner){dirty=true;setStatus("RP data could not be saved. Check your account folder permissions.");}if(again)save();})){saving=false;dirty=true;}
}
void AurexaRP::shutdown(){save();running=false;AurexaRPObjects::reset();AurexaRPFood::reset();AurexaRPWardrobe::reset();if(gSavedSettings.getBOOL("AurexaRoleplayActive"))skin(false);LLFloaterReg::hideInstance("aurexa_rp_hud");}
void AurexaRP::update(){
 const F64 now=LLFrameTimer::getElapsedSeconds();if(now<nextTick)return;nextTick=now+1.;
 if(account!=gAgent.getID()){
  shutdown();account=gAgent.getID();state=LLSD::emptyMap();values={{100,100,100,100}};warningState={{0,0,0,0}};lastTick=now;nextSave=now+30.;
  configuration=readJSON(gDirUtilp->getExpandedFilename(LL_PATH_APP_SETTINGS,"aurexa_roleplay.json"));
  if(account.notNull()){auto loaded=readJSON(path());if(!loaded.isMap())loaded=readJSON(path()+".bak");if(loaded["version"].asInteger()==1&&loaded["avatar"].asString()==account.asString()){state=loaded;for(int i=0;i<4;++i)if(loaded["stats"][i].isReal()||loaded["stats"][i].isInteger())values[i]=AurexaRPStats::finite(loaded["stats"][i].asReal());}}
  if(!state["objects"].isArray()||state["objects"].size()>64)state["objects"]=LLSD::emptyArray();if(!state["food"].isArray()||state["food"].size()>128)state["food"]=configuration["food_defaults"];dirty=true;
 }
 const bool next=enabled()&&gAgent.getRegion()&&gAgent.getTeleportState()==LLAgent::TELEPORT_NONE&&isAgentAvatarValid()&&gAgentAvatarp->isFullyLoaded()&&configuration.isMap();
 if(next!=running){running=next;lastTick=now;skin(running);if(running){LLFloaterReg::showInstance("aurexa_rp_hud");setStatus("Roleplay enabled. Your needs are local to this account.");}else{LLFloaterReg::hideInstance("aurexa_rp_hud");AurexaRPObjects::cancelPick();AurexaRPFood::reset();AurexaRPWardrobe::reset();setStatus("Roleplay paused. Stats retained and normal appearance restored.");save();}}
 const double dt=std::clamp(now-lastTick,0.,2.);lastTick=now;
 if(!running)return;
 const bool paused=gSavedPerAccountSettings.getBOOL("AurexaRPPauseAway")&&gAgent.getAFK();
 const auto rates=configuration["rates"];AurexaRPStats::Rates p;
 p.food=std::max(0.,rates["food_decay"].asReal());p.hygiene=std::max(0.,rates["hygiene_decay"].asReal());p.sanity=std::max(0.,rates["sanity_decay"].asReal());p.stress=std::max(0.,rates["stress_decay"].asReal());p.healthLoss=std::max(0.,rates["health_loss"].asReal());p.healthRegen=std::max(0.,rates["health_regen"].asReal());p.sanityRegen=std::max(0.,rates["sanity_regen"].asReal());p.warning=std::clamp(configuration["warning"].asReal(),1.,99.);p.critical=std::clamp(configuration["critical"].asReal(),0.,p.warning);
 const double speed=std::clamp(gSavedPerAccountSettings.getF32("AurexaRPDecayScale"),0.f,10.f);p.food*=speed;p.hygiene*=speed;p.sanity*=speed;p.stress*=speed;p.healthLoss*=speed;p.healthRegen*=speed;p.sanityRegen*=speed;AurexaRPStats::step(values,p,dt,paused);
 if(!paused){AurexaRPObjects::update(dt);AurexaRPFood::update();}dirty=true;
 for(int i=0;i<4;++i){const int stage=values[i]<=p.critical?2:values[i]<=p.warning?1:0;if(stage>warningState[i]){static const char* names[]={"Health","Food","Hygiene","Sanity"};notice(std::string(names[i])+(stage==2?" is critical.":" is low."));if(gSavedPerAccountSettings.getBOOL("AurexaRPSounds"))make_ui_sound("UISndAlert");}warningState[i]=stage;}
 if(now>=nextSave){nextSave=now+std::clamp(configuration["save_seconds"].asReal(),5.,120.);save();}
}
void AurexaRP::drawOverlay(S32 width,S32 height){
 if(!active()||!gSavedPerAccountSettings.getBOOL("AurexaRPConsequences")||values[0]>configuration["critical"].asReal()||width<1||height<1)return;
 const S32 edge=llmax(1,llmin(width,height)/5);for(int n=0;n<16;++n){const S32 a=n*edge/16,b=(n+1)*edge/16;const LLColor4 c(0,0,0,.025f*(1.f-F32(n)/16.f));gl_rect_2d(a,height,width-a,height-b,c);gl_rect_2d(a,b,width-a,a,c);gl_rect_2d(a,height-a,b,a,c);gl_rect_2d(width-b,height-a,width-a,a,c);}
}
