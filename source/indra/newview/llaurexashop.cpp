/** Aelo decorations. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaelonowplaying.h"
#include "llaurexashop.h"
#include "llaurexaexperiencepolicy.h"
#include "llaurexatheme.h"
#include "llaurexathemeclicks.h"
#include "llaurexaaudio.h"
#include "llaurexaglass.h"
#include "llaurexapremium.h"
#include "llaurexaoverhead.h"
#include "llchat.h"
#include "llaurexasocial.h"
#include "llcallingcard.h"
#include "llaurexaprofiledraw.h"
#include "llagent.h"
#include "llvoavatar.h"
#include "llviewertexture.h"
#include "llavatariconctrl.h"
#include "llavatarpropertiesprocessor.h"
#include "llaurexarlv.h"
#include <cmath>
#include "llnotificationsutil.h"
#include "llviewerobject.h"
#include "llviewerobjectlist.h"
#include "llviewermessage.h"
#include "lltransactiontypes.h"
#include "llavataractions.h"
#include "llbutton.h"
#include "lllineeditor.h"
#include "lliconctrl.h"
#include "llcombobox.h"
#include "llcommandhandler.h"
#include "llfloaterreg.h"
#include "llsecapi.h"
#include "llurldispatcher.h"
#include "llstring.h"
#include <algorithm>
#include "lltextbox.h"
#include "llviewercontrol.h"
#include "llcorehttputil.h"
#include "llcoros.h"
#include "llui.h"
#include "llframetimer.h"
#include "llsdutil.h"
#include <map>
#include <functional>
namespace {
struct RemoteArt { LLSD item; };
std::map<std::string,RemoteArt> remoteArt;
std::string artEndpoint;
std::string endpoint();
LLSD stored();
void registerArt(const LLSD& items) {
 const auto base=endpoint();
 if(artEndpoint!=base){remoteArt.clear();artEndpoint=base;}
 for(const auto& item:llsd::inArray(items)) {
  const auto id=item["id"].asString(),hash=item["asset"].asString(),kind=item["kind"].asString();
  if(id.size()!=23 || id.substr(0,7)!="custom_" || id.substr(7).find_first_not_of("0123456789abcdef")!=std::string::npos)continue;
  if(hash.size()!=64 || hash.find_first_not_of("0123456789abcdef")!=std::string::npos)continue;
  if(kind!="banner" && kind!="border" && kind!="card" && kind!="frame" && kind!="nametag")continue;
  if(item["frames"].asInteger()<1 || item["frames"].asInteger()>16 || !std::isfinite(item["fps"].asReal()) || item["fps"].asReal()<1.0 || item["fps"].asReal()>12.0)continue;
  if(remoteArt.size()<512 || remoteArt.count(id))remoteArt[id].item=item;
 }
}
std::string collection(const std::string& item) {
 for(const auto* name:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem"}){const std::string stem=name;if(item==stem+"_bundle"||item==stem+"_chat"||item==stem+"_theme"||item==stem+"_text_effect"||item==stem+"_font_effect"||item==stem+"_banner"||item==stem+"_border"||item==stem+"_card"||item==stem+"_frame"||item==stem+"_nametag")return stem;}return "";
}
bool known(const std::string& item) {
 if(!collection(item).empty())return true;
 for(const char* stem:{"puppy_cloud","ribbon_daydream","love_letter","peach_paws","lilac_wishes","sugar_bows"})
  if(item==std::string(stem)+"_banner" || item==std::string(stem)+"_border" || item==std::string(stem)+"_nametag")return true;
 for(const char* stem:{"gothic_eclipse","sakura_starlight","lofi_afterhours","velvet_cathedral","lunar_moth","crimson_reverie","sakura_shrine","kitsune_twilight","wisteria_dream","rainy_day_records","midnight_matcha"})
  for(const char* kind:{"banner","border","card","frame","nametag"})
   if(item==std::string(stem)+"_"+kind)return true;
 return artEndpoint==endpoint() && remoteArt.count(item)!=0;
}
std::string endpoint() {
 std::string url=gSavedSettings.getString("AurexaShopURL");
 LLStringUtil::trim(url);
 if(url.empty())url="https://decoration-shop-production-94e1.up.railway.app";
 if(url.find("://")==std::string::npos)url="https://"+url;
 while(!url.empty() && url.back()=='/') url.pop_back();
 if(url.find("https://")!=0 || url.find_first_of("?#@ \r\n")!=std::string::npos) return "";
 return url;
}
void fetch(const std::string& base,const std::string& path,const std::string& token,const LLSD& data,std::function<void(LLSD)> done) {
 LLCoros::instance().launch("AurexaShop",[base,path,token,data,done]() {
  auto adapter=std::make_shared<LLCoreHttpUtil::HttpCoroutineAdapter>("AurexaShop",LLCore::HttpRequest::DEFAULT_POLICY_ID);
  auto http=std::make_shared<LLCore::HttpRequest>();auto options=std::make_shared<LLCore::HttpOptions>();auto headers=std::make_shared<LLCore::HttpHeaders>();
  options->setTimeout(15); options->setSSLVerifyPeer(true); options->setSSLVerifyHost(true);
  if(!token.empty()) headers->append("Authorization","Bearer "+token);
  LLSD result=data.isUndefined()?adapter->getJsonAndSuspend(http,base+path,options,headers):adapter->postJsonAndSuspend(http,base+path,data,options,headers);
  auto code=LLCoreHttpUtil::HttpCoroutineAdapter::getStatusFromLLSD(result[LLCoreHttpUtil::HttpCoroutineAdapter::HTTP_RESULTS]);
  result.erase(LLCoreHttpUtil::HttpCoroutineAdapter::HTTP_RESULTS);
  result["http_status"]=int(code.getType());
  if(!code && !result.has("error")) result["error"]="Shop unavailable. Do not pay again; retry Refresh or contact the owner.";
  done(result);
 });
}
LLUIImagePtr artwork(const std::string& item) {
 if(!known(item))return LLUIImagePtr();
 const auto remote=remoteArt.find(item);
 if(remote==remoteArt.end()) {
  const int frame=gSavedSettings.getBOOL("AurexaReducedMotion")?0:int(std::fmod(LLFrameTimer::getElapsedSeconds()*8.0,12.0));
  return LLUI::getUIImage("AurexaDecor_"+item+"_"+std::to_string(frame));
 }
 struct Loaded { LLUIImagePtr image; F64 touched=0; int frame=-1; };
 static std::map<std::string,Loaded> loaded;
 const auto& data=remote->second.item;
 const std::string url=endpoint()+"/assets/"+data["asset"].asString()+".png";
 auto found=loaded.find(url);
 if(found==loaded.end()) {
  if(loaded.size()>=64) {
   auto oldest=std::min_element(loaded.begin(),loaded.end(),[](const auto& a,const auto& b){return a.second.touched<b.second.touched;});
   loaded.erase(oldest);
  }
  auto* texture=LLViewerTextureManager::getFetchedTextureFromUrl(url,FTT_DEFAULT,false,LLGLTexture::BOOST_UI);
  if(!texture)return LLUIImagePtr();
  texture->addTextureStats(1048576.f);
  Loaded entry;entry.image=new LLUIImage(url,LLPointer<LLTexture>(texture));
  found=loaded.emplace(url,entry).first;
 }
 auto& entry=found->second;
 if(auto* fetched=dynamic_cast<LLViewerFetchedTexture*>(static_cast<LLTexture*>(entry.image->getImage())))fetched->addTextureStats(1048576.f);
 entry.touched=LLFrameTimer::getElapsedSeconds();
 const int frame=gSavedSettings.getBOOL("AurexaReducedMotion")?0:int(std::fmod(entry.touched*data["fps"].asReal(),F64(data["frames"].asInteger())));
 if(entry.frame!=frame){entry.frame=frame;const F32 x=F32(frame%4)*.25f,y=1.f-F32(frame/4)*.25f;entry.image->setClipRegion(LLRectf(x,y,x+.25f,y-.25f));}
 return entry.image;
}
std::string frameStyle(const std::string& item) {
 auto style=collection(item);if(!style.empty())return style;
 if(item.find("lofi")!=std::string::npos||item.find("records")!=std::string::npos||item.find("matcha")!=std::string::npos)return "lofi_afterhours";
 if(item.find("crimson")!=std::string::npos)return "crimson_court";
 if(item.find("gothic")!=std::string::npos||item.find("cathedral")!=std::string::npos||item.find("moth")!=std::string::npos)return "gothic_eclipse";
 if(item.find("sakura")!=std::string::npos||item.find("wisteria")!=std::string::npos||item.find("kitsune")!=std::string::npos)return "sakura_daydream";
 return "velvet_senpai";
}
void art(const std::string& item,const LLRect& rect,bool cover=false,F32 opacity=1.f) {
 const bool border=item.size()>7 && item.compare(item.size()-7,7,"_border")==0;
 const bool frame=item.size()>6 && item.compare(item.size()-6,6,"_frame")==0;
 if(known(item) && remoteArt.count(item)==0 && (border||frame)) {
  const bool motion=!gSavedSettings.getBOOL("AurexaReducedMotion");
  // Keep each purchased design's original corners at their native size.
  // Only the transparent center and narrow edge strips stretch with the window.
  auto original=artwork(item);
  if(original) {
   const F32 corner=border?.15f:.22f;
   original->setScaleRegion(LLRectf(corner,1.f-corner,1.f-corner,corner));
   original->draw(rect,LLColor4::white%opacity);
  }
  AurexaPremium::frame(frameStyle(item),rect,F32(LLFrameTimer::getElapsedSeconds()),motion,opacity,border,!original);
  return;
 }
 auto image=artwork(item);
 const auto uploaded=remoteArt.find(item);
 if(image && uploaded!=remoteArt.end()) {
  // Uploaded art is a 4x4 animation atlas, not a standalone nine-slice texture.
  // Draw exactly one cell inside the destination. Whole-atlas corner sizes
  // otherwise exceed small avatar borders and create inverted/stretched strips.
  const LLColor4 tint(1.f,1.f,1.f,opacity);
  const auto uv=cover ? AurexaProfileDraw::clippedCover(image->getClipRegion(),
    image->getWidth(),image->getHeight(),rect.getWidth(),rect.getHeight()) : image->getClipRegion();
  AurexaProfileDraw::rounded(rect,cover?14.f:0.f,tint,tint,image->getImage(),uv);
  return;
 }
 if(image) {
  const LLColor4 tint(1.f,1.f,1.f,opacity);
  if(cover) AurexaProfileDraw::rounded(rect,14.f,tint,tint,image->getImage(),
    AurexaProfileDraw::clippedCover(image->getClipRegion(),image->getWidth(),image->getHeight(),rect.getWidth(),rect.getHeight()));
  else image->draw(rect,tint);
 }
}
struct Cached { LLSD equipped,style,music; std::string role; F64 musicUntil=0,expires=0, touched=0, presenceUntil=0, effectRefresh=0; U64 serial=0; bool pending=false; };
std::map<std::string,Cached> profiles;
U64 profileSerial=0;
LLRect relative(LLView* view,LLView* parent) {
 S32 x=0,y=0;view->localPointToOtherView(0,0,&x,&y,parent);
 return LLRect(x,y+view->getRect().getHeight(),x+view->getRect().getWidth(),y);
}
LLSD profileItems(const LLUUID& avatar,bool effects=false) {
 if(avatar.isNull())return LLSD();
 const std::string base=endpoint();if(base.empty())return LLSD();
 const std::string key=base+"/profiles/"+avatar.asString();
 if(!profiles.count(key) && profiles.size()>=256) {
  auto victim=profiles.end();for(auto it=profiles.begin();it!=profiles.end();++it)if(!it->second.pending && (victim==profiles.end() || it->second.touched<victim->second.touched))victim=it;
  if(victim==profiles.end())return LLSD();profiles.erase(victim);
 }
 auto& entry=profiles[key];const F64 now=LLFrameTimer::getElapsedSeconds();
 entry.touched=now;
 static F64 nextRequest=0;
 const auto pending=std::count_if(profiles.begin(),profiles.end(),[](const auto& pair){return pair.second.pending;});
 if((now>=entry.expires-5.0 || (effects && now>=entry.effectRefresh)) && !entry.pending && now>=nextRequest && pending<4) {
  nextRequest=now+.15;
  const U64 serial=++profileSerial;entry.serial=serial;
  entry.pending=true; // Refresh ahead of expiry; never render beyond the verified TTL.
  fetch(base,"/profiles/"+avatar.asString(),"",LLSD(),[key,base,serial,avatar](LLSD data){
   if(endpoint()!=base)return;
   auto it=profiles.find(key);if(it==profiles.end() || it->second.serial!=serial)return;
   it->second.pending=false;it->second.expires=LLFrameTimer::getElapsedSeconds()+60.0;
   it->second.effectRefresh=LLFrameTimer::getElapsedSeconds()+15.0;
   it->second.presenceUntil=LLFrameTimer::getElapsedSeconds()+llclamp(data["text_effect_presence_ttl"].asReal(),0.0,75.0);
   if(!data.has("error") && LLUUID(data["avatar"].asString())==avatar){registerArt(data["decorations"]);it->second.equipped=data["equipped"];it->second.role=data["role"].asString();it->second.style=data["role_style"];it->second.music=data["music"];it->second.musicUntil=LLFrameTimer::getElapsedSeconds()+llclamp(data["music"]["ttl"].asReal(),0.,75.);}else {it->second.equipped=LLSD();it->second.role.clear();it->second.style=LLSD();it->second.music=LLSD();it->second.musicUntil=0.;it->second.presenceUntil=0.;}
  });
 }
 return now<entry.expires?entry.equipped:LLSD();
}
}
namespace {
std::string activeChat;LLUUID experienceOwner;F64 nextExperience=0.;
F64 nextPresence=0.;bool presenceBusy=false;U64 presenceGeneration=0;std::string presenceIdentity;
void updatePresence(){
 const auto base=endpoint();const std::string token=stored()["token"].asString();
 const auto agent=gAgentID;const std::string identity=base+agent.asString()+token;
 if(identity!=presenceIdentity){presenceIdentity=identity;++presenceGeneration;presenceBusy=false;nextPresence=0.;profiles.clear();}
 // Const lookup prevents inserting null song fields into an empty map.
 // Those fields would make the server reject the text-effect heartbeat.
 const LLSD music=gSavedPerAccountSettings.getBOOL("AeloShareSpotify")?AeloMusic::metadata():LLSD::emptyMap();
 const bool hide=gSavedPerAccountSettings.getBOOL("AeloHideRole");
 const std::string identityState=identity+music["title"].asString()+"\n"+music["artist"].asString()+(hide?"hidden":"visible");
 static std::string lastState;if(identityState!=lastState){lastState=identityState;nextPresence=0.;}
 const F64 now=LLFrameTimer::getElapsedSeconds();
 if(agent.isNull() || !gAgent.getRegion() || token.empty() || base.empty() || presenceBusy || now<nextPresence)return;
 presenceBusy=true;nextPresence=now+25.;const U64 generation=presenceGeneration;
 LLSD body;body["client"]="aurexa";body["text_effect_protocol"]=1;body["hide_role"]=hide;body["music"]=music;
 fetch(base,"/viewer-presence",token,body,[base,agent,generation](LLSD data){
  if(generation!=presenceGeneration || base!=endpoint() || agent!=gAgentID)return;
  presenceBusy=false;
  if(data.has("error") || LLUUID(data["avatar"].asString())!=agent){
   LL_WARNS("AeloShop") << "Text-effect heartbeat rejected (HTTP " << data["http_status"].asInteger() << "). Refresh the shop connection." << LL_ENDL;return;
  }
  auto& cache=profiles[base+"/profiles/"+agent.asString()];
  cache.equipped=data["equipped"];cache.role=data["role"].asString();cache.style=data["role_style"];cache.music=data["music"];cache.musicUntil=LLFrameTimer::getElapsedSeconds()+llclamp(data["music"]["ttl"].asReal(),0.,75.);cache.expires=LLFrameTimer::getElapsedSeconds()+60.;
  cache.effectRefresh=LLFrameTimer::getElapsedSeconds()+15.;
  cache.presenceUntil=LLFrameTimer::getElapsedSeconds()+llclamp(data["text_effect_presence_ttl"].asReal(),0.0,75.0);
  cache.pending=false;cache.serial=++profileSerial;
 });
}
}
void AurexaShop::updateExperience(){
 AeloMusic::update();
 syncThemes();
 if(experienceOwner!=gAgentID){experienceOwner=gAgentID;activeChat.clear();gSavedSettings.setString("AurexaActivePremiumTheme","");nextExperience=0.;AurexaTheme::apply();}
 const F64 now=LLFrameTimer::getElapsedSeconds();if(now<nextExperience || gAgentID.isNull())return;nextExperience=now+1.;
 updatePresence();
 const LLSD equipped=profileItems(gAgentID);
 const std::string theme=gSavedPerAccountSettings.getBOOL("AurexaUsePremiumTheme")?collection(equipped["theme"].asString()):"";
 activeChat=gSavedPerAccountSettings.getBOOL("AurexaUseChatPack")?collection(equipped["chat"].asString()):"";
 if(activeChat.empty() && gSavedPerAccountSettings.getBOOL("AurexaUseChatPack") && AeloCoastal::supported(theme))activeChat=theme;
 if(theme!=gSavedSettings.getString("AurexaActivePremiumTheme")){gSavedSettings.setString("AurexaActivePremiumTheme",theme);AurexaTheme::apply();}
}
LLUIImagePtr AurexaShop::chatImage(){return activeChat.empty()?LLUIImagePtr():artwork(activeChat+"_card");}
bool AurexaShop::chatStyled(){return !activeChat.empty();}
LLColor4 AurexaShop::chatSurface(bool mine){
 if(AeloCoastal::supported(activeChat))return AeloCoastal::surface(activeChat,mine);
 if(activeChat=="sakura_daydream")return mine?LLColor4(.97f,.83f,.90f,1.f):LLColor4(.99f,.94f,.96f,1.f);
 if(activeChat=="seaside_reverie")return mine?LLColor4(.76f,.91f,.94f,1.f):LLColor4(.92f,.97f,.98f,1.f);
 LLColor4 base(.10f,.09f,.14f,1.f);
 if(activeChat=="crimson_court")base=LLColor4(.16f,.07f,.10f,1.f);
 else if(activeChat=="lofi_afterhours")base=LLColor4(.15f,.12f,.10f,1.f);
 else if(activeChat=="velvet_senpai")base=LLColor4(.17f,.10f,.16f,1.f);
 else if(activeChat=="static_hearts")base=LLColor4(.10f,.13f,.10f,1.f);
 else if(activeChat=="mecha_pulse")base=LLColor4(.06f,.13f,.16f,1.f);
 if(mine)for(S32 i=0;i<3;++i)base.mV[i]+=.06f;
 return base;
}
void AurexaShop::drawChatBubble(const LLRect& rect,F32 age,bool own,F32 alpha){
 if(activeChat.empty())return;
 const bool motion=!gSavedSettings.getBOOL("AurexaReducedMotion");
 AurexaPremium::bubble(activeChat,rect,age,own,motion,gSavedSettings.getF32("AurexaChatEffectIntensity"),alpha);
}
LLColor4 AurexaShop::chatInk(){
 if(activeChat.empty())return LLUIColorTable::instance().getColor("AurexaText").get();
 return AurexaPremium::light(activeChat)?LLColor4(.10f,.12f,.18f,1.f):LLColor4(.97f,.98f,1.f,1.f);
}
LLColor4 AurexaShop::chatText(bool,F32){return chatInk();}
AurexaTextFX::Settings AurexaShop::chatGlyphEffect(const LLUUID& sender,bool dark){
 if(sender.isNull() || !gSavedSettings.getBOOL("AurexaChatTextEffects"))return {};
 const auto items=profileItems(sender,true);
 const auto found=profiles.find(endpoint()+"/profiles/"+sender.asString());
 if(found==profiles.end() || LLFrameTimer::getElapsedSeconds()>=found->second.presenceUntil)return {};
 const auto id=items["text_effect"].asString();
 if(id.size()<12 || id.substr(id.size()-12)!="_text_effect")return {};
 return AurexaTextFX::make(collection(id),F32(std::fmod(LLFrameTimer::getElapsedSeconds(),3600.)),
   gSavedSettings.getF32("AurexaLetterEffectIntensity"),!gSavedSettings.getBOOL("AurexaReducedMotion"),dark);
}
F32 AurexaShop::chatTextShift(bool,F32){return 0.f;}
F32 AurexaShop::chatFade(F32 elapsed){return gSavedSettings.getBOOL("AurexaReducedMotion")?1.f:AurexaChat::arrivalAlpha(elapsed);}
F32 AurexaShop::chatArrival(F32 elapsed){
 if(gSavedSettings.getBOOL("AurexaReducedMotion"))return 0.f;
 const F32 speed=activeChat=="lofi_afterhours"||activeChat=="seaside_reverie"?.75f:activeChat=="mecha_pulse"||activeChat=="static_hearts"?1.25f:1.f;
 return AurexaChat::arrivalOffset(elapsed*speed,false);
}
void AurexaShop::notifyChat(){
 if(activeChat.empty() || !gSavedSettings.getBOOL("AurexaChatPackSounds"))return;
 static F64 next=0.;const F64 now=LLFrameTimer::getElapsedSeconds();if(now<next)return;next=now+.8;
 const LLUUID sound(AurexaThemeClicks::forTheme(activeChat+"_chat").uuid);if(LLUI::getInstance()->mAudioCallback && AurexaAudio::prepareClick(sound))LLUI::getInstance()->mAudioCallback(sound);
}
namespace {
void identityChanged(const LLUUID& avatar,const std::string& signature){
 static std::map<LLUUID,std::string> displayed;auto old=displayed.find(avatar);
 if((old==displayed.end() && !signature.empty()) || (old!=displayed.end() && old->second!=signature)){
  LLVOAvatar::invalidateNameTag(avatar);if(signature.empty())displayed.erase(avatar);
  else{if(displayed.size()>=512){displayed.clear();LLVOAvatar::invalidateNameTags();}displayed[avatar]=signature;}
 }
}
std::string shortLabel(const std::string& value,size_t limit){auto s=utf8str_to_wstring(value);if(s.size()>limit){s.resize(limit-1);s.push_back(0x2026);}return wstring_to_utf8str(s);}
}
LLSD AurexaShop::roleStyle(const LLUUID& avatar){
 if(avatar==gAgentID && gSavedPerAccountSettings.getBOOL("AeloHideRole"))return LLSD();
 profileItems(avatar);const auto it=profiles.find(endpoint()+"/profiles/"+avatar.asString());
 return it!=profiles.end() && LLFrameTimer::getElapsedSeconds()<it->second.expires?it->second.style:LLSD();
}
std::string AurexaShop::musicLabel(const LLUUID& avatar){
 LLSD music;
 if(avatar==gAgentID)music=AeloMusic::metadata();
 else{profileItems(avatar,true);const auto it=profiles.find(endpoint()+"/profiles/"+avatar.asString());if(it!=profiles.end() && LLFrameTimer::getElapsedSeconds()<it->second.musicUntil)music=it->second.music;}
 const auto title=music["title"].asString();if(title.empty())return "";
 return "     "+shortLabel(title,28)+(music["artist"].asString().empty()?"":" — "+shortLabel(music["artist"].asString(),22));
}
std::string AurexaShop::roleLabel(const LLUUID& avatar){
 const auto style=roleStyle(avatar);const auto icon=style["icon"].asString();
 const std::string label=style["label"].asString().empty()?"":(icon=="crown"?std::string("♛ "):icon=="star"?std::string("★ "):icon=="shield"?std::string("◆ "):std::string())+shortLabel(style["label"].asString(),24);
 identityChanged(avatar,label+style["color"].asString()+style["font"].asString()+style["size"].asString()+style["bold"].asString()+style["italic"].asString()+style["glow"].asString()+style["outline"].asString()+musicLabel(avatar));
 return label;
}
void AurexaShop::drawMusicIcon(const LLVector3& origin,const LLVector3& xAxis,const LLVector3& yAxis,F32 x,F32 y,F32 alpha){
 gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
 auto vertex=[&](F32 dx,F32 dy){const auto p=origin+xAxis*(x+dx*(4.f/3.f))+yAxis*(y+dy*(4.f/3.f));gGL.vertex3fv(p.mV);};
 gGL.color4f(.114f,.725f,.329f,alpha);gGL.begin(LLRender::TRIANGLE_FAN);vertex(0.f,0.f);
 for(S32 i=0;i<=32;++i){const F32 a=F32(i)*F_TWO_PI/32.f;vertex(std::cos(a)*6.f,std::sin(a)*6.f);}gGL.end();
 gGL.color4f(.02f,.06f,.03f,alpha);
 for(S32 row=0;row<3;++row){gGL.begin(LLRender::TRIANGLE_STRIP);for(S32 i=0;i<=12;++i){const F32 dx=-3.8f+F32(i)*.6f;const F32 dy=2.f-F32(row)*1.9f-.065f*dx*dx;vertex(dx,dy+.4f);vertex(dx,dy-.4f);}gGL.end();}
 gGL.color4f(1.f,1.f,1.f,1.f);
}
void AurexaShop::nameEffect(const LLUUID& avatar,LLColor4& color,bool light){
 if(!gSavedSettings.getBOOL("AurexaProfileDecorations"))return;
 if(AurexaSocial::nameColor(avatar,LLAvatarTracker::instance().isBuddy(avatar),color))return;
 const auto stem=collection(profileItems(avatar)["font_effect"].asString());if(stem.empty())return;
 LLColor4 accent=LLColor4::white;
 if(stem=="crimson_court")accent=LLColor4(0.9451f,0.79608f,0.65098f,1.f);
if(stem=="gothic_eclipse")accent=LLColor4(0.82745f,0.79216f,1.0f,1.f);
if(stem=="lofi_afterhours")accent=LLColor4(0.9451f,0.74902f,0.55294f,1.f);
if(stem=="sakura_daydream")accent=LLColor4(0.5098f,0.2902f,0.44706f,1.f);
if(stem=="velvet_senpai")accent=LLColor4(0.96471f,0.77647f,0.69804f,1.f);
if(stem=="static_hearts")accent=LLColor4(0.81569f,0.94902f,0.50196f,1.f);
if(stem=="seaside_reverie")accent=LLColor4(0.12941f,0.35294f,0.44706f,1.f);
if(stem=="mecha_pulse")accent=LLColor4(0.56863f,0.96863f,0.89412f,1.f);
 const F32 phase=gSavedSettings.getBOOL("AurexaReducedMotion")?.5f:.5f+.5f*sinf(F32(LLFrameTimer::getElapsedSeconds())*1.8f);
 // Slow pearlescent hue sweep: alpha and glyph shape never change.
 for(S32 i=0;i<3;++i)color.mV[i]=light?(.10f+.17f*accent.mV[i]*(.6f+.4f*phase)):(.75f+.25f*accent.mV[i]*(.6f+.4f*phase));
}
void AurexaShop::drawProfile(const LLUUID& avatar,LLView* panel,LLView* banner,LLView* picture) {
 if(!gSavedSettings.getBOOL("AurexaProfileDecorations"))return;
 const auto equipped=profileItems(avatar);
 if(banner)art(equipped["banner"].asString(),relative(banner,panel),true);
 if(picture)art(equipped["border"].asString(),relative(picture,panel));
}
void AurexaShop::drawCardBackground(const LLUUID& avatar,LLView* panel) {
 if(!gSavedSettings.getBOOL("AurexaProfileDecorations"))return;
 const auto equipped=profileItems(avatar);
 // Theme-adaptive wash; strong shapes live at the margins. Native text surfaces
 // are drawn afterwards and keep their original high-contrast theme colors.
 art(equipped["card"].asString(),panel->getLocalRect(),false,.24f);
}
void AurexaShop::drawCardFrame(const LLUUID& avatar,LLView* panel) {
 if(!gSavedSettings.getBOOL("AurexaProfileDecorations"))return;
 const auto equipped=profileItems(avatar);
 LLRect rect=panel->getLocalRect();rect.stretch(-3);
 art(equipped["frame"].asString(),rect);
}

namespace {
class PortraitObserver final : public LLAvatarPropertiesObserver {
public:
 std::map<LLUUID,F64> watched;
 F64 next=0;
 void request(const LLUUID& avatar) {
  const F64 now=LLFrameTimer::getElapsedSeconds();
  auto it=watched.find(avatar);
  if(now<next || (it!=watched.end() && now-it->second<120.0))return;
  auto* processor=LLAvatarPropertiesProcessor::getInstance();
  if(it==watched.end()) {
   if(watched.size()>=128){auto old=std::min_element(watched.begin(),watched.end(),[](const auto& a,const auto& b){return a.second<b.second;});processor->removeObserver(old->first,this);watched.erase(old);}
   processor->addObserver(avatar,this);
  }
  watched[avatar]=now;next=now+.25;
  processor->sendAvatarLegacyPropertiesRequest(avatar);
 }
 void processProperties(void* data,EAvatarProcessorType type) override {
  if(!data)return;
  LLUUID avatar,id;
  if(type==APT_PROPERTIES_LEGACY){auto* p=static_cast<LLAvatarLegacyData*>(data);avatar=p->avatar_id;id=p->image_id;}
  else if(type==APT_PROPERTIES){auto* p=static_cast<LLAvatarData*>(data);avatar=p->avatar_id;id=p->image_id;}
  else return;
  if(watched.count(avatar))LLAvatarIconIDCache::getInstance()->add(avatar,id);
 }
};
// A billboard in the native name-tag pixel basis: unaffected by scene exposure.
void billboard(LLTexture* texture,const LLRectf& uv,const LLRect& rect,
               const LLVector3& origin,const LLVector3& xAxis,const LLVector3& yAxis,F32 alpha,F32 radius=9.f) {
 if(!texture || rect.getWidth()<=0 || rect.getHeight()<=0)return;
 gGL.getTexUnit(0)->bind(texture);gGL.color4f(1.f,1.f,1.f,alpha);
 radius=llmin(radius,F32(llmin(rect.getWidth(),rect.getHeight()))*.5f);
 auto vertex=[&](F32 x,F32 y){
  const F32 u=(x-F32(rect.mLeft))/F32(rect.getWidth()),v=(y-F32(rect.mBottom))/F32(rect.getHeight());
  gGL.texCoord2f(uv.mLeft+u*uv.getWidth(),uv.mBottom+v*uv.getHeight());
  const LLVector3 position=origin+xAxis*x+yAxis*y;gGL.vertex3fv(position.mV);
 };
 gGL.begin(LLRender::TRIANGLE_FAN);vertex(F32(rect.mLeft+rect.mRight)*.5f,F32(rect.mBottom+rect.mTop)*.5f);
 for(int corner=0;corner<4;++corner){const F32 cx=corner==0||corner==3?F32(rect.mRight)-radius:F32(rect.mLeft)+radius;const F32 cy=corner<2?F32(rect.mTop)-radius:F32(rect.mBottom)+radius;
  for(int i=0;i<=8;++i){const F32 a=(F32(corner)+F32(i)/8.f)*1.57079632679f;vertex(cx+std::cos(a)*radius,cy+std::sin(a)*radius);}}
 vertex(F32(rect.mRight),F32(rect.mTop)-radius);gGL.end();gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);gGL.color4f(1.f,1.f,1.f,1.f);
}
}
bool AurexaShop::nameTagsEnabled() {
 return gSavedSettings.getBOOL("AurexaProfileDecorations") && gSavedSettings.getBOOL("AurexaNameTagDecorations") && !AurexaRLV::blocked("shownames");
}
bool AurexaShop::nameTagPortraitEnabled() {
 return nameTagsEnabled() && gSavedSettings.getBOOL("AurexaNameTagPortrait");
}
bool AurexaShop::drawNameTag(const LLUUID& avatar,const LLVector3& origin,const LLVector3& xAxis,const LLVector3& yAxis,const LLRect& rect,F32 alpha) {
 if(!nameTagsEnabled() || avatar.isNull())return false;
 const auto equipped=profileItems(avatar);auto image=artwork(equipped["nametag"].asString());
 if(image)billboard(image->getImage(),image->getClipRegion(),rect,origin,xAxis,yAxis,alpha);
 if(nameTagPortraitEnabled()) {
  const S32 bottom=rect.mBottom+(rect.getHeight()-40)/2;
  const LLRect portrait(rect.mLeft+8,bottom+40,rect.mLeft+48,bottom);
  static PortraitObserver observer;
  LLUUID* id=LLAvatarIconIDCache::getInstance()->get(avatar);
  bool drawn=false;
  if(!id)observer.request(avatar);
  else if(id->notNull()) {
   auto* texture=LLViewerTextureManager::getFetchedTexture(*id,FTT_DEFAULT,false,LLGLTexture::BOOST_UI);
   if(texture){texture->addTextureStats(4096.f);if(texture->isFullyLoaded()){
    billboard(texture,AurexaProfileDraw::cover(texture->getFullWidth(),texture->getFullHeight(),40,40),portrait,origin,xAxis,yAxis,alpha,11.f);drawn=true;
   }}
  }
  if(!drawn){auto fallback=LLUI::getUIImage("Generic_Person_Large");if(fallback)billboard(fallback->getImage(),fallback->getClipRegion(),portrait,origin,xAxis,yAxis,alpha,11.f);}
  auto border=artwork(equipped["border"].asString());
  if(border){LLRect borderRect=portrait;borderRect.stretch(3);billboard(border->getImage(),border->getClipRegion(),borderRect,origin,xAxis,yAxis,alpha,10.f);}
 }
 return image.notNull();
}

void LLFloaterAurexaShop::status(const std::string& text){getChild<LLTextBox>("status")->setText(text);}
namespace {
std::string storageKey() { return endpoint()+"/"+gAgentID.asString(); }
LLSD stored() {
 try { if(gSecAPIHandler)return gSecAPIHandler->getProtectedData("aurexa_shop",storageKey()); }
 catch(const LLProtectedDataException&) {}
 return LLSD();
}
void storeField(const std::string& name,const LLSD& value) {
 try { if(gSecAPIHandler){auto data=stored();data[name]=value;gSecAPIHandler->setProtectedData("aurexa_shop",storageKey(),data);gSecAPIHandler->syncProtectedMap();} }
 catch(const LLProtectedDataException&) {} // Session remains usable until logout.
}
}
namespace {
std::set<std::string> studioThemes;
LLUUID studioAgent;
std::string studioEndpoint,studioStatus="Connecting your purchases...";
F64 studioNext=0.;
bool studioBusy=false,studioSeen=false;
U64 studioGeneration=0;
void resetStudioIdentity() {
 if(studioAgent==gAgentID && studioEndpoint==endpoint())return;
 studioAgent=gAgentID;studioEndpoint=endpoint();studioThemes.clear();studioNext=0.;studioBusy=false;studioSeen=false;++studioGeneration;
 studioStatus="Connecting your purchases...";
}
}
void AurexaShop::acceptThemeAccount(const LLSD& account) {
 resetStudioIdentity();
 if(LLUUID(account["avatar"].asString())!=gAgentID || !account["owned"].isArray())return;
 std::set<std::string> next;
 for(const auto& item:llsd::inArray(account["owned"])) {
  const auto id=item.asString(),style=collection(id);
  if(!style.empty() && id==style+"_theme")next.insert(style);
 }
 bool unlocked=false;for(const auto& style:next)if(!studioThemes.count(style))unlocked=true;
 studioThemes=next;studioStatus=next.empty()?"No premium themes owned yet. Browse the Decoration Shop.":"Your purchased themes. Choose a card to apply.";
 if(studioSeen && unlocked)LLNotificationsUtil::add("AurexaThemesUnlocked",LLSD(),LLSD(),
  [](const LLSD& n,const LLSD& answer){if(LLNotificationsUtil::getSelectedOption(n,answer)==0)LLFloaterReg::showInstance("aurexa_theme",LLSD("premium"));return false;});
 studioSeen=true;studioNext=LLFrameTimer::getElapsedSeconds()+30.;
}
bool AurexaShop::ownsTheme(const std::string& style) {resetStudioIdentity();return studioThemes.count(style)!=0;}
std::string AurexaShop::themeStatus() {resetStudioIdentity();return studioStatus;}
void AurexaShop::syncThemes() {
 resetStudioIdentity();
 const F64 now=LLFrameTimer::getElapsedSeconds();
 if(studioBusy || now<studioNext || gAgentID.isNull() || endpoint().empty())return;
 studioNext=now+30.;const std::string token=stored()["token"].asString();
 if(token.empty()){studioStatus="Connect your shop account to restore purchased themes.";return;}
 studioBusy=true;const auto agent=gAgentID;const auto base=endpoint();const U64 generation=studioGeneration;
 fetch(base,"/me",token,LLSD(),[agent,base,generation](LLSD data){
  if(agent!=gAgentID || base!=endpoint() || generation!=studioGeneration)return;
  studioBusy=false;
  if(data.has("error")) {
   if(data["http_status"].asInteger()==401){studioThemes.clear();studioStatus="Reconnect your shop account to restore purchases.";}
   else studioStatus="Shop temporarily unavailable. Retry shortly.";
   return;
  }
  if(LLUUID(data["avatar"].asString())!=agent || !data["owned"].isArray()){studioThemes.clear();studioStatus="Could not verify purchases. Reconnect in the shop.";return;}
  AurexaShop::acceptThemeAccount(data);
 });
}
void AurexaShop::applyTheme(const std::string& style) {
 resetStudioIdentity();
 if(studioBusy || !ownsTheme(style))return;
 const auto token=stored()["token"].asString();if(token.empty()){studioStatus="Reconnect in the shop to apply this theme.";return;}
 studioBusy=true;studioStatus="Applying theme...";
 const auto agent=gAgentID;const auto base=endpoint();const U64 generation=studioGeneration;
 LLSD data;data["kind"]="theme";data["item"]=style+"_theme";
 fetch(base,"/equip",token,data,[agent,base,generation,style](LLSD result){
  if(agent!=gAgentID || base!=endpoint() || generation!=studioGeneration)return;
  studioBusy=false;
  if(result.has("error")){studioStatus=result["error"].asString();studioNext=0.;return;}
  if(LLUUID(result["avatar"].asString())!=agent || result["equipped"]["theme"].asString()!=style+"_theme") {studioStatus="Theme response could not be verified.";return;}
  gSavedPerAccountSettings.setBOOL("AurexaUsePremiumTheme",true);
  gSavedSettings.setString("AurexaActivePremiumTheme",style);AurexaTheme::apply();
  auto& cache=profiles[base+"/profiles/"+agent.asString()];cache.equipped=result["equipped"];cache.expires=LLFrameTimer::getElapsedSeconds()+60.;cache.pending=false;cache.serial=++profileSerial;
  nextExperience=0.;studioNext=0.;studioStatus="Theme applied.";
 });
}
namespace {
class AurexaShopLinkHandler final : public LLCommandHandler {
public:
 AurexaShopLinkHandler():LLCommandHandler("aurexa_shop",UNTRUSTED_CLICK_ONLY){}
 bool handle(const LLSD& tokens,const LLSD&,const std::string&,LLMediaCtrl*) override {
  if(tokens.size()!=3 || tokens[0].asString()!="connect" || gAgentID.isNull())return false;
  if(LLUUID(tokens[1].asString())!=gAgentID)return false;
  const auto code=tokens[2].asString();
  if(code.size()<20 || code.size()>128 || code.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")!=std::string::npos)return false;
  auto* shop=LLFloaterReg::showTypedInstance<LLFloaterAurexaShop>("aurexa_shop");
  if(shop)shop->connectCode(code);
  return shop!=nullptr;
 }
} shopLinkHandler;
}
LLSD LLFloaterAurexaShop::selected() const {
 for(const auto& item:llsd::inArray(mCatalog["items"]))if(item["id"].asString()==mSelected)return item;
 return LLSD();
}
bool LLFloaterAurexaShop::owns(const std::string& id) const {
 for(const auto& v:llsd::inArray(mAccount["owned"]))if(v.asString()==id)return true;
 return false;
}
void LLFloaterAurexaShop::connectCode(const std::string& code) {
 mPendingCode=code;
 status("Connecting your avatar securely...");
}
namespace {
class AurexaShopMessagePreview final:public LLPanel {
public:
 std::string style;F64 birth=-100.;
 AurexaShopMessagePreview():LLPanel(LLPanel::Params()){setMouseOpaque(false);}
 void draw() override {
  const F32 age=F32(LLFrameTimer::getElapsedSeconds()-birth);
  if(!style.empty() && age<8.f)AurexaPremium::bubble(style,getLocalRect(),age,true,!gSavedSettings.getBOOL("AurexaReducedMotion"),gSavedSettings.getF32("AurexaChatEffectIntensity"),getDrawContext().mAlpha);
 }
};
}
bool LLFloaterAurexaShop::postBuild() {
 for(const std::string tab:{"featured","browse","owned","favorites"})
  getChild<LLButton>(tab)->setClickedCallback([this,tab](LLUICtrl*,const LLSD&){mTab=tab;mPage=0;refreshList();});
 getChild<LLLineEditor>("search")->setKeystrokeCallback([this](LLLineEditor*,void*){mPage=0;refreshList();},nullptr);
 getChild<LLComboBox>("sort")->setCommitCallback([this](LLUICtrl*,const LLSD&){mPage=0;refreshList();});
 for(int i=0;i<8;++i) {
  getChild<LLButton>("choose_"+std::to_string(i))->setClickedCallback([this,i](LLUICtrl*,const LLSD&){
   if(i>=int(mVisible.size()))return;
   mSelected=mVisible[i]["id"].asString();refreshList();
  });
 }
 getChild<LLButton>("previous")->setClickedCallback([this](LLUICtrl*,const LLSD&){if(mPage>0)--mPage;refreshList();});
 getChild<LLButton>("next")->setClickedCallback([this](LLUICtrl*,const LLSD&){++mPage;refreshList();});
 getChild<LLButton>("favorite")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  if(mSelected.empty())return;
  if(mFavorites.count(mSelected))mFavorites.erase(mSelected);else mFavorites.insert(mSelected);
  LLSD list=LLSD::emptyArray();for(const auto& id:mFavorites)list.append(id);storeField("favorites",list);refreshList();
 });
 getChild<LLButton>("visit")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  const auto location=mCatalog["vendor_location"].asString();
  if(location.find("https://maps.secondlife.com/secondlife/")==0 || location.find("http://maps.secondlife.com/secondlife/")==0 || location.find("secondlife://")==0) {
   LLURLDispatcher::dispatchFromTextEditor(location,false);status("At the vendor: right-click Pay to buy, or touch for your free Connect Aelo link.");
  } else status("The owner has not set the vendor location yet. Please contact the shop owner.");
 });
 getChild<LLButton>("buy")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  if(mBusy || mPayDialog || owns(mSelected) || mPaymentSent.count(mSelected))return;
  const auto item=selected();if(item.isUndefined())return;
  LLSD data;data["item"]=item["id"];request("/checkout",data);
 });
 auto* sample=new AurexaShopMessagePreview;sample->setName("aurexa_message_preview_surface");sample->setRect(LLRect(232,238,824,210));addChildInBack(sample);
 getChild<LLButton>("preview_message")->setClickedCallback([this,sample](LLUICtrl*,const LLSD&){
  const auto item=selected();if(item["kind"].asString()!="chat" && item["kind"].asString()!="text_effect")return;
  mPreviewStyle=collection(item["id"].asString());mPreviewBirth=LLFrameTimer::getElapsedSeconds();
  sample->style=item["kind"].asString()=="text_effect"?activeChat:mPreviewStyle;sample->birth=mPreviewBirth;
  status("Preview only. Text effects and chat packs equip separately; no purchase is made.");
 });
 getChild<LLButton>("gift")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  if(mBusy || mPayDialog)return;
  const auto item=selected();if(item.isUndefined())return;
  const std::string id=item["id"].asString();
  const LLUUID recipient(getChild<LLLineEditor>("gift_recipient")->getText());
  if(recipient.isNull() || recipient==gAgentID){status("Enter another avatar's valid UUID from their profile.");return;}
  bool direct=false;for(const auto& owned:llsd::inArray(mAccount["purchased"]))if(owned.asString()==id)direct=true;
  if(!direct){status("Buy this item first. Bundle components cannot be gifted separately; send the whole bundle.");return;}
  LLSD args;args["ITEM"]=item["name"];args["RECIPIENT"]=recipient.asString();
  const auto handle=getHandle();const auto base=endpoint();const LLUUID agent=gAgentID;
  mPayDialog=true;
  LLNotificationsUtil::add("AurexaShopConfirmGift",args,LLSD(),[handle,base,agent,id,recipient](const LLSD& notification,const LLSD& response){
   auto* self=dynamic_cast<LLFloaterAurexaShop*>(handle.get());if(!self)return false;
   self->mPayDialog=false;
   if(LLNotificationsUtil::getSelectedOption(notification,response)!=0)return false;
   if(self->mBusy || base!=endpoint() || agent!=gAgentID)return false;
   LLUUID requestID;requestID.generate();LLSD data;data["item"]=id;data["recipient"]=recipient.asString();data["request_id"]=requestID.asString();
   self->request("/gifts",data);return false;
  });
 });
 getChild<LLComboBox>("slot")->setCommitCallback([this](LLUICtrl*,const LLSD&){mPage=0;refreshList();});
 getChild<LLComboBox>("collection")->setCommitCallback([this](LLUICtrl*,const LLSD&){mPage=0;refreshList();});
 getChild<LLButton>("refresh")->setClickedCallback([this](LLUICtrl*,const LLSD&){if(!mBusy)request("/catalog");});
 getChild<LLButton>("equip")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  const auto item=selected();if(item.isUndefined() || mBusy)return;
  LLSD data;data["item"]=item["id"];data["kind"]=item["kind"];request("/equip",data);
 });
 for(const std::string kind:{"banner","border","card","frame","nametag","font_effect","chat","theme","text_effect"})getChild<LLButton>("remove_"+kind)->setClickedCallback([this,kind](LLUICtrl*,const LLSD&){if(mBusy)return;LLSD data;data["kind"]=kind;data["item"]="";request("/equip",data);});
 refreshList();
 return true;
}
void LLFloaterAurexaShop::onOpen(const LLSD& key) {
 if(mAgent!=gAgentID || mEndpoint!=endpoint()) {
  mAgent=gAgentID;mGiftStatus.clear();mPaymentSent.clear();mPayDialog=false;mToken.clear();mAccount=LLSD();mPendingCode.clear();mFavorites.clear();
  const auto saved=stored();mToken=saved["token"].asString();
  for(const auto& id:llsd::inArray(saved["favorites"]))mFavorites.insert(id.asString());
 }
 LLFloater::onOpen(key);
 if(gFloaterView)gFloaterView->adjustToFitScreen(this,false);
 if(!mBusy)request("/catalog");
}
void LLFloaterAurexaShop::request(const std::string& path,const LLSD& data,bool quiet) {
 if(mBusy)return;
 const std::string base=endpoint();
 if(base.empty()){status("The shop address is unavailable. Please contact the owner.");return;}
 if(path!="/catalog" && path!="/checkout" && path!="/verify/exchange" && mToken.empty()){status("Touch a vendor and click its private Connect Aelo link. No codes to copy.");return;}
 mBusy=true;mEndpoint=base;
 if(!quiet)status(path=="/verify/exchange"?"Connecting your avatar...":"Loading shop...");
 const auto handle=getHandle();const LLUUID agent=gAgentID;
 fetch(base,path,mToken,data,[handle,base,path,agent,quiet,data](LLSD answer){
  auto* self=dynamic_cast<LLFloaterAurexaShop*>(handle.get());if(!self)return;
  self->mBusy=false;
  if(base!=endpoint() || agent!=gAgentID)return;
  if(path=="/equip" && !answer.has("error")) {
   if(LLUUID(answer["avatar"].asString())!=agent){self->status("The equip response did not match your avatar. Refresh before trying again.");return;}
   // Only the specific requested slot can change the resident's local opt-in.
   if(AurexaExperiencePolicy::activateSlot("theme",data["kind"].asString(),data["item"].asString(),answer["equipped"]["theme"].asString()))gSavedPerAccountSettings.setBOOL("AurexaUsePremiumTheme",true);
   if(AurexaExperiencePolicy::activateSlot("chat",data["kind"].asString(),data["item"].asString(),answer["equipped"]["chat"].asString()))gSavedPerAccountSettings.setBOOL("AurexaUseChatPack",true);
  }
  self->result(path,answer,quiet);
 });
}
void LLFloaterAurexaShop::result(const std::string& path,const LLSD& data,bool quiet) {
 mNextRefresh=LLFrameTimer::getElapsedSeconds()+15.0;
 if(data.has("error")) {
  if(data["http_status"].asInteger()==401 && path!="/verify/exchange"){
   mToken.clear();mAccount=LLSD();storeField("token",LLSD());refreshList();
  }
  status(data["error"].asString());return;
 }
 if(path=="/catalog") {
  if(!data["items"].isArray()){status("Shop returned an invalid catalog. Please try Refresh.");return;}
  registerArt(data["items"]);mCatalog=data;refreshList();
  if(!mToken.empty())request("/me");
  else status("Choose an item and Buy. Be near its vendor. Payment is confirmed before ownership unlocks.");
 } else if(path=="/checkout") {
  const std::string id=data["item"].asString();
  const LLUUID owner(data["owner"].asString());
  const S32 price=data["price"].asInteger();
  if(!known(id) || owner.isNull() || price<=0 || !data["vendors"].isArray()){
   status("Invalid checkout quote. No payment sent.");return;
  }
  LLUUID vendor;
  for(const auto& v:llsd::inArray(data["vendors"])){
   auto* object=gObjectList.findObject(LLUUID(v.asString()));
   if(object && !object->isDead() && !object->isAvatar() && !object->isAttachment()
      && object->getRegion()==gAgent.getRegion() && object->mOwnerID==owner){vendor=object->getID();break;}
  }
  if(vendor.isNull()){
   status("Visit vendor, wait for it to load, then click Buy again. Checkout needs a nearby vendor with a verified owner.");return;
  }
  if(owns(id) || mPaymentSent.count(id))return;
  mPayDialog=true;
  LLSD args;args["ITEM"]=data["name"];args["PRICE"]=price;args["OWNER"]=owner.asString();
  const auto handle=getHandle();const auto base=endpoint();const LLUUID agent=gAgentID;
  const F64 expires=LLFrameTimer::getElapsedSeconds()+30.0;
  LLNotificationsUtil::add("AurexaShopConfirmPurchase",args,LLSD(),
   [handle,base,agent,id,vendor,owner,price,expires](const LLSD& notification,const LLSD& response){
    auto* self=dynamic_cast<LLFloaterAurexaShop*>(handle.get());if(!self)return false;
    self->mPayDialog=false;
    if(LLNotificationsUtil::getSelectedOption(notification,response)!=0)return false;
    auto* object=gObjectList.findObject(vendor);
    if(base!=endpoint() || agent!=gAgentID || LLFrameTimer::getElapsedSeconds()>expires ||
       !object || object->isDead() || object->isAvatar() || object->isAttachment() ||
       !gAgent.getRegion() || object->getRegion()!=gAgent.getRegion() || object->mOwnerID!=owner){
     self->status("Checkout expired or vendor changed. No payment sent. Click Buy for a new quote.");return false;
    }
    if(self->owns(id) || self->mPaymentSent.count(id))return false;
    if(!can_afford_transaction(price)){self->status("Not enough L$ for this purchase. No payment sent.");return false;}
    self->mPaymentSent.insert(id); // Never retry money transfers automatically.
    give_money(vendor,object->getRegion(),price,false,TRANS_PAY_OBJECT,"Aelo: "+id);
    self->mNextRefresh=LLFrameTimer::getElapsedSeconds()+3.0;
    self->status("Payment requested. Wait for the vendor receipt; do not pay again. If not connected, click the vendor's private Connect Aelo link.");
    return false;
   });
 } else if(path=="/verify/exchange") {
  if(LLUUID(data["avatar"].asString())!=gAgentID || data["token"].asString().empty()){
   status("The account link did not match your avatar. Touch the vendor for a fresh link.");return;
  }
  mToken=data["token"].asString();storeField("token",mToken);request("/me");
 } else if(path=="/me") {
  if(LLUUID(data["avatar"].asString())!=gAgentID || !data["owned"].isArray()){
   mToken.clear();mAccount=LLSD();storeField("token",LLSD());status("Account response invalid. Reconnect at the vendor.");refreshList();return;
  }
  AurexaShop::acceptThemeAccount(data);
  const bool changed=mAccount!=data;mAccount=data;
  if(changed)refreshList();
  if(!mGiftStatus.empty()){status(mGiftStatus);mGiftStatus.clear();}
  else if(!quiet || changed)status("Account connected. Owned items are ready to equip. Purchases refresh automatically.");
 } else if(path=="/gifts") {
  mGiftStatus="Gift delivered to "+data["gift"]["recipient"].asString()+". They can refresh Shop > Owned to equip.";
  mPaymentSent.erase(data["gift"]["item"].asString());profiles.clear();nextExperience=0.;request("/me");
 } else if(path=="/equip") {
  profiles.clear();nextExperience=0.;
  request("/me");
 }
}
void LLFloaterAurexaShop::refreshList() {
 std::vector<LLSD> items;
 std::string query=getChild<LLLineEditor>("search")->getText();LLStringUtil::toLower(query);
 for(const auto& item:llsd::inArray(mCatalog["items"])) {
  const auto id=item["id"].asString();if(!known(id))continue;
  if(item["component"].asBoolean() && mTab!="owned")continue;
  if(item.has("available") && !item["available"].asBoolean() && !owns(id))continue;
  if(mTab=="owned" && !owns(id))continue;
  if(mTab=="favorites" && !mFavorites.count(id))continue;
  const auto slot=getChild<LLComboBox>("slot")->getValue().asString();
  if(!slot.empty() && slot!="all" && item["kind"].asString()!=slot)continue;
  const auto category=getChild<LLComboBox>("collection")->getValue().asString();
  if(!category.empty() && category!="all" && item["theme"].asString()!=category)continue;
  std::string name=item["name"].asString()+" "+item["collection"].asString()+" "+item["theme"].asString();LLStringUtil::toLower(name);
  if(!query.empty() && name.find(query)==std::string::npos)continue;
  items.push_back(item);
 }
 const auto sort=getChild<LLComboBox>("sort")->getValue().asString();
 if(sort!="featured")std::stable_sort(items.begin(),items.end(),[sort](const LLSD& a,const LLSD& b){
  if(sort=="price")return a["price"].asInteger()<b["price"].asInteger();
  return a["name"].asString()<b["name"].asString();
 });
 const int pages=std::max(1,(int(items.size())+7)/8);mPage=std::max(0,std::min(mPage,pages-1));
 mVisible.clear();for(int i=mPage*8;i<std::min(int(items.size()),mPage*8+8);++i)mVisible.push_back(items[i]);
 const bool selectionVisible=std::any_of(mVisible.begin(),mVisible.end(),[this](const LLSD& value){return value["id"].asString()==mSelected;});
 if(!selectionVisible)mSelected=mVisible.empty()?std::string():mVisible[0]["id"].asString();
 for(int i=0;i<8;++i){
  const auto n=std::to_string(i);const bool present=i<int(mVisible.size());
  getChild<LLPanel>("card_"+n)->setVisible(present);if(!present)continue;
  const auto item=mVisible[i];const auto id=item["id"].asString();
  getChild<LLTextBox>("name_"+n)->setText(item["name"].asString());
  const auto kind=item["kind"].asString();
  const std::string slotName=kind=="bundle"?"Decoration bundle":kind=="theme"?"Premium theme":kind=="chat"?"Chat appearance":kind=="text_effect"?"Text effect":kind=="font_effect"?"Name effect":kind=="nametag"?"Name tag":kind=="card"?"Card background":kind=="frame"?"Card frame":kind=="border"?"Avatar border":"Banner";
  getChild<LLTextBox>("price_"+n)->setText((owns(id)?std::string("Owned"):"L$"+item["price"].asString())+" / "+slotName);
  getChild<LLButton>("choose_"+n)->setToggleState(id==mSelected);
 }
 getChild<LLTextBox>("empty")->setVisible(items.empty());
 getChild<LLTextBox>("empty")->setText(std::string(mTab=="owned" && mToken.empty()?"Touch a vendor and click Connect Aelo to view your purchases.":"No matching decorations. Try Browse or clear your search."));
 getChild<LLTextBox>("page")->setText(std::to_string(mPage+1)+" / "+std::to_string(pages));
 getChild<LLButton>("previous")->setEnabled(mPage>0);getChild<LLButton>("next")->setEnabled(mPage+1<pages);
 for(const std::string tab:{"featured","browse","owned","favorites"})getChild<LLButton>(tab)->setToggleState(tab==mTab);
 const auto item=selected();
 getChild<LLTextBox>("selection")->setText(item.isUndefined()?"Choose a decoration":item["name"].asString());
 getChild<LLTextBox>("description")->setText(item["description"].asString());
 getChild<LLButton>("favorite")->setLabel(mFavorites.count(mSelected)?"Unfavorite":"Favorite");
 mLastFrame=-1;
}
void LLFloaterAurexaShop::draw() {
 if(!mBusy && !mPendingCode.empty()){
  LLSD data;data["code"]=mPendingCode;data["avatar"]=gAgentID.asString();mPendingCode.clear();request("/verify/exchange",data);
 } else if(!mBusy && !mToken.empty() && LLFrameTimer::getElapsedSeconds()>=mNextRefresh)request("/me",LLSD(),true);
 if(!mPreviewStyle.empty() && collection(selected()["id"].asString())!=mPreviewStyle){
  mPreviewStyle.clear();
  if(auto* sample=dynamic_cast<AurexaShopMessagePreview*>(findChildView("aurexa_message_preview_surface")))sample->style.clear();
 }
 const F32 previewAge=F32(LLFrameTimer::getElapsedSeconds()-mPreviewBirth);
 auto* preview=getChild<LLTextBox>("aurexa_pack_text_preview");
 preview->setVisible(!mPreviewStyle.empty() && previewAge<8.f);
 getChild<LLTextBox>("description")->setVisible(!preview->getVisible());
 if(preview->getVisible()){
  const auto ink=selected()["kind"].asString()=="chat"?AurexaPremium::ink(mPreviewStyle):AurexaShop::chatInk();preview->setColor(ink);preview->setReadOnlyColor(ink);
 }
 getChild<LLButton>("preview_message")->setEnabled(selected()["kind"].asString()=="chat" || selected()["kind"].asString()=="text_effect");
 getChild<LLButton>("preview_message")->setToolTip(selected()["description"].asString());
 const bool ready=mAgent==gAgentID && !mBusy && !mToken.empty();
 const auto chosen=selected();
 const bool equipped=!mSelected.empty() && mAccount["equipped"][chosen["kind"].asString()].asString()==mSelected;
 const std::string kind=chosen["kind"].asString();
 const bool locally_disabled=(kind=="theme" && !gSavedPerAccountSettings.getBOOL("AurexaUsePremiumTheme")) || (kind=="chat" && !gSavedPerAccountSettings.getBOOL("AurexaUseChatPack"));
 getChild<LLButton>("equip")->setLabel(equipped && locally_disabled ? "Use again" : equipped ? "Equipped" : "Equip");
 getChild<LLButton>("equip")->setEnabled(ready && owns(mSelected) && (!equipped || locally_disabled));
 for(const char* name:{"remove_banner","remove_border","remove_card","remove_frame","remove_nametag","remove_font_effect","remove_chat","remove_theme","remove_text_effect"})getChild<LLButton>(name)->setEnabled(ready);
 getChild<LLButton>("refresh")->setEnabled(!mBusy);
 getChild<LLButton>("buy")->setEnabled(!mBusy && !mPayDialog && !chosen.isUndefined() && (!chosen.has("available") || chosen["available"].asBoolean()) && !owns(mSelected) && !mPaymentSent.count(mSelected));
 getChild<LLButton>("buy")->setLabel(owns(mSelected)?"Owned":mPaymentSent.count(mSelected)?"Payment sent":"Buy L$"+chosen["price"].asString());
 getChild<LLButton>("favorite")->setEnabled(!mSelected.empty());
 getChild<LLTextBox>("account")->setText(std::string(mToken.empty()?"Browse / Not connected":"Account connected"));
 // Texture readiness must keep updating when animation is paused.
 const int frame=int(std::fmod(LLFrameTimer::getElapsedSeconds()*24.0,24000.0));
 if(frame!=mLastFrame){ // Uploaded artwork may run at a different frame rate.
  mLastFrame=frame;
  for(int i=0;i<int(mVisible.size());++i){
   const auto id=mVisible[i]["id"].asString();auto* icon=getChild<LLIconCtrl>("art_"+std::to_string(i));
   const bool textEffect=mVisible[i]["kind"].asString()=="text_effect";
   const auto image=textEffect?LLUIImagePtr():artwork(id);icon->setImage(image);
   LLTexture* texture=image?static_cast<LLTexture*>(image->getImage()):nullptr;
   auto* fetched=dynamic_cast<LLViewerFetchedTexture*>(texture);
   const bool missing=!image || (fetched && fetched->isMissingAsset());
   auto* previewStatus=getChild<LLTextBox>("preview_status_"+std::to_string(i));
   previewStatus->setVisible(!textEffect && (missing || (fetched && !fetched->isFullyLoaded())));
   previewStatus->setText(std::string(missing?"Preview unavailable. Refresh or check installed artwork.":"Loading preview..."));
   icon->setVisible(!missing);
   getChild<LLIconCtrl>("portrait_"+std::to_string(i))->setVisible(mVisible[i]["kind"].asString()=="border");
   const auto kind=mVisible[i]["kind"].asString();
   const bool card=kind=="card" || kind=="frame";
   getChild<LLPanel>("sample_"+std::to_string(i))->setVisible(card);
   getChild<LLPanel>("sample_surface_"+std::to_string(i))->setVisible(card);
   icon->setColor(LLUIColor(LLColor4(1.f,1.f,1.f,kind=="card"?.65f:1.f)));
   const bool banner=kind=="banner" || kind=="nametag" || kind=="bundle" || kind=="theme" || kind=="chat";
   icon->setRect(banner?LLRect(0,104,224,28):card?LLRect(64,132,160,0):LLRect(48,130,176,2));
  }
 }
 AurexaTextFX::Scope preview_ink(gSavedSettings.getBOOL("AurexaChatTextEffects") && chosen["kind"].asString()=="text_effect" ?
   AurexaTextFX::make(mPreviewStyle,previewAge,gSavedSettings.getF32("AurexaLetterEffectIntensity"),
      !gSavedSettings.getBOOL("AurexaReducedMotion"),activeChat.empty()?!(AurexaGlass::lightSurface() || AurexaGlass::kitty()):!AurexaPremium::light(activeChat)) : AurexaTextFX::Settings{});
 LLFloater::draw();
 if(isMinimized())return;
 for(int i=0;i<int(mVisible.size());++i)if(mVisible[i]["kind"].asString()=="text_effect"){
  const auto box=relative(getChild<LLPanel>("aurexa_art_preview_"+std::to_string(i)),this);
  AurexaTextFX::Scope tile_ink(AurexaTextFX::make(collection(mVisible[i]["id"].asString()),F32(std::fmod(LLFrameTimer::getElapsedSeconds(),3600.)),1.f,!gSavedSettings.getBOOL("AurexaReducedMotion"),true));
  AurexaTextFX::GlyphScope tile_glyphs(true);
  LLFontGL::getFontSansSerifHuge()->renderUTF8("Aa",0,F32(box.mLeft+28),F32(box.mBottom+85),LLColor4::white%getDrawContext().mAlpha,LLFontGL::LEFT,LLFontGL::BASELINE,LLFontGL::NORMAL,LLFontGL::NO_SHADOW);
  LLFontGL::getFontSansSerif()->renderUTF8("Your words, your effect",0,F32(box.mLeft+18),F32(box.mBottom+35),LLColor4::white%getDrawContext().mAlpha,LLFontGL::LEFT,LLFontGL::BASELINE,LLFontGL::NORMAL,LLFontGL::NO_SHADOW);
 }
}
