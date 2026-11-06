#include "llaeloflycampolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AeloFlycamPolicy;
 assert(axis(.14f,.15f)==0.f && axis(-.14f,.15f)==0.f);
 assert(axis(1.f,.15f)==1.f && axis(-1.f,.15f)==-1.f);
 assert(axis(std::numeric_limits<float>::quiet_NaN(),.15f)==0.f);
 assert(std::abs(axis(.575f,.15f)-.5f)<.00001f);
 assert(std::abs(angle(3.1f,-3.1f,.5f)-3.14159265f)<.0001f);
 assert(ease(0.f)==0.f && ease(1.f)==1.f && ease(.5f)==.5f);
 float a=0.f,b=0.f;for(int i=0;i<30;++i)a+=(1.f-a)*blend(1.f/30.f,.2f);for(int i=0;i<144;++i)b+=(1.f-b)*blend(1.f/144.f,.2f);assert(std::abs(a-b)<.0001f);
}
