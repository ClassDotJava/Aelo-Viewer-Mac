/** Palette-only themes require no HUD artwork. All manifest I/O runs on General. */
#include "llviewerprecompiledheaders.h"
#include "llaurexathemepalette.h"
#include "llaurexarp.h"
#include "llaurexaprofiledraw.h"
#include "llviewercontrol.h"
#include "lluicolortable.h"
#include "lldir.h"
#include "workqueue.h"
#include <cmath>
namespace {
AurexaThemePalette::Palette palette;LLSD manifests;bool loaded=false,pending=false;
void color(const LLSD& value,LLColor4& out){
 if(!value.isArray()||value.size()!=4)return;
 for(int i=0;i<4;++i)if(!value[i].isReal()&&!value[i].isInteger())return;
 for(int i=0;i<4;++i)if(!std::isfinite(value[i].asReal())||value[i].asReal()<0||value[i].asReal()>1)return;
 for(int i=0;i<4;++i)out.mV[i]=F32(value[i].asReal());
}
void ensure(){
 if(loaded||pending)return;
 auto main=LL::WorkQueue::getInstance("mainloop"),worker=LL::WorkQueue::getInstance("General");if(!main||!worker)return;
 const auto path=gDirUtilp->getExpandedFilename(LL_PATH_APP_SETTINGS,"aurexa_theme_manifests.json");pending=true;
 if(!main->postTo(worker,[path](){return AurexaRP::readJSON(path,512*1024);},[](const LLSD& data){pending=false;loaded=true;if(data["schema_version"].asInteger()==1&&data["themes"].isMap())manifests=data["themes"];AurexaThemePalette::refresh();}))pending=false;
}
}
std::string AurexaThemePalette::key(){
 const auto premium=gSavedSettings.getString("AurexaActivePremiumTheme");if(!premium.empty())return premium;
 const auto decorative=gSavedSettings.getString("AurexaDecorativeTheme");if(!decorative.empty()&&decorative!="none")return decorative;
 if(gSavedSettings.getBOOL("AurexaWhiteMatte"))return "white_matte";
 if(!gSavedSettings.getBOOL("AurexaDashboardTheme")&&!gSavedSettings.getBOOL("AurexaGlassTheme"))return "modern";
 if(gSavedSettings.getBOOL("AurexaGlassTheme"))return "glass";
 return "dashboard";
}
void AurexaThemePalette::refresh(){
 ensure();Palette next;const auto theme=key();const auto entry=manifests[theme];const auto tokens=entry["palette"];
  next.surface=LLUIColorTable::instance().getColor("AurexaControl").get();next.accent=LLUIColorTable::instance().getColor("AurexaSelected").get();next.text=LLUIColorTable::instance().getColor("AurexaText").get();next.muted=LLUIColorTable::instance().getColor("AurexaMuted").get();
 const auto control=next.surface, selected=next.accent;
 color(tokens["surface"],next.surface);color(tokens["frame"],next.frame);
 color(tokens["text"],next.text);color(tokens["muted"],next.muted);color(tokens["accent"],next.accent);
 next.surface=AurexaProfileDraw::mix(next.surface,control,.35f);
 if(theme=="dashboard"||theme=="modern"||theme=="glass"||theme=="white_matte")
     next.accent=AurexaProfileDraw::mix(next.accent,selected,.65f);
 const char* names[]={"health","food","hygiene","sanity"};for(int i=0;i<4;++i)color(tokens[names[i]],next.fills[i]);
 if((tokens["gloss"].isReal()||tokens["gloss"].isInteger())&&std::isfinite(tokens["gloss"].asReal()))next.gloss=F32(std::clamp(tokens["gloss"].asReal(),0.,1.));
 const auto font=tokens["font"].asString();if(font=="SansSerif"||font=="Monospace"||font=="AurexaGothic"||font=="AurexaCafe")next.font=font;
 const auto style=entry["hud"]["frame_style"].asString();if(style=="organic"||style=="glossy"||style=="block")next.frameStyle=style;
 const auto fill=entry["hud"]["fill_style"].asString();if(fill=="smooth"||fill=="segmented"||fill=="angled")next.fillStyle=fill;
 palette=next;
}
const AurexaThemePalette::Palette& AurexaThemePalette::current(){ensure();return palette;}
LLSD AurexaThemePalette::login(){ensure();return manifests[key()]["login"];}
