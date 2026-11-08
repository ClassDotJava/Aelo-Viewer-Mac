#pragma once
#include "llsd.h"
#include "lluuid.h"
class LLViewerObject;
namespace AurexaRPObjects {
std::string name(LLViewerObject*);void properties(const LLUUID&,const std::string&);void update(double dt);bool nearType(const std::string& type);LLSD nearby();
bool assign(LLViewerObject*,const std::string&,const std::string&,const LLSD& effects=LLSD());
void remove(const std::string&);void rename(const std::string&,const std::string&);void beginPick(const std::string&);
bool pick(S32 x,S32 y);bool picking();void cancelPick();
void reset();double progress();std::string interaction();
}
