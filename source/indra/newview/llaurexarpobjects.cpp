/** Local home-object registry and bounded interactions. LGPL-2.1-only. */
#include "llviewerprecompiledheaders.h"
#include "llaurexarpobjects.h"
#include "llaurexarp.h"
#include "llviewercontrol.h"
#include "llsdutil.h"
#include "llagent.h"
#include "llviewerregion.h"
#include "llviewerobjectlist.h"
#include "llviewerobject.h"
#include "llviewerwindow.h"
#include "llvoavatarself.h"
#include "llselectmgr.h"
#include "llframetimer.h"
#include "llsdutil_math.h"
#include "message.h"
#include <set>
namespace {
std::string pending,activeID,activeLabel;double elapsed=0,amount=0,nextFallback=0;LLUUID region;
std::map<LLUUID,std::string> names;std::set<LLUUID> requested;std::vector<LLUUID> queue;
std::string objectName(LLViewerObject* object){
 if(auto* node=LLSelectMgr::instance().getSelection()->findNode(object);node&&!node->mName.empty())return node->mName;
 auto it=names.find(object->getID());return it==names.end()?object->getID().asString():it->second;
}
void ask(LLViewerObject* object){if(object&&requested.size()<512&&requested.insert(object->getID()).second)queue.push_back(object->getID());}
LLViewerObject* resolve(LLSD& entry){
 if(!gAgent.getRegion()||entry["region"].asUUID()!=gAgent.getRegion()->getRegionID())return nullptr;
 auto* object=gObjectList.findObject(entry["object"].asUUID());
 if(!object){
  const auto origin=ll_vector3d_from_sd(entry["position"]);double best=std::clamp(AurexaRP::config()["fallback_radius"].asReal(),1.,32.);const auto original=entry["original_name"].asString();
  if(original.empty())return nullptr;
  for(const auto& pair:names)if(pair.second==original)if(auto* candidate=gObjectList.findObject(pair.first)){
   if(candidate->getRegion()!=gAgent.getRegion()||candidate->isAvatar()||candidate->isAttachment())continue;
   const double distance=(candidate->getPositionGlobal()-origin).length();if(distance<best){best=distance;object=candidate;}
  }
  if(object)entry["object"]=object->getID();
 }
 if(!object||object->isDead()||object->getRegion()!=gAgent.getRegion()||object->isAvatar()||object->isAttachment())return nullptr;
 entry["position"]=ll_sd_from_vector3d(object->getPositionGlobal());return object;
}
bool sittingOn(LLViewerObject* object){auto* parent=isAgentAvatarValid()?dynamic_cast<LLViewerObject*>(gAgentAvatarp->getParent()):nullptr;return parent&&parent->getRootEdit()==object->getRootEdit();}
}
namespace AurexaRPObjects {
std::string name(LLViewerObject* object){if(!object)return "";ask(object);return objectName(object);}
void properties(const LLUUID& object,const std::string& name){
 if(!requested.count(object))return;
 if(names.size()<512||names.count(object))names[object]=name.substr(0,255);
 auto& entries=AurexaRP::data()["objects"];for(S32 i=0;i<entries.size();++i)if(entries[i]["object"].asUUID()==object)entries[i]["original_name"]=name.substr(0,255);
}
LLSD nearby(){
 LLSD out=LLSD::emptyArray();if(!gAgent.getRegion())return out;std::vector<std::pair<double,LLViewerObject*>> found;
 for(S32 i=0;i<gObjectList.getNumObjects();++i)if(auto* o=gObjectList.getObject(i)){
  if(o->isDead()||o->isAvatar()||o->isAttachment()||o->getRootEdit()!=o||o->getRegion()!=gAgent.getRegion())continue;
  const double distance=(o->getPositionGlobal()-gAgent.getPositionGlobal()).length();if(distance<=32.)found.emplace_back(distance,o);
 }
 std::sort(found.begin(),found.end(),[](const auto& a,const auto& b){return a.first<b.first;});
 for(size_t i=0;i<std::min(size_t(128),found.size());++i){auto* o=found[i].second;ask(o);LLSD row;row["id"]=o->getID();row["name"]=objectName(o);row["distance"]=found[i].first;out.append(row);}return out;
}
bool assign(LLViewerObject* object,const std::string& type,const std::string& label,const LLSD& effects){
 if(!AurexaRP::active()||!object||object->isDead()||object->isAvatar()||object->isAttachment()||object->getRegion()!=gAgent.getRegion()||!AurexaRP::config()["objects"].has(type))return false;
 object=object->getRootEdit();if(!object)return false;auto& entries=AurexaRP::data()["objects"];if(entries.size()>=64){AurexaRP::setStatus("Remove an assignment before adding more (64 maximum).");return false;}
 for(S32 i=0;i<entries.size();++i)if(entries[i]["object"].asUUID()==object->getID()&&entries[i]["type"].asString()==type){AurexaRP::setStatus("That object already has this role.");return false;}
 ask(object);LLSD entry;entry["id"]=LLUUID::generateNewID();entry["object"]=object->getID();entry["region"]=gAgent.getRegion()->getRegionID();entry["position"]=ll_sd_from_vector3d(object->getPositionGlobal());entry["original_name"]=objectName(object);entry["name"]=label.empty()?type:label.substr(0,80);entry["type"]=type;
 entry["radius"]=AurexaRP::config()["interaction_radius"];entry["duration"]=AurexaRP::config()["interaction_seconds"];entry["mode"]="either";entry["effects"]=effects.isArray()&&effects.size()==4?effects:AurexaRP::config()["objects"][type];entries.append(entry);AurexaRP::save();AurexaRP::setStatus(type+" assigned. Move near it to interact.");return true;
}
void remove(const std::string& id){auto& entries=AurexaRP::data()["objects"];for(S32 i=0;i<entries.size();++i)if(entries[i]["id"].asString()==id){entries.erase(i);break;}AurexaRP::save();}
void rename(const std::string& id,const std::string& name){auto& entries=AurexaRP::data()["objects"];for(S32 i=0;i<entries.size();++i)if(entries[i]["id"].asString()==id)entries[i]["name"]=name.substr(0,80);AurexaRP::save();}
void beginPick(const std::string& type){if(AurexaRP::active()&&AurexaRP::config()["objects"].has(type)){pending=type;AurexaRP::setStatus("Click a home object in the world to assign it, or press Esc to cancel.");}}
bool picking(){return !pending.empty();}
void reset(){cancelPick();region.setNull();names.clear();requested.clear();queue.clear();nextFallback=0;}
void cancelPick(){pending.clear();activeID.clear();activeLabel.clear();elapsed=amount=0;}
bool pick(S32 x,S32 y){if(pending.empty())return false;const auto type=pending;pending.clear();auto object=gViewerWindow->pickImmediate(x,y,true,true).getObject();if(!assign(object.get(),type,type))AurexaRP::setStatus("Choose a loaded world object, not an avatar or attachment.");return true;}
bool nearType(const std::string& type){auto& entries=AurexaRP::data()["objects"];for(S32 i=0;i<entries.size();++i)if(entries[i]["type"].asString()==type)if(auto* object=resolve(entries[i])){
 const double radius=type=="Wardrobe"?gSavedPerAccountSettings.getF32("AurexaRPWardrobeRadius"):std::clamp(entries[i]["radius"].asReal(),.5,20.);
 if(AurexaRPStats::withinRange((object->getPositionGlobal()-gAgent.getPositionGlobal()).length(),radius,true))return true;
 }return false;}
void update(double dt){
 if(!gAgent.getRegion())return;
 if(region!=gAgent.getRegion()->getRegionID()){region=gAgent.getRegion()->getRegionID();names.clear();requested.clear();queue.clear();cancelPick();if(AurexaRP::data()["objects"].size())nearby();}
 const double now=LLFrameTimer::getElapsedSeconds();if(now>=nextFallback){nextFallback=now+15.;bool missing=false;for(const auto& e:llsd::inArray(AurexaRP::data()["objects"]))if(e["region"].asUUID()==region&&!gObjectList.findObject(e["object"].asUUID()))missing=true;if(missing){requested.clear();queue.clear();nearby();}}
 for(int n=0;n<4&&!queue.empty();++n){const auto id=queue.back();queue.pop_back();if(auto* object=gObjectList.findObject(id)){LLMessageSystem* msg=gMessageSystem;msg->newMessageFast(_PREHASH_RequestObjectPropertiesFamily);msg->nextBlockFast(_PREHASH_AgentData);msg->addUUIDFast(_PREHASH_AgentID,gAgent.getID());msg->addUUIDFast(_PREHASH_SessionID,gAgent.getSessionID());msg->nextBlockFast(_PREHASH_ObjectData);msg->addU32Fast(_PREHASH_RequestFlags,0);msg->addUUIDFast(_PREHASH_ObjectID,id);msg->sendReliable(object->getRegion()->getHost());}}
 auto& entries=AurexaRP::data()["objects"];S32 chosen=-1;double best=1.e9;
 for(S32 i=0;i<entries.size()&&i<64;++i){auto& e=entries[i];if(e["type"].asString()=="Wardrobe"||e["type"].asString()=="Fridge/Kitchen")continue;
 if(auto* object=resolve(e)){const double distance=(object->getPositionGlobal()-gAgent.getPositionGlobal()).length();const bool seated=sittingOn(object);const auto mode=e["mode"].asString();if((mode=="sit"&&!seated)||(mode=="near"&&!AurexaRPStats::withinRange(distance,std::clamp(e["radius"].asReal(),.5,20.),true)))continue;
 if((seated||AurexaRPStats::withinRange(distance,std::clamp(e["radius"].asReal(),.5,20.),true))&&distance<best){chosen=i;best=distance;}}
 }
 if(chosen<0){activeID.clear();activeLabel.clear();elapsed=amount=0;return;}
 auto& entry=entries[chosen];if(activeID!=entry["id"].asString()){activeID=entry["id"].asString();elapsed=0;}
 activeLabel=entry["name"].asString();elapsed+=std::clamp(dt,0.,2.);const double duration=std::clamp(entry["duration"].asReal(),1.,300.);amount=std::min(1.,elapsed/duration);
 if(amount>=1.){double bonus=entry["type"].asString()=="TV"&&isAgentAvatarValid()&&gAgentAvatarp->isSitting()?std::clamp(AurexaRP::config()["tv_seated_bonus"].asReal(),1.,3.):1.;AurexaRP::restore(entry["effects"],dt*bonus);}
}
double progress(){return amount;}std::string interaction(){return activeLabel;}
}
