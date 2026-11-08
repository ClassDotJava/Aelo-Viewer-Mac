/** Corroborated, own-item-only food signals; no remote avatar inspection. LGPL-2.1-only. */
#include "llviewerprecompiledheaders.h"
#include "llaurexarpfood.h"
#include "llaurexarpfoodpolicy.h"
#include "llaurexarp.h"
#include "llviewercontrol.h"
#include "llsdutil.h"
#include "llaurexarpobjects.h"
#include "llagent.h"
#include "llvoavatarself.h"
#include "llviewerjointattachment.h"
#include "llviewerinventory.h"
#include "llviewerobjectlist.h"
#include "llviewerobject.h"
#include "llinventorymodel.h"
#include "llanimationstates.h"
#include "llframetimer.h"
#include <map>
namespace {
struct Candidate {LLUUID object,item;std::string name,key;LLSD rule;};
std::map<LLUUID,Candidate> choices;std::map<std::string,double> cooldown;LLUUID account;
std::map<LLUUID,std::string> temporaryNames;
std::map<LLUUID,bool> previousAnimation;std::map<LLUUID,double> animationUntil,messages;
std::string lower(std::string value){LLStringUtil::toLower(value);return value;}
LLSD matched(const LLUUID& item,const std::string& name){
 const auto label=lower(name);const auto rules=AurexaRP::data()["food"];
 for(const auto& rule:llsd::inArray(rules))if(item.notNull()&&LLUUID(rule["item"].asString())==item)return rule;
 for(const auto& rule:llsd::inArray(rules)){const auto keyword=lower(rule["keyword"].asString());
  if(!keyword.empty()&&keyword.size()<=80&&label.find(keyword)!=std::string::npos)return rule;
 }return LLSD();
}
}
void AurexaRPFood::reset(){choices.clear();messages.clear();temporaryNames.clear();animationUntil.clear();previousAnimation.clear();}
LLSD AurexaRPFood::candidates(){LLSD out=LLSD::emptyArray();for(const auto& pair:choices){LLSD entry;entry["id"]=pair.first;entry["name"]=pair.second.name;entry["item"]=pair.second.item;out.append(entry);}return out;}
bool AurexaRPFood::consume(const LLUUID& id,bool manual){
 if(!AurexaRP::active())return false;const auto it=choices.find(id);if(it==choices.end())return false;const auto& c=it->second;auto* object=gObjectList.findObject(c.object);
 if(!object||object->isDead()||!object->isAttachment()||object->getAvatar()!=gAgentAvatarp)return false;
 const double now=LLFrameTimer::getElapsedSeconds(),wall=LLDate::now().secondsSinceEpoch();
 const double duration=std::clamp(c.rule["cooldown"].asReal(),15.,3600.);double age=1.e12;
 if(cooldown.count(c.key))age=std::min(age,now-cooldown[c.key]);const auto saved=AurexaRP::data()["food_cooldowns"][c.key].asReal();if(saved>0)age=std::min(age,wall-saved);
 const bool animation=animationUntil.count(c.object)&&now<=animationUntil[c.object],script=messages.count(c.object)&&now<=messages[c.object];
 if(!AurexaRPFoodPolicy::allowed(true,true,manual,animation,script,age,duration)){if(manual&&age<duration)AurexaRP::setStatus("This food is still on cooldown.");return false;}
 LLSD effects=LLSD::emptyArray();effects.append(std::clamp(c.rule["health"].asReal(),-100.,100.));effects.append(std::clamp(c.rule["food"].asReal(),0.,100.));effects.append(0.);effects.append(std::clamp(c.rule["sanity"].asReal(),-100.,100.));
 AurexaRP::restore(effects,AurexaRPObjects::nearType("Fridge/Kitchen")?std::clamp(AurexaRP::config()["kitchen_bonus"].asReal(),1.,3.):1.);cooldown[c.key]=now;auto& savedCooldowns=AurexaRP::data()["food_cooldowns"];savedCooldowns[c.key]=wall;
 for(auto i=cooldown.begin();i!=cooldown.end();)if(now-i->second>3600.)i=cooldown.erase(i);else ++i;
 std::vector<std::string> expired;for(auto i=savedCooldowns.beginMap();i!=savedCooldowns.endMap();++i)if(wall-i->second.asReal()>3600.)expired.push_back(i->first);for(const auto& key:expired)savedCooldowns.erase(key);
 while(savedCooldowns.size()>256){auto oldest=savedCooldowns.beginMap();for(auto i=savedCooldowns.beginMap();i!=savedCooldowns.endMap();++i)if(i->second.asReal()<oldest->second.asReal())oldest=i;savedCooldowns.erase(oldest->first);}animationUntil.erase(c.object);messages.erase(c.object);AurexaRP::notice("Consumed "+c.name+".");AurexaRP::save();return true;
}
void AurexaRPFood::message(const LLUUID& object,const LLUUID&,const std::string& text,const std::string& suppliedName){
 if(!AurexaRP::active())return;auto* source=gObjectList.findObject(object);if(!source||!source->isAttachment()||source->getAvatar()!=gAgentAvatarp)return;auto* root=source->getRootEdit();const auto id=root?root->getID():object;if(!choices.count(id)){const auto name=suppliedName.substr(0,255);if(name.empty()||matched(id,name).isUndefined())return;if(temporaryNames.size()<64)temporaryNames[id]=name;}
 std::vector<std::string> signals;for(const auto& term:llsd::inArray(AurexaRP::config()["food_signals"]))signals.push_back(term.asString());
 if(AurexaRPFoodPolicy::signal(text.substr(0,1024),signals))messages[id]=LLFrameTimer::getElapsedSeconds()+std::clamp(AurexaRP::config()["food_signal_seconds"].asReal(),1.,30.);

}
void AurexaRPFood::update(){
 if(account!=gAgent.getID()){account=gAgent.getID();reset();cooldown.clear();}
 choices.clear();if(!AurexaRP::active()||!isAgentAvatarValid())return;
 for(const auto& point:gAgentAvatarp->mAttachmentPoints)for(const auto& attached:point.second->mAttachedObjects){auto* o=attached.get();if(!o||o->isDead()||o->isHUDAttachment())continue;const auto item=o->getAttachmentItemID();auto* inventory=gInventory.getItem(item);const auto label=inventory?inventory->getName():temporaryNames.count(o->getID())?temporaryNames[o->getID()]:AurexaRPObjects::name(o);
  const auto rule=matched(item.notNull()?item:o->getID(),label);if(rule.isUndefined())continue;Candidate candidate;candidate.object=o->getID();candidate.item=item;candidate.name=label;candidate.key=inventory?item.asString():"temporary:"+lower(label).substr(0,100);candidate.rule=rule;if(choices.size()<64)choices[candidate.object]=candidate;
 }
 const bool drinking=gAgentAvatarp->isMotionActive(ANIM_AGENT_DRINK);const double now=LLFrameTimer::getElapsedSeconds();
 std::map<LLUUID,int> signals;for(const auto& pair:choices){const LLUUID custom(pair.second.rule["animation"].asString());if(custom.notNull())++signals[custom];else if(pair.second.rule["drink"].asBoolean())++signals[ANIM_AGENT_DRINK];}
 for(const auto& pair:choices){const auto& c=pair.second;const LLUUID custom(c.rule["animation"].asString());const bool motion=custom.notNull()?gAgentAvatarp->isMotionActive(custom):(c.rule["drink"].asBoolean()&&drinking);const auto animation=custom.notNull()?custom:ANIM_AGENT_DRINK;if(motion&&!previousAnimation[pair.first]&&signals[animation]==1)animationUntil[pair.first]=now+std::clamp(AurexaRP::config()["food_signal_seconds"].asReal(),1.,30.);previousAnimation[pair.first]=motion;}
 for(auto it=previousAnimation.begin();it!=previousAnimation.end();)if(!choices.count(it->first)){animationUntil.erase(it->first);messages.erase(it->first);it=previousAnimation.erase(it);}else ++it;
 if(gSavedPerAccountSettings.getBOOL("AurexaRPAutoFood"))for(const auto& pair:choices)if(consume(pair.first))break;
 for(auto i=messages.begin();i!=messages.end();)if(i->second<LLFrameTimer::getElapsedSeconds())i=messages.erase(i);else ++i;
}
