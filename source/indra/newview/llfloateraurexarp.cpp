/** Roleplay panels/HUD. Bounded drawing; no per-frame world scans. LGPL-2.1-only. */
#include "llviewerprecompiledheaders.h"
#include "llfloateraurexarp.h"
#include "llaurexarphudrenderer.h"
#include "llaurexarphudpolicy.h"
#include "llaurexarp.h"
#include "llaurexarpobjects.h"
#include "llaurexarpfood.h"
#include "llaurexarpwardrobe.h"
#include "llviewercontrol.h"
#include "llagent.h"
#include "llagentcamera.h"
#include "llviewerobjectlist.h"
#include "llfloaterreg.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "lllineeditor.h"
#include "llspinctrl.h"
#include "llscrolllistctrl.h"
#include "lltextbox.h"
#include "llfilepicker.h"
#include "llframetimer.h"
#include "llfontgl.h"
#include "lluiimage.h"
#include "llrender2dutils.h"
#include "llsdutil.h"
#include <cmath>
namespace {
std::string selected(LLScrollListCtrl* list){auto* row=list->getFirstSelected();return row?row->getValue().asString():"";}
LLSD* assignment(const std::string& id){auto& list=AurexaRP::data()["objects"];for(S32 i=0;i<list.size();++i)if(list[i]["id"].asString()==id)return &list[i];return nullptr;}
}
void LLFloaterAurexaRP::refreshObjects(){
 auto* nearby=getChild<LLScrollListCtrl>("nearby");nearby->deleteAllItems();for(const auto& o:llsd::inArray(AurexaRPObjects::nearby())){LLSD row;row["value"]=o["id"];row["columns"][0]["column"]="name";row["columns"][0]["value"]=o["name"];row["columns"][1]["column"]="type";row["columns"][1]["value"]=llformat("%.1f m",o["distance"].asReal());nearby->addElement(row);}
 auto* mine=getChild<LLScrollListCtrl>("assigned");const auto keep=selected(mine);mine->deleteAllItems();for(const auto& e:llsd::inArray(AurexaRP::data()["objects"])){LLSD row;row["value"]=e["id"];row["columns"][0]["column"]="name";row["columns"][0]["value"]=e["name"];row["columns"][1]["column"]="type";row["columns"][1]["value"]=e["type"];mine->addElement(row);}mine->selectByValue(keep);
}
void LLFloaterAurexaRP::selectObject(){if(auto* e=assignment(selected(getChild<LLScrollListCtrl>("assigned")))){
 getChild<LLComboBox>("object_type")->setValue((*e)["type"]);getChild<LLLineEditor>("object_name")->setValue((*e)["name"]);getChild<LLSpinCtrl>("radius")->setValue((*e)["radius"]);getChild<LLSpinCtrl>("duration")->setValue((*e)["duration"]);getChild<LLComboBox>("object_mode")->setValue((*e)["mode"]);for(int i=0;i<4;++i)getChild<LLSpinCtrl>("effect_"+std::to_string(i))->setValue((*e)["effects"][i]);
}}
void LLFloaterAurexaRP::refreshFood(){auto* list=getChild<LLScrollListCtrl>("food_rules");const auto keep=selected(list);list->deleteAllItems();const auto rows=AurexaRP::data()["food"];for(S32 i=0;i<rows.size();++i){LLSD row;row["value"]=i;for(int c=0;c<3;++c){static const char* names[]={"keyword","food","cooldown"};row["columns"][c]["column"]=names[c];row["columns"][c]["value"]=rows[i][names[c]];}list->addElement(row);}list->selectByValue(keep);}
void LLFloaterAurexaRP::selectFood(){auto* row=getChild<LLScrollListCtrl>("food_rules")->getFirstSelected();if(!row)return;const S32 index=row->getValue().asInteger();const LLSD data=AurexaRP::data()["food"][index];getChild<LLLineEditor>("food_keyword")->setValue(data["keyword"]);getChild<LLLineEditor>("food_item")->setValue(data["item"]);getChild<LLLineEditor>("food_animation")->setValue(data["animation"]);getChild<LLCheckBoxCtrl>("food_drink")->setValue(data["drink"]);for(const auto& pair:std::vector<std::pair<std::string,std::string>>{{"food_value","food"},{"food_health","health"},{"food_sanity","sanity"},{"food_cooldown","cooldown"}})getChild<LLSpinCtrl>(pair.first)->setValue(data[pair.second]);}
bool LLFloaterAurexaRP::postBuild(){
 getChild<LLCheckBoxCtrl>("enabled")->setCommitCallback([](LLUICtrl* control,const LLSD&){AurexaRP::setEnabled(control->getValue().asBoolean());});
 getChild<LLButton>("toggle_hud")->setClickedCallback([](LLUICtrl*,const LLSD&){if(AurexaRP::active())LLFloaterReg::showInstance("aurexa_rp_hud");});
 getChild<LLButton>("unlock")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaRPWardrobe::unlockTemporarily();});
 getChild<LLButton>("refresh_nearby")->setClickedCallback([this](LLUICtrl*,const LLSD&){refreshObjects();});
 getChild<LLButton>("pick_world")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaRPObjects::beginPick(getChild<LLComboBox>("object_type")->getValue().asString());});
 getChild<LLButton>("assign")->setClickedCallback([this](LLUICtrl*,const LLSD&){const auto id=selected(getChild<LLScrollListCtrl>("nearby"));LLSD effects;const auto type=getChild<LLComboBox>("object_type")->getValue().asString();if(type=="Other"){effects=LLSD::emptyArray();for(int i=0;i<4;++i)effects.append(getChild<LLSpinCtrl>("effect_"+std::to_string(i))->getValue());}AurexaRPObjects::assign(gObjectList.findObject(LLUUID(id)),type,getChild<LLLineEditor>("object_name")->getText(),effects);refreshObjects();});
 getChild<LLButton>("remove")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaRPObjects::remove(selected(getChild<LLScrollListCtrl>("assigned")));refreshObjects();});
 getChild<LLButton>("save_object")->setClickedCallback([this](LLUICtrl*,const LLSD&){if(auto* e=assignment(selected(getChild<LLScrollListCtrl>("assigned")))){
 const auto type=getChild<LLComboBox>("object_type")->getValue().asString();if(!AurexaRP::config()["objects"].has(type))return;(*e)["type"]=type;(*e)["name"]=getChild<LLLineEditor>("object_name")->getText().substr(0,80);(*e)["radius"]=std::clamp(getChild<LLSpinCtrl>("radius")->getValue().asReal(),.5,20.);(*e)["duration"]=std::clamp(getChild<LLSpinCtrl>("duration")->getValue().asReal(),1.,300.);(*e)["mode"]=getChild<LLComboBox>("object_mode")->getValue();(*e)["effects"]=AurexaRP::config()["objects"][type];if(type=="Other")for(int i=0;i<4;++i)(*e)["effects"][i]=std::clamp(getChild<LLSpinCtrl>("effect_"+std::to_string(i))->getValue().asReal(),-.25,.25);AurexaRP::save();refreshObjects();}});
 getChild<LLScrollListCtrl>("assigned")->setCommitCallback([this](LLUICtrl*,const LLSD&){selectObject();});getChild<LLScrollListCtrl>("food_rules")->setCommitCallback([this](LLUICtrl*,const LLSD&){selectFood();});
 getChild<LLButton>("consume")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaRPFood::consume(getChild<LLComboBox>("foods_worn")->getValue().asUUID(),true);});
 getChild<LLButton>("save_food")->setClickedCallback([this](LLUICtrl*,const LLSD&){auto& list=AurexaRP::data()["food"];auto* selectedRow=getChild<LLScrollListCtrl>("food_rules")->getFirstSelected();const S32 index=selectedRow?selectedRow->getValue().asInteger():S32(list.size());if(index<0||index>list.size()||index>=128)return;const auto keyword=getChild<LLLineEditor>("food_keyword")->getText();const auto item=getChild<LLLineEditor>("food_item")->getText();const auto animation=getChild<LLLineEditor>("food_animation")->getText();if(keyword.empty()&&LLUUID(item).isNull()){AurexaRP::setStatus("Enter a food keyword or valid exact inventory UUID.");return;}LLSD entry;entry["keyword"]=keyword.substr(0,80);entry["item"]=LLUUID(item).notNull()?item:"";entry["animation"]=LLUUID(animation).notNull()?animation:"";entry["drink"]=getChild<LLCheckBoxCtrl>("food_drink")->getValue().asBoolean();for(const auto& pair:std::vector<std::pair<std::string,std::string>>{{"food_value","food"},{"food_health","health"},{"food_sanity","sanity"},{"food_cooldown","cooldown"}})entry[pair.second]=getChild<LLSpinCtrl>(pair.first)->getValue();list[index]=entry;AurexaRP::save();refreshFood();});
 getChild<LLButton>("new_food")->setClickedCallback([this](LLUICtrl*,const LLSD&){getChild<LLScrollListCtrl>("food_rules")->deselectAllItems();for(const char* id:{"food_keyword","food_item","food_animation"})getChild<LLLineEditor>(id)->setValue("");getChild<LLCheckBoxCtrl>("food_drink")->setValue(false);});
 getChild<LLButton>("remove_food")->setClickedCallback([this](LLUICtrl*,const LLSD&){auto* row=getChild<LLScrollListCtrl>("food_rules")->getFirstSelected();if(row){AurexaRP::data()["food"].erase(row->getValue().asInteger());AurexaRP::save();refreshFood();}});
 for(bool importing:{false,true})getChild<LLButton>(importing?"import_food":"export_food")->setClickedCallback([this,importing](LLUICtrl*,const LLSD&){auto& picker=LLFilePicker::instance();if(importing){if(!picker.getOpenFile(LLFilePicker::FFLOAD_ALL))return;const auto value=AurexaRP::readJSON(picker.getFirstFile(),65536);if(!value.isArray()||value.size()>128){AurexaRP::setStatus("Use a JSON array with at most 128 food rules.");return;}LLSD clean=LLSD::emptyArray();for(const auto& row:llsd::inArray(value)){const auto keyword=row["keyword"].asString();if(keyword.size()>80||(keyword.empty()&&LLUUID(row["item"].asString()).isNull())){AurexaRP::setStatus("Invalid food rule; import was not applied.");return;}LLSD entry;entry["keyword"]=keyword;entry["item"]=LLUUID(row["item"].asString()).asString();entry["animation"]=LLUUID(row["animation"].asString()).asString();entry["drink"]=row["drink"].asBoolean();entry["food"]=std::clamp(row["food"].asReal(),0.,100.);entry["health"]=std::clamp(row["health"].asReal(),-100.,100.);entry["sanity"]=std::clamp(row["sanity"].asReal(),-100.,100.);entry["cooldown"]=std::clamp(row["cooldown"].asReal(),15.,3600.);clean.append(entry);}AurexaRP::data()["food"]=clean;AurexaRP::save();refreshFood();}else if(picker.getSaveFile(LLFilePicker::FFSAVE_ALL,"aurexa-rp-food.json"))AurexaRP::setStatus(AurexaRP::writeJSON(picker.getFirstFile(),AurexaRP::data()["food"])?"Food rules exported.":"Could not save the file.");});
 getChild<LLButton>("apply_debug")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaRPStats::Values values;for(int i=0;i<4;++i)values[i]=getChild<LLSpinCtrl>("debug_"+std::to_string(i))->getValue().asReal();AurexaRP::setStats(values);AurexaRP::save();});
 getChild<LLComboBox>("object_type")->setValue("Shower");getChild<LLComboBox>("object_mode")->setValue("either");return true;
}
void LLFloaterAurexaRP::onOpen(const LLSD& key){LLFloater::onOpen(key);refreshObjects();refreshFood();for(int i=0;i<4;++i)getChild<LLSpinCtrl>("debug_"+std::to_string(i))->setValue(AurexaRP::stats()[i]);}
void LLFloaterAurexaRP::draw(){getChild<LLTextBox>("status")->setText(AurexaRP::status());getChild<LLCheckBoxCtrl>("enabled")->setValue(AurexaRP::enabled());const F64 now=LLFrameTimer::getElapsedSeconds();if(now>=mNext){mNext=now+2.;auto* list=getChild<LLComboBox>("foods_worn");const auto old=list->getValue();list->removeall();for(const auto& row:llsd::inArray(AurexaRPFood::candidates()))list->add(row["name"].asString(),row["id"]);list->setValue(old);}LLFloater::draw();}
void LLFloaterAurexaRPHUD::onOpen(const LLSD& key){LLFloater::onOpen(key);mShown=AurexaRP::stats();mLast=mShown;mFlash.fill(0);mAt=mOpened=LLFrameTimer::getElapsedSeconds();const auto pos=AurexaRP::data()["hud_position"];if(getParent()&&pos.isArray()&&pos.size()==2){const auto rect=getParent()->getLocalRect();setOrigin(ll_round(F32(std::clamp(pos[0].asReal(),0.,1.)*llmax(0,rect.getWidth()-getRect().getWidth()))),ll_round(F32(std::clamp(pos[1].asReal(),0.,1.)*llmax(0,rect.getHeight()-getRect().getHeight()))));}}
void LLFloaterAurexaRPHUD::draw(){
 if(!AurexaRP::active()||gAgentCamera.cameraMouselook())return;
 const F64 now=LLFrameTimer::getElapsedSeconds();AurexaRPHUDRenderer::Options o;
 o.scale=llclamp(gSavedPerAccountSettings.getF32("AurexaRPHUDScale"),.5f,2.f);
 o.opacity=llclamp(gSavedPerAccountSettings.getF32("AurexaRPHUDOpacity"),.2f,1.f);
 o.horizontal=gSavedPerAccountSettings.getBOOL("AurexaRPHUDHorizontal");o.compact=gSavedPerAccountSettings.getBOOL("AurexaRPHUDCompact");o.reduced=gSavedSettings.getBOOL("AurexaReducedMotion");
 o.frame=gSavedPerAccountSettings.getString("AurexaRPHUDFrame");o.fill=gSavedPerAccountSettings.getString("AurexaRPHUDFill");
 for(int i=0;i<4;++i)o.icons[i]=gSavedPerAccountSettings.getString("AurexaRPHUDIcon"+std::to_string(i));
 if(getParent())o.columns=std::clamp(int(getParent()->getLocalRect().getWidth()/o.scale/(o.compact?56:272)),1,4);
 if(getParent()){const auto area=getParent()->getLocalRect();o.scale=F32(AurexaRPHUDPolicy::fit(o.scale,area.getWidth(),area.getHeight(),AurexaRPHUDPolicy::size(o.horizontal,o.compact,1.,o.columns)));}
 const auto size=AurexaRPHUDPolicy::size(o.horizontal,o.compact,o.scale,o.columns);
 if(size.width!=getRect().getWidth()||size.height!=getRect().getHeight())reshape(size.width,size.height);
 if(getParent()){const auto area=getParent()->getLocalRect();setOrigin(llclamp(getRect().mLeft,0,llmax(0,area.getWidth()-getRect().getWidth())),llclamp(getRect().mBottom,0,llmax(0,area.getHeight()-getRect().getHeight())));}
 LLFloater::draw();o.opacity*=o.reduced?1.f:F32(std::clamp((now-mOpened)/.3,0.,1.));const auto raw=AurexaRP::stats();
 for(int i=0;i<4;++i){if(std::abs(raw[i]-mLast[i])>.01)mFlash[i]=raw[i]<mLast[i]?-now:now;mShown[i]=AurexaRPHUDPolicy::tween(mShown[i],raw[i],now-mAt,o.reduced);mLast[i]=raw[i];}mAt=now;
 AurexaRPHUDRenderer::draw(mShown,raw,mFlash,now,AurexaRP::config()["warning"].asReal(),AurexaRP::config()["critical"].asReal(),o);
 if(now>=mSaved&&getParent()){
  mSaved=now+1.;const auto area=getParent()->getLocalRect();const F64 x=std::clamp(F64(getRect().mLeft)/llmax(1,area.getWidth()-getRect().getWidth()),0.,1.);const F64 y=std::clamp(F64(getRect().mBottom)/llmax(1,area.getHeight()-getRect().getHeight()),0.,1.);
  const auto before=AurexaRP::data()["hud_position"];if(before.size()!=2||std::abs(before[0].asReal()-x)>.001||std::abs(before[1].asReal()-y)>.001){LLSD pos=LLSD::emptyArray();pos.append(x);pos.append(y);AurexaRP::data()["hud_position"]=pos;}
 }
}
