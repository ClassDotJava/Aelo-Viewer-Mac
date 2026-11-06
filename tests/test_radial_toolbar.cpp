#include "llaurexaradial.h"
#include <cassert>
#include <cmath>
#include <iostream>
int main()
{
 using namespace AurexaRadial;
 assert(enabled("theme","sims")); assert(!enabled("theme","gothic_eclipse")); assert(enabled("theme","mecha_pulse")); assert(!enabled("docks","gothic_eclipse")); assert(!enabled("docks","mecha_pulse")); assert(!enabled("theme","macos"));
 for(const char* theme:{"sims","macos","kitty","kuromi","y2k","chrome","modern","glass",""})
 { assert(enabled("radial",theme)); assert(!enabled("docks",theme)); }
 assert(pages(0)==1 && pages(1)==1 && pages(8)==1 && pages(9)==2 && pages(50)==7);
 for(int extent=240;extent<=600;extent+=4) for(int size=32;size<=72;size+=2)
 {
  for(int i=0;i<8;++i)
  {
   auto a=slot(i,extent,extent,size);
   assert(a.x>=0 && a.y>=0 && a.x+a.size<=extent && a.y+a.size<=extent);
   // The circular center controls and every icon have independent hit areas.
   double center=88.*std::min(1.,extent/312.);
   int cx=extent/2,cy=extent/2;
   int nearestx=std::clamp(cx,a.x,a.x+a.size), nearesty=std::clamp(cy,a.y,a.y+a.size);
   assert(std::hypot(double(cx-nearestx),double(cy-nearesty))>center);
   assert(insertion(a.x+a.size/2,a.y+a.size/2,extent,extent,0,8)==i);
   assert(insertion(a.x+a.size/2,a.y+a.size/2,extent,extent,1,16)==i+8);
   for(int j=i+1;j<8;++j)
   {
    auto b=slot(j,extent,extent,size);
    assert(a.x+a.size+4<=b.x || b.x+b.size+4<=a.x || a.y+a.size+4<=b.y || b.y+b.size+4<=a.y);
   }
  }
 }
 for(int count=0;count<70;++count) for(int page=-3;page<12;++page)
  for(int x=0;x<400;x+=17) for(int y=0;y<400;y+=17)
  { auto rank=insertion(x,y,400,400,page,count); assert(rank>=0 && rank<=count); }
 std::cout<<"PASS all-theme modes, paging, bounds, center clearance, non-overlapping icons and drop insertion.\n";
}
