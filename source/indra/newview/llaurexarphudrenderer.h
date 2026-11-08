/** Independent layered HUD drawing. LGPL-2.1-only. */
#pragma once
#include "llaurexarpstats.h"
#include <array>
#include <string>
namespace AurexaRPHUDRenderer {
struct Options{bool horizontal=false,compact=false,reduced=false;int columns=4;F32 scale=1,opacity=1;std::string frame="auto",fill="auto";std::array<std::string,4> icons{{"heart","food","drop","shield"}};};
void draw(const AurexaRPStats::Values&,const AurexaRPStats::Values&,const std::array<F64,4>& flash,F64 now,F64 warning,F64 critical,const Options&);
}
