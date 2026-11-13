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
#include <set>
#include <cmath>
namespace {
struct Candidate {LLUUID object,item;std::string name,key;LLSD rule;};
LLSD attachments;
std::map<LLUUID,Candidate> choices;std::map<std::string,double> cooldown;LLUUID account;
std::map<LLUUID,std::string> temporaryNames;
std::map<LLUUID,bool> previousAnimation;std::map<LLUUID,double> animationUntil,messages;
std::string lower(std::string value){LLStringUtil::toLower(value);return value;}
LLSD matched(const LLUUID& item,const std::string& name){
 const auto label=lower(name);const auto& rules=AurexaRP::savedData()["food"];
 for(const auto& rule:llsd::inArray(rules))if(item.notNull()&&LLUUID(rule["item"].asString())==item)return rule;
 if(const auto* inventory=gInventory.getLinkedItem(item))
     for(const auto& rule:llsd::inArray(rules))
         if(inventory->getAssetUUID().notNull()&&rule.has("asset")&&LLUUID(rule["asset"].asString())==inventory->getAssetUUID())
             return rule;
 for(const auto& rule:llsd::inArray(rules))
     if(!label.empty()&&rule.has("original")&&lower(rule["original"].asString())==label)return rule;
 const LLSD* best=nullptr;
 size_t longest=0;
 for(const auto& rule:llsd::inArray(rules))
 {
     const auto keyword=lower(rule["keyword"].asString());
     if(keyword.size()>longest&&AurexaRPFoodPolicy::signal(label,{keyword})){best=&rule;longest=keyword.size();}
 }
 return best?*best:LLSD();
}
LLSD effectsFor(const LLSD& rule)
{
    LLSD result;
    const bool drink=rule["drink"].asBoolean();
    result[drink?"drink":"food"]=std::clamp(rule["food"].asReal(),0.,100.);
    result[drink?"food":"drink"]=std::clamp(rule["secondary"].asReal(),0.,100.);
    for(const auto* key:{"health","sanity","hygiene","energy"})
        result[key]=std::clamp(rule[key].asReal(),-100.,100.);
    return result;
}

bool applyRule(const LLSD& rule,const std::string& key)
{
    const auto now=LLDate::now().secondsSinceEpoch();
    const auto day=int(now/86400);
    auto daily=AurexaRP::savedData()["food_daily"];
    if(daily["day"].asInteger()!=day)
    {
        daily=LLSD::emptyMap();
        daily["day"]=day;
    }
    const auto previous=AurexaRP::savedData()["food_cooldowns"][key].asReal();
    if(previous>0.&&now-previous<std::clamp(rule["cooldown"].asReal(),15.,3600.))
    {
        AurexaRP::setStatus("This recipe is still on cooldown.");
        return false;
    }
    const int count=daily["items"][key].asInteger();
    const int cap=rule["daily_cap"].isDefined()?std::clamp(rule["daily_cap"].asInteger(),1,30):6;
    if(count>=cap||daily["total"].asInteger()>=30)
    {
        AurexaRP::setStatus("You reached today’s serving limit.");
        return false;
    }
    auto effects=effectsFor(rule);
    const bool kitchen=AurexaRPZones::contains("Fridge/Kitchen")||AurexaRPObjects::nearType("Fridge/Kitchen");
    if(daily["last"].isDefined()&&daily["last"].asString()!=key)
        effects["sanity"]=std::min(100.,effects["sanity"].asReal()+.6);
    const double scale=(kitchen?std::clamp(AurexaRP::config()["kitchen_bonus"].asReal(),1.,3.):1.)/(1.+.24*count);
    AurexaRP::restore(effects,scale);
    daily["items"][key]=count+1;
    daily["last"]=key;
    daily["total"]=daily["total"].asInteger()+1;
    AurexaRP::data()["food_daily"]=daily;
    AurexaRP::data()["food_cooldowns"][key]=now;
    return true;
}
}
void AurexaRPFood::reset(){choices.clear();attachments=LLSD::emptyArray();messages.clear();temporaryNames.clear();animationUntil.clear();previousAnimation.clear();}
LLSD AurexaRPFood::candidates(){LLSD out=LLSD::emptyArray();for(const auto& pair:choices){LLSD entry;entry["id"]=pair.first;entry["name"]=pair.second.name;entry["item"]=pair.second.item;out.append(entry);}return out;}
bool AurexaRPFood::consume(const LLUUID& id,bool manual){
 if(!AurexaRP::active()||AurexaRP::paused())return false;const auto it=choices.find(id);if(it==choices.end())return false;const auto& c=it->second;auto* object=gObjectList.findObject(c.object);
 if(!object||object->isDead()||!object->isAttachment()||object->getAvatar()!=gAgentAvatarp)return false;
 const double now=LLFrameTimer::getElapsedSeconds(),wall=LLDate::now().secondsSinceEpoch();
 const double duration=std::clamp(c.rule["cooldown"].asReal(),15.,3600.);double age=1.e12;
 if(cooldown.count(c.key))age=std::min(age,now-cooldown[c.key]);const auto saved=AurexaRP::savedData()["food_cooldowns"][c.key].asReal();if(saved>0)age=std::min(age,wall-saved);
 const bool animation=animationUntil.count(c.object)&&now<=animationUntil[c.object],script=messages.count(c.object)&&now<=messages[c.object];
 if(!AurexaRPFoodPolicy::allowed(true,true,manual,animation,script,age,duration)){if(manual&&age<duration)AurexaRP::setStatus("This food is still on cooldown.");return false;}
 if(!applyRule(c.rule,c.key)) return false;
 cooldown[c.key]=now;auto& savedCooldowns=AurexaRP::data()["food_cooldowns"];savedCooldowns[c.key]=wall;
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
 choices.clear();attachments=LLSD::emptyArray();if(!AurexaRP::active()||!isAgentAvatarValid())return;
 for(const auto& point:gAgentAvatarp->mAttachmentPoints)for(const auto& attached:point.second->mAttachedObjects){auto* o=attached.get();if(!o||o->isDead()||o->isHUDAttachment())continue;const auto item=o->getAttachmentItemID();auto* inventory=gInventory.getItem(item);const auto label=inventory?inventory->getName():temporaryNames.count(o->getID())?temporaryNames[o->getID()]:AurexaRPObjects::name(o);
  if(attachments.size()<64&&!label.empty()){
      LLSD row;row["item"]=item;row["name"]=label;
      // The stock avatar uses these IDs for the hands and ring fingers.
      row["held"]=point.first==5||point.first==6||point.first==41||point.first==42;
      attachments.append(row);
  }
  const auto rule=matched(item.notNull()?item:o->getID(),label);if(rule.isUndefined())continue;Candidate candidate;candidate.object=o->getID();candidate.item=item;candidate.name=label;candidate.key=canonical(rule);candidate.rule=rule;if(choices.size()<64)choices[candidate.object]=candidate;
 }
 const bool drinking=gAgentAvatarp->isMotionActive(ANIM_AGENT_DRINK);const double now=LLFrameTimer::getElapsedSeconds();
 std::map<LLUUID,int> signals;for(const auto& pair:choices){const LLUUID custom(pair.second.rule["animation"].asString());if(custom.notNull())++signals[custom];else if(pair.second.rule["drink"].asBoolean())++signals[ANIM_AGENT_DRINK];}
 for(const auto& pair:choices){const auto& c=pair.second;const LLUUID custom(c.rule["animation"].asString());const bool motion=custom.notNull()?gAgentAvatarp->isMotionActive(custom):(c.rule["drink"].asBoolean()&&drinking);const auto animation=custom.notNull()?custom:ANIM_AGENT_DRINK;if(motion&&!previousAnimation[pair.first]&&signals[animation]==1)animationUntil[pair.first]=now+std::clamp(AurexaRP::config()["food_signal_seconds"].asReal(),1.,30.);previousAnimation[pair.first]=motion;}
 for(auto it=previousAnimation.begin();it!=previousAnimation.end();)if(!choices.count(it->first)){animationUntil.erase(it->first);messages.erase(it->first);it=previousAnimation.erase(it);}else ++it;
 if(gSavedPerAccountSettings.getBOOL("AurexaRPAutoFood"))for(const auto& pair:choices)if(consume(pair.first))break;
 for(auto i=messages.begin();i!=messages.end();)if(i->second<LLFrameTimer::getElapsedSeconds())i=messages.erase(i);else ++i;
}

LLSD AurexaRPFood::learnable(){return attachments;}

std::string AurexaRPFood::category(const LLSD& rule)
{
    const auto category=rule["category"].asString();
    if(!category.empty()) return category;
    return rule["drink"].asBoolean()?"drinks":"meals";
}

std::string AurexaRPFood::canonical(const LLSD& rule)
{
    // Prefer the normalized recipe keyword to prevent aliases of one recipe
    // from resetting its cooldown when a physical item is replaced.
    auto keyword=lower(rule["keyword"].asString().substr(0,80));
    LLStringUtil::trim(keyword);
    if(!keyword.empty()) return "recipe:"+keyword;
    const LLUUID item(rule["item"].asString());
    return item.notNull()?item.asString():std::string();
}

LLSD AurexaRPFood::clean(const LLSD& value)
{
    if(!value.isMap()) return LLSD();
    auto keyword=value["keyword"].asString();
    LLStringUtil::trim(keyword);
    const LLUUID item(value["item"].asString()),animation(value["animation"].asString());
    if(keyword.size()>80||(keyword.empty()&&item.isNull())) return LLSD();
    LLSD out;
    out["keyword"]=keyword;
    out["name"]=value["name"].asString().substr(0,80);
    out["item"]=item.notNull()?item.asString():"";
    if(const LLUUID asset(value["asset"].asString());asset.notNull()) out["asset"]=asset.asString();
    const auto original=value["original"].asString().substr(0,255);
    if(!original.empty()) out["original"]=original;
    out["animation"]=animation.notNull()?animation.asString():"";
    out["drink"]=value["drink"].asBoolean();
    out["favorite"]=value["favorite"].asBoolean();
    const auto category=value["category"].asString();
    static const std::set<std::string> categories{"meals","snacks","drinks","desserts","alcohol","custom"};
    out["category"]=categories.count(category)?category:out["drink"].asBoolean()?"drinks":"custom";
    for(const auto* field:{"food","secondary","health","sanity","energy","hygiene"})
    {
        const auto amount=value[field].asReal();
        if(!std::isfinite(amount)) return LLSD();
        out[field]=std::clamp(amount,(std::string_view(field)=="food"||std::string_view(field)=="secondary")?0.:-100.,100.);
    }
    out["cooldown"]=std::clamp(value["cooldown"].asReal(),15.,3600.);
    out["daily_cap"]=value["daily_cap"].isDefined()?std::clamp(value["daily_cap"].asInteger(),1,30):6;
    return out;
}

bool AurexaRPFood::eatLabel(const LLSD& rule)
{
    if(!AurexaRP::active()||AurexaRP::paused())
    {
        AurexaRP::setStatus("Resume Roleplay needs before eating.");
        return false;
    }
    const auto recipe=clean(rule);
    if(recipe.isUndefined()) return false;
    const LLUUID item(recipe["item"].asString());
    if(item.isNull()||!gInventory.getItem(item)||!gInventory.isObjectDescendentOf(item,gInventory.getRootFolderID()))
    {
        AurexaRP::setStatus("Find this food in your inventory before eating.");
        return false;
    }
    if(!applyRule(recipe,canonical(recipe))) return false;
    AurexaRP::save();
    AurexaRP::notice("Consumed "+recipe["name"].asString()+".");
    return true;
}

LLSD AurexaRPFood::servingEffects(const std::string& key)
{
    for(const auto& row:llsd::inArray(AurexaRP::savedData()["food"]))
        if(canonical(row)==key) return effectsFor(row);
    return LLSD();
}

bool AurexaRPFood::serveLocal(const std::string& key)
{
    if(!AurexaRP::active()||AurexaRP::paused()) return false;
    const auto zone=AurexaRPZones::current();
    if(zone["type"].asString()!="Fridge/Kitchen"||!AurexaRPZones::contains("Fridge/Kitchen")) return false;
    for(const auto& row:llsd::inArray(AurexaRP::savedData()["food"]))
    {
        if(canonical(row)!=key) continue;
        for(const auto& spot:llsd::inArray(AurexaRPZones::servingSpots(true)))
        {
            const auto offer=spot["recipe"].asString();
            if(offer!=key&&offer!="category:"+category(row)) continue;
            if(!applyRule(row,key)) return false;
            AurexaRP::save();
            return true;
        }
    }
    return false;
}

bool AurexaRPFood::applyShared(const std::string& receipt,const LLSD& effects)
{
    if(!AurexaRP::active()||AurexaRP::paused()||receipt.size()!=32||!effects.isMap()) return false;
    auto& used=AurexaRP::data()["shared_meals"];
    for(const auto& prior:llsd::inArray(used)) if(prior.asString()==receipt) return false;
    const int day=int(LLDate::now().secondsSinceEpoch()/86400);
    auto& budget=AurexaRP::data()["shared_meal_budget"];
    const int count=budget["day"].asInteger()==day?budget["count"].asInteger():0;
    if(count>=8) return false;
    LLSD capped;
    for(const auto* field:AurexaRPStats::keys) capped[field]=std::clamp(effects[field].asReal(),0.,15.);
    AurexaRP::restore(capped);
    if(used.size()>=128) used.erase(0);
    used.append(receipt);
    budget["day"]=day;
    budget["count"]=count+1;
    AurexaRP::save();
    return true;
}
