/** Account-local, opt-in roleplay. LGPL-2.1-only. */
#pragma once
#include "llsd.h"
#include "lluuid.h"
#include "llaurexarpstats.h"
#include <string>
namespace AurexaRP {
bool enabled();bool active();void setEnabled(bool);void update();void shutdown();
void drawOverlay(S32 width,S32 height);void notice(const std::string&);
LLSD& data();const LLSD& config();const AurexaRPStats::Values& stats();
void setStats(const AurexaRPStats::Values&);void restore(const LLSD& effects,double multiplier=1.);
void save();LLSD readJSON(const std::string& path,size_t limit=1024*1024);bool writeJSON(const std::string&,const LLSD&);
std::string status();void setStatus(const std::string&);
}
