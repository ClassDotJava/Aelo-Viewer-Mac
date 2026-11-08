#pragma once
#include "lluuid.h"
#include "llsd.h"
namespace AurexaRPFood {
void update();void message(const LLUUID& object,const LLUUID& owner,const std::string& text,const std::string& name="");
LLSD candidates();bool consume(const LLUUID&,bool manual=false);void reset();
}
