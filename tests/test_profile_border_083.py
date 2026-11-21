"""Exercise the shipped border draw path at actual profile and small-preview sizes."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]

class ProfileBorder(unittest.TestCase):
 def test_shop_frames_keep_their_artwork_and_custom_frames_keep_their_clear_center(self):
  source=(ROOT/'source/indra/newview/llaurexashop.cpp').read_text(encoding='utf-8')
  start=source.index('void AurexaShop::drawCardFrame(')
  draw=source[start:source.index('\nnamespace {',start)]
  policy(r'''
#include <cassert>
#include <map>
#include <string>
using F32=float;
struct LLRect {
 int mLeft,mTop,mRight,mBottom;
 int getWidth()const{return mRight-mLeft;}
 int getHeight()const{return mTop-mBottom;}
 bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}
 void stretch(int n){mLeft-=n;mRight+=n;mTop+=n;mBottom-=n;}
};
struct LLRectf {
 float l,t,r,b;
 LLRectf(float left,float top,float right,float bottom):l(left),t(top),r(right),b(bottom){}
};
struct LLColor4 {static LLColor4 white; LLColor4 operator%(float)const{return {};}}; LLColor4 LLColor4::white;
struct LLUUID {};
struct LLView {LLRect getLocalRect()const{return {0,750,670,0};}};
struct LLViewDrawContext {float mAlpha=1.f;static LLViewDrawContext getCurrentContext(){return {};}};
struct LLLocalClipRect {explicit LLLocalClipRect(const LLRect&){} };
struct LLFrameTimer {static double getElapsedSeconds(){return 4.;}};
struct Settings {bool getBOOL(const char*){return true;}} gSavedSettings;
struct Image {
 LLRectf uv{0.f,.75f,1.f,0.f};
 LLRectf getClipRegion()const{return uv;}
 Image* getImage(){return this;}
} frameImage;
enum class Rendered {Nothing, NineSlice, WholeCell, CustomTrim, Loading, NewMaster};
Rendered rendered=Rendered::Nothing;
bool newReady=false;
namespace AeloDecorationArt {
 bool draw(const std::string& id,const LLRect&,float){if(newReady&&id=="crimson_court_frame"){rendered=Rendered::NewMaster;return true;}return false;}
}
std::string selected="moonveil_frame", artEndpoint="shop";
std::map<std::string,int> remoteArt;
std::string endpoint(){return "shop";}
std::string frameStyle(const std::string&){return "moonveil";}
struct Selection {
 Selection operator[](const char*)const{return {};}
 std::string asString()const{return selected;}
};
Selection profileItems(const LLUUID&){return {};}
Image* profileArtwork(const std::string&,float){return selected=="loading"?nullptr:&frameImage;}
using LLUIImagePtr=Image*;
bool sharpFrames=false, tierAvailable=false;
bool sharpUploadedProfileFrames(){return sharpFrames;}
bool drawUploadedProfileFrame(const std::string&,const LLRect&,float){
 if(tierAvailable)rendered=Rendered::NineSlice;
 return tierAvailable;
}
struct AurexaThemePalette {static AurexaThemePalette current(){return {};} LLColor4 accent;};
struct AurexaShop{static void drawCardFrame(const LLUUID&,LLView*);};
namespace AurexaProfileDraw {
 bool profileTrim(const LLRect&,Image*,const LLRectf&,float){rendered=Rendered::CustomTrim;return true;}
}
namespace AurexaPremium {
 void frame(const std::string&,const LLRect&,float,bool,float,bool,bool){assert(rendered==Rendered::CustomTrim);}
}
void checkBounds(int x,int y,int w,int h){assert(x==3&&y==3&&w==664&&h==744);}
void gl_draw_scaled_image_with_border(int x,int y,int w,int h,Image*,LLColor4,bool,const LLRectf& uv,const LLRectf& center){
 checkBounds(x,y,w,h);
 assert(uv.b==0.f&&uv.t==.75f);
 assert(center.l==.22f&&center.b==.22f&&center.r>.779f&&center.r<.781f&&center.t==center.r);
 rendered=Rendered::NineSlice;
}
void gl_draw_scaled_image(int x,int y,int w,int h,Image*,LLColor4,const LLRectf& uv){
 checkBounds(x,y,w,h);
 assert(uv.l==.251f&&uv.b==.501f&&uv.r==.499f&&uv.t==.749f);
 rendered=Rendered::WholeCell;
}
void gl_rect_2d(const LLRect&,LLColor4,bool){rendered=Rendered::Loading;}
'''+draw+r'''
int main(){
 LLView profile;
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::CustomTrim);
 selected="contact_sheet_frame";
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::CustomTrim);
 frameImage.uv=LLRectf(.251f,.749f,.499f,.501f);
 selected="kitty_hotline_frame";
 remoteArt[selected]=1;
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::CustomTrim);
 selected="custom_abcdef0123456789";
 remoteArt[selected]=1;
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::CustomTrim);
 sharpFrames=true;
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::CustomTrim);
 tierAvailable=true;
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::NineSlice);
 newReady=true;selected="crimson_court_frame";
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::NewMaster); // Official new art wins over retired atlases and remote caches.
 selected="loading";
 AurexaShop::drawCardFrame({},&profile);
 assert(rendered==Rendered::Loading);
}
''')

 def test_custom_frame_keeps_controls_clear_at_any_profile_size(self):
  source=(ROOT/'source/indra/newview/llaurexaprofiledraw.h').read_text(encoding='utf-8')
  start=source.index('inline bool profileTrim(')
  trim=source[start:source.index('inline bool frame(',start)]
  policy(r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <vector>
using F32 = float;
using std::min;
template<class T> T llmin(T a,T b){return min(a,b);}
struct LLRect{int mLeft,mTop,mRight,mBottom;int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}};
struct LLRectf{float mLeft,mTop,mRight,mBottom;float getWidth()const{return mRight-mLeft;}float getHeight()const{return mTop-mBottom;}};
struct LLTexture{};
struct LLTexUnit{enum{TT_TEXTURE};bool bind(LLTexture*){return true;}void unbind(int){}};
struct LLRender{enum{TRIANGLES};};
struct Vertex{float x,y,u,v;};
struct {LLTexUnit texture; std::vector<Vertex> vertices; float u,v;
 LLTexUnit* getTexUnit(int){return &texture;}void color4f(float,float,float,float){}
 void begin(int){vertices.clear();}void end(){}void texCoord2f(float x,float y){u=x;v=y;}
 void vertex2f(float x,float y){vertices.push_back({x,y,u,v});}
} gGL;
'''+trim+r'''
int main(){
 LLTexture texture;
 const LLRectf atlas{.251f,.749f,.499f,.501f};
 for(const LLRect box:std::array<LLRect,4>{{{3,597,377,3},{3,797,577,3},{3,1077,1021,3},{3,2157,2045,3}}}){
  assert(profileTrim(box,&texture,atlas,1.f));
  assert(gGL.vertices.size()==48);
  for(size_t i=0;i<gGL.vertices.size();i+=6){
   bool left=true,right=true,top=true,bottom=true;
   for(size_t j=i;j<i+6;++j){
    const auto& v=gGL.vertices[j];
    left &= v.x<=box.mLeft+72.f;
    right &= v.x>=box.mRight-72.f;
    top &= v.y>=box.mTop-72.f;
    bottom &= v.y<=box.mBottom+72.f;
    assert(v.x>=box.mLeft && v.x<=box.mRight && v.y>=box.mBottom && v.y<=box.mTop);
    assert(v.u>=atlas.mLeft && v.u<=atlas.mRight && v.v>=atlas.mBottom && v.v<=atlas.mTop);
   }
   assert(left || right || top || bottom);
  }
 }
 assert(!profileTrim({0,2,2,0},&texture,atlas,1.f));
 assert(!profileTrim({0,400,400,0},nullptr,atlas,1.f));
}
''')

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
namespace AeloDecorationArt{bool known(const std::string&){return false;}void draw(const std::string&,LLRect,float){assert(false);}}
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
