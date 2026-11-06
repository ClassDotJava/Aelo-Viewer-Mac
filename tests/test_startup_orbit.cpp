#include "llaurexasplash.h"
#include <cassert>
#include <cmath>
int main(){
 assert(AurexaSplash::closeScale(-1.f)==1.f);
 assert(AurexaSplash::closeScale(0.f)==1.f);
 assert(AurexaSplash::closeScale(.32f)==0.f);
 assert(AurexaSplash::closeScale(100.f)==0.f);
 float previous=1.f;
 for(int i=0;i<=320;++i){float value=AurexaSplash::closeScale(float(i)/1000.f);assert(std::isfinite(value));assert(value<=previous);assert(value>=0.f);previous=value;}
}
