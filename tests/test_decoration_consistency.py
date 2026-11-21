"""Standalone geometry/ink checks. Does not compile or launch a viewer."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1]


class DecorationConsistency(unittest.TestCase):
    def test_chat_gutters_leave_room_for_text_at_every_supported_width(self):
        source = (ROOT/'source/indra/newview/llaurexashop.cpp').read_text(encoding='utf-8')
        start = source.index('std::array<S32,4> AurexaShop::chatInsets(')
        body = source[start:source.index('\nAurexaTextFX::Settings', start)]
        policy(r'''
#include <algorithm>
#include <cassert>
#include <array>
#include <string>
using S32=int;
template<class T>T llmin(T a,T b){return std::min(a,b);}
template<class T>T llmax(T a,T b){return std::max(a,b);}
template<class T>T llclamp(T n,T a,T b){return std::clamp(n,a,b);}
int fixtureInset=10;
namespace AeloHudPack{int chatInset(){return fixtureInset;}}
std::string activeChat="crimson_court";
namespace AeloDecorationArt{std::array<int,4> insets(const std::string&){return {22,32,22,32};}}
namespace AurexaShop{int chatPadding(int,bool);std::array<int,4> chatInsets(int,bool,bool=true,bool=true);}
'''+body+r'''
int main(){
 for(int width:{80,120,240,390,600,1024})for(bool compact:{false,true})
 for(int inset:{8,10,16,24,32,44}){
  fixtureInset=inset;const int padding=AurexaShop::chatPadding(width,compact);
  assert(padding>=6&&padding<=32&&width-2*padding>=40);
  if(!compact)assert(padding>=16);
  const auto middle=AurexaShop::chatInsets(width,compact,false,false);
  assert(middle[1]==6&&middle[3]==6);
  if(compact)assert(padding==8);
 }
}
''')

    def test_effect_pattern_is_identical_across_dpi_and_font_sizes(self):
        header = (ROOT/'source/indra/llrender/llaurexatextfx.h').as_posix()
        policy('#include "'+header+'"\n'+r'''
#include <cassert>
#include <cmath>
int main(){
 using namespace AurexaTextFX;
 for(int kind=1;kind<=int(Kind::KittyHotline);++kind)
 for(bool dark:{false,true})for(bool motion:{false,true})for(int character:{0,1,7,29,180}){
  Settings recipe;recipe.kind=Kind(kind);recipe.dark=dark;recipe.motion=motion;recipe.time=1.37f;
  const auto canonical=glyphSettings(recipe,character,16.f);
  for(float density:{.6f,1.f,1.25f,1.5f,2.f,3.f}){
   const auto scaled=glyphSettings(recipe,character,16.f*density);
   for(float x:{0.f,2.f,9.f})for(float y:{0.f,4.f,14.f}){
    const auto a=glyphInk(canonical,x,y),b=glyphInk(scaled,x*density,y*density);
    for(int c=0;c<3;++c)assert(std::abs(a[c]-b[c])<.00001f);
   }
  }
  if(!motion){auto later=canonical;later.time+=100.f;assert(glyphInk(later,4.f,8.f)==glyphInk(canonical,4.f,8.f));}
 }
}
''')

    def test_rotated_stickers_remain_completely_inside_the_profile(self):
        source = (ROOT/'source/indra/newview/llaurexastickers.cpp').read_text(encoding='utf-8')
        start = source.index('void fitStickerToProfile(')
        body = source[start:source.index('\n\nStickerPositions stickerPositions(', start)]
        policy(r'''
#include <algorithm>
#include <cassert>
#include <cmath>
using F32=float;using S32=int;
constexpr float DEG_TO_RAD=.01745329252f;
template<class T>T llmin(T a,T b){return std::min(a,b);}
template<class T>T llclamp(T n,T a,T b){return std::clamp(n,a,b);}
int llfloor(float n){return int(std::floor(n));}
struct LLRect{int width,height;int getWidth()const{return width;}int getHeight()const{return height;}};
struct StickerPosition{float x,y;int size;float rotation;};
'''+body+r'''
int main(){
 for(int width:{32,76,256,610,1024})for(int height:{32,200,720})
 for(int size:{16,32,96,128})for(float rotation:{-180.f,-135.f,-45.f,0.f,30.f,90.f,180.f})
 for(float x:{0.f,.01f,.5f,.99f,1.f})for(float y:{0.f,.5f,1.f}){
  StickerPosition p{x*width,y*height,size,rotation};fitStickerToProfile(p,{width,height});
  const float r=p.size*.5f*(std::abs(std::sin(rotation*DEG_TO_RAD))+std::abs(std::cos(rotation*DEG_TO_RAD)));
  assert(p.x-r>=-.001f&&p.x+r<=width+.001f&&p.y-r>=-.001f&&p.y+r<=height+.001f);
  assert(p.size<=size);
 }
}
''')


if __name__ == '__main__':
    unittest.main()
