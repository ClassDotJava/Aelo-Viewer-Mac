#pragma once
#include "lluuid.h"
#include "llsd.h"
namespace AurexaRPFood {
void update();void message(const LLUUID& object,const LLUUID& owner,const std::string& text,const std::string& name="");
LLSD candidates();LLSD learnable();
LLSD clean(const LLSD&);std::string category(const LLSD&);std::string canonical(const LLSD&);
bool serveLocal(const std::string& key);bool applyShared(const std::string& receipt,const LLSD& effects);
LLSD servingEffects(const std::string& key);bool consume(const LLUUID&,bool manual=false);void reset();
bool eatLabel(const LLSD& rule);
}
