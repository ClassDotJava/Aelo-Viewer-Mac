#include "llaurexalayout.h"
#include "llaurexaloginbackground.h"
#include <cassert>
#include <set>
#include <string>
int main() {
 using namespace AurexaLayout;
 assert(independent("lofi"));
 assert(toolbarFile("lofi")=="toolbars-aurexa-lofi.xml");
 assert(toolbarFile("kitty")=="toolbars.xml");
 assert(toolbarFile("macos")=="toolbars-aurexa-macos.xml");
 std::set<std::string> names;
 for (auto c:lofiHome()) {
  assert(names.insert(c.name).second);
  assert(c.left>=0 && c.top>=25 && c.width>0 && c.height>0);
  assert(c.left+c.width<=880 && c.top+c.height<=620);
 }
 for (int width:{320,800,1920,3840}) for(int height:{240,600,1080,2160}) {
  const int pw=std::min(width,400),ph=std::min(height,300),left=(width-pw)/2,bottom=(height-ph)/2;
  for(int side=0;side<3;++side) {
   auto d=offset("lofi",side,width,height,left,bottom,pw,ph);
   assert(left+d.x>=0 && left+d.x+pw<=width);
   assert(bottom+d.y>=0 && bottom+d.y+ph<=height);
  }
  auto f=AurexaLoginBackground::frame(static_cast<float>(width),static_cast<float>(height),1.6f,false);
  assert(f.width>=width && f.height>=height);
 }
}
