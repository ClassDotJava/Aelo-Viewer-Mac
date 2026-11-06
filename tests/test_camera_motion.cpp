#include "llaurexacameramotion.h"
#include <cassert>
#include <cmath>
#include <limits>
#include <iostream>
using namespace AurexaCameraMotion;
int main()
{
 for (double bounce : {0., .15, .5, 1.}) for (double response : {.02, .25, 1., 2.})
 {
  Spring reference;reference.reset(0);
  for(int i=0;i<240;++i) reference.step(1,1./240,response,bounce);
  for(int fps : {15,30,60,144})
  {
   Spring s; s.reset(0);double last=0;
   for(int i=0;i<fps;++i)
   {
    const double v=s.step(1,1./fps,response,bounce);
    assert(std::isfinite(v) && v>-.01 && v<2.);
    if(bounce==0) assert(v>=last-1e-10 && v<=1.00001);
    last=v;
   }
   assert(std::abs(s.value-reference.value)<1e-8);
  }
 }
 Spring b;double max=0;
 for(int i=0;i<120;++i)max=std::max(max,b.step(1,1./120,.5,1));
 assert(max>1.1);
 b.step(100,1./60,.25,1);assert(b.value==100 && b.velocity==0);
 b.step(105,1.,.25,1);assert(b.value==105);
 b.step(106,1./60,0,1);assert(b.value==106);
 b.step(std::numeric_limits<double>::quiet_NaN(),1./60,.25,1);assert(b.value==106);
 for(int fps : {15,30,60,144,240})
 {
  double x=0;for(int i=0;i<fps;++i)x+=blend(1./fps,.2)*(1-x);
  assert(std::abs(x-(1-std::pow(.5,5)))<1e-9);
 }
 assert(blend(1./60,0)==1);
 std::cout<<"PASS frame-rate invariance, damping, adjustable bounce, immediate mode and teleport/stall/invalid-input resets\n";
}
