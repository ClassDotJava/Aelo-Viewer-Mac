"""Exercise the shipped border draw path at actual profile and small-preview sizes."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]

class ProfileBorder(unittest.TestCase):
 def test_whole_portrait_border_scales_into_small_profiles(self):
  source=(ROOT/'source/indra/newview/llaurexashop.cpp').read_text(encoding='utf-8')
  start=source.index('void art(const std::string& item,')
  body=source[start:source.index(' auto image=artwork(item);',start)]+' (void)cover;\n}\n'
  policy(r'''
#include <cassert>
#include <map>
#include <string>
using F32=float;
struct LLRect{int mLeft,mTop,mRight,mBottom;int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}};
struct LLRectf{float mLeft,mTop,mRight,mBottom;LLRectf(float l=0,float t=0,float r=0,float b=0):mLeft(l),mTop(t),mRight(r),mBottom(b){}};
struct LLColor4{static LLColor4 white;LLColor4 operator%(float)const{return {};}};LLColor4 LLColor4::white;
struct Image{LLRectf clip{0,1,.625f,.375f};int slices=0,draws=0;void setScaleRegion(LLRectf){++slices;}void draw(LLRect,LLColor4){++draws;}void* getImage(){return this;}LLRectf getClipRegion(){return clip;}}image;
bool ready=true,reduced=false;int whole=0,fallback=0;LLRect drawn{};LLRectf sampled{};
bool known(const std::string&){return true;}std::map<std::string,int> remoteArt;
Image* artwork(const std::string&){return ready?&image:nullptr;}
std::string frameStyle(const std::string&){return "moonveil";}
struct Settings{bool getBOOL(const char*){return reduced;}}gSavedSettings;
struct LLFrameTimer{static double getElapsedSeconds(){return 4.;}};
namespace AurexaProfileDraw{void rounded(LLRect rect,float,LLColor4,LLColor4,void*,LLRectf uv){++whole;drawn=rect;sampled=uv;}}
namespace AurexaPremium{void frame(const std::string&,LLRect,float,bool,float,bool,bool base){if(base)++fallback;}}
'''+body+r'''
int main(){
 for(int size:{16,32,122,132,256,512})for(bool still:{false,true}){
  image.slices=image.draws=whole=0;reduced=still;LLRect rect{32,236,32+size,236-size};art("moonveil_border",rect);
  assert(image.slices==0&&image.draws==0&&whole==1);assert(drawn.getWidth()==size&&drawn.getHeight()==size);
  assert(sampled.mLeft==image.clip.mLeft&&sampled.mRight==image.clip.mRight&&sampled.mBottom==image.clip.mBottom&&sampled.mTop==image.clip.mTop);
 }
 ready=false;whole=0;art("moonveil_border",{0,132,132,0});assert(whole==0&&fallback==1);
}
''')

if __name__=='__main__':unittest.main()
