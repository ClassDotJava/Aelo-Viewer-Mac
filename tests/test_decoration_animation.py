"""Actual foreground shader math: smooth motion and unchanged DPI/shape contracts."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]
class DecorationAnimation(unittest.TestCase):
 def test_all_seventeen_inks_animate_smoothly_with_readable_contrast(self):
  header=(ROOT/'source/indra/llrender/llaurexatextfx.h').as_posix()
  policy('#include "'+header+'"\n'+r'''
#include <cassert>
float linear(float n){return n<=.04045f?n/12.92f:std::pow((n+.055f)/1.055f,2.4f);}
float luminance(AurexaTextFX::RGB c){return .2126f*linear(c[0])+.7152f*linear(c[1])+.0722f*linear(c[2]);}
int main(){using namespace AurexaTextFX;
 for(int k=1;k<=int(Kind::KittyHotline);++k)for(bool dark:{false,true}){
  float change=0.f;
  for(int cp:{65,67,100,0x1F431})for(float x:{0.f,4.f,11.f})for(float y:{0.f,8.f,15.f}){
   Settings s;s.kind=Kind(k);s.dark=dark;s.motion=true;
   auto first=glyphInk(glyphSettings(s,cp,16.f),x,y),previous=first;
   for(int n=0;n<720;++n){s.time=float(n)/120.f;const auto now=glyphInk(glyphSettings(s,cp,16.f),x,y);
    const float lum=luminance(now),back=dark?.004f:.94f;
    assert((std::max(lum,back)+.05f)/(std::min(lum,back)+.05f)>=4.5f);
    for(int c=0;c<3;++c){assert(std::isfinite(now[c])&&now[c]>=0.f&&now[c]<=1.f);assert(std::abs(now[c]-previous[c])<.035f);change=std::max(change,std::abs(now[c]-first[c]));}
    previous=now;
   }
   s.motion=false;const auto still=glyphInk(glyphSettings(s,cp,16.f),x,y);s.time+=120.f;assert(still==glyphInk(glyphSettings(s,cp,16.f),x,y));
  }assert(change>.005f);
 }
}
''',standard='c++20')

if __name__=='__main__':unittest.main()
