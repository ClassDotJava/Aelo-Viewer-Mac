#include "llaurexaviewcontrols.h"
#include <cassert>
#include <limits>
#include <iostream>
int main() {
 using namespace AurexaViewControls;
 assert(rollDegrees(0)==0 && rollDegrees(450)==90 && rollDegrees(-450)==-90);
 assert(rollDegrees(std::numeric_limits<float>::infinity())==0);
 assert(rollDegrees(std::numeric_limits<float>::quiet_NaN())==0);
 assert(rollStep(-1)==0 && rollStep(1)==4.5f);
 for(int fps:{15,30,60,144}) {float degrees=0;for(int n=0;n<fps;++n)degrees+=rollStep(1.f/fps);assert(std::abs(degrees-45.f)<.001f);}
 for(int count:{0,1,2,52,1000}) {
  assert(cycleIndex(-1,1,count)==(count?0:-1));assert(cycleIndex(-1,-1,count)==(count?count-1:-1));
  if(count)for(int i=0;i<count;++i){assert(cycleIndex(cycleIndex(i,1,count),-1,count)==i);assert(cycleIndex(cycleIndex(i,-1,count),1,count)==i);}
 }
 PresetRequests requests;auto a=requests.begin(0);auto b=requests.begin(0);assert(!requests.current(0,a) && requests.current(0,b));
 auto water=requests.begin(1);assert(requests.current(0,b) && requests.current(1,water));
 auto day=requests.begin(2);assert(!requests.current(0,b) && !requests.current(1,water));
 requests.begin(1);assert(!requests.current(2,day));requests.cancel();assert(!requests.current(1,water));
 std::cout<<"PASS roll wrapping, finite values, frame-rate independent hold speed, cycle wrap/empty/single cases and cross-component request ordering.\n";
}
