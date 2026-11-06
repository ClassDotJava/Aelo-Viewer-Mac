#include "llaeloflycampolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AeloFlycamPolicy;
 assert(step(-1.f)==0.f && step(2.f)==.1f && step(std::numeric_limits<float>::quiet_NaN())==0.f);
 assert(blend(.01f,0.f)==1.f);assert(blend(.01f,.2f)>0.f && blend(.01f,.2f)<1.f);
 float a=0.f,b=0.f;for(int i=0;i<60;++i)a+=(1.f-a)*blend(1.f/60.f,.2f);for(int i=0;i<120;++i)b+=(1.f-b)*blend(1.f/120.f,.2f);assert(std::abs(a-b)<.0001f);
 assert(pitch(2.f)==1.5f && pitch(-2.f)==-1.5f);
}
