#include "llaurexaloginbackground.h"
#include <cassert>
int main(){
 for(int w:{480,640,960,1024,1280,1920,2560,3840})
 for(int h:{360,540,720,768,1080,1440,2160})
 for(bool expanded:{false,true})for(bool grid:{false,true}){
  auto p=AurexaLoginBackground::layout(w,h,expanded,grid);
  assert(p.left>=16 && p.left+560<=p.canvasWidth);
  assert(p.bottom>=16 && p.bottom+p.cardHeight<=p.canvasHeight);
  const int prefsTop=p.cardHeight-112;
  assert(prefsTop>=580);
  if(expanded)assert(587+(grid?156:76)<prefsTop);
  assert(prefsTop+92==p.cardHeight-20);
  if(p.canvasWidth>1100)assert(p.left>(p.canvasWidth-560)/2);
 }
}
