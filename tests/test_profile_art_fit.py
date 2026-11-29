"""Exercise portrait contours and live group layout, without building the viewer."""
from pathlib import Path
import json
import sys
import unittest
from PIL import Image, ImageDraw
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


class ProfileArtFit(unittest.TestCase):
    @unittest.skipUnless((ROOT/'tools/build_profile_apertures.py').is_file() and
                         (ROOT/'design/decoration-art-2026/build-report.json').is_file(),
                         'Full artwork workspace required for original-pixel verification')
    def test_every_contour_encloses_the_actual_photo_opening(self):
        sys.path.insert(0,str(ROOT/'tools'))
        from build_profile_apertures import aperture
        rows=json.loads((ROOT/'design/decoration-art-2026/build-report.json').read_text())['artwork']
        records=[]
        for row in rows:
            if row['kind']!='border':continue
            shape=aperture(row);records.append(shape)
            with self.subTest(id=row['id']),Image.open(NV/'skins/default/textures'/row['native']) as image:
                w,h=image.size;l,t,r,b=row['margins']
                hole=image.getchannel('A').point(lambda p:255 if p>2 else 0)
                ImageDraw.floodfill(hole,((l+w-r)//2,(t+h-b)//2),128)
                hole=hole.point(lambda p:255 if p==128 else 0)
                covered=Image.new('L',image.size)
                draw=ImageDraw.Draw(covered)
                for top,bottom,left,right in shape['bands']:
                    draw.rectangle((left,top,right-1,bottom-1),fill=255)
                # Every aperture pixel gets photo content. Whole-square and
                # largest-clear-rectangle fits both fail this pixel assertion.
                uncovered=Image.eval(covered,lambda p:255-p)
                from PIL import ImageChops
                self.assertIsNone(ImageChops.multiply(uncovered,hole).getbbox())
                self.assertEqual(covered.getpixel((0,0)),0)
                self.assertEqual(covered.getpixel((w-1,h-1)),0)
        self.assertEqual(len(records),33)
        header=(NV/'llaeloportraitapertures.h').read_text()
        for i,shape in enumerate(records):
            serialized='inline constexpr Band bands'+str(i)+'[]{'+','.join('{'+','.join(map(str,band))+'}' for band in shape['bands'])+'};'
            self.assertIn(serialized,header)

    def test_production_portrait_draw_and_border_use_the_same_transform(self):
        source=(NV/'llaelodecorationart.cpp').read_text()
        # Use the real crop helper and require its declaring header. A mock
        # cover() previously hid the missing include from this regression.
        self.assertIn('#include "llaurexaprofiledraw.h"',source)
        drawing=(NV/'llaurexaprofiledraw.h').read_text()
        cover='inline LLRectf cover('+drawing.split('inline LLRectf cover(',1)[1].split('// Map a cover crop',1)[0]
        render=source[source.index('bool portrait(std::string_view'):source.index('\nnamespace {\nbool sceneInterior')]
        policy(r'''
#include "llaelodecorationgeometry.h"
#include "llaeloportraitapertures.h"
#include <cassert>
#include <vector>
using F32=float;using S32=int;
int ll_round(float x){return int(std::lround(x));}
struct LLRect {int mLeft,mTop,mRight,mBottom;int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}};
struct LLRectf {float mLeft,mTop,mRight,mBottom;LLRectf(float l,float t,float r,float b):mLeft(l),mTop(t),mRight(r),mBottom(b){}float getWidth()const{return mRight-mLeft;}float getHeight()const{return mTop-mBottom;}};
struct LLTexture {int getWidth()const{return 600;}int getHeight()const{return 900;}};
struct LLLocalClipRect {explicit LLLocalClipRect(LLRect){}};
namespace LLTexUnit {enum {TT_TEXTURE};}
namespace LLRender {enum {BT_ALPHA,TRIANGLES};}
namespace AurexaProfileDraw {
''' + cover + r'''
}
struct GL {
 std::vector<std::array<float,2>> vertices,uvs;
 GL* getTexUnit(int){return this;}bool bind(LLTexture*){return true;}
 void unbind(int){}void setSceneBlendType(int){}void color4f(float,float,float,float){}
 void begin(int){vertices.clear();uvs.clear();}void end(){}
 void vertex2f(float x,float y){vertices.push_back({x,y});}
 void texCoord2f(float u,float v){uvs.push_back({u,v});}
} gGL;
''' + render + r'''
int main(){
 for(const auto dimensions:std::array{std::array{600,900,132,132},std::array{1200,600,76,144},std::array{600,900,220,132}}){
  const auto crop=AurexaProfileDraw::cover(dimensions[0],dimensions[1],dimensions[2],dimensions[3]);
  assert(crop.mLeft>=0.f&&crop.mRight<=1.f&&crop.mBottom>=0.f&&crop.mTop<=1.f);
  const float actualAspect=crop.getWidth()*float(dimensions[0])/(crop.getHeight()*float(dimensions[1]));
  assert(std::abs(actualAspect-float(dimensions[2])/float(dimensions[3]))<.0001f);
 }
 LLTexture texture;
 for(const auto& shape:AeloPortraitApertures::shapes)
 for(int size:{76,132,144,220}){
  const auto* art=AeloDecorationData::find(shape.id);assert(art);
  const AeloDecorationGeometry::Rect outer{0,size,size,0};
  const auto box=AeloDecorationGeometry::borderBounds(*art,outer);
  int calls=0;
  AeloDecorationGeometry::compose(*art,outer,true,true,[&](auto r,float,float,float,float){
   assert(r.left==box.left&&r.right==box.right&&r.top==box.top&&r.bottom==box.bottom);++calls;
  });assert(calls==1);
  // This local photo widget occupies exactly the same transformed source plane.
  assert(portrait(shape.id,{0,box.height(),box.width(),0},&texture,1.f));
  assert(gGL.vertices.size()==size_t(shape.count)*6);
  for(const auto& p:gGL.vertices){assert(p[0]>=-1.f&&p[0]<=box.width()+1.f&&p[1]>=0.f&&p[1]<=box.height());}
  for(const auto& uv:gGL.uvs)for(float n:uv)assert(std::isfinite(n)&&n>=-.04f&&n<=1.04f);
 }
 assert(!portrait("unrecognized",{0,144,144,0},&texture,1.f));
 assert(portrait("crimson_court_border",{0,144,144,0},nullptr,1.f)); // No whole-square loading fallback.
}
''',standard='c++20')

    def test_group_icons_and_wrapped_names_stay_inside_the_painted_caps(self):
        native=(ROOT/'source/indra/llui/llaelonativepremium.h').read_text()
        caps=native[native.index('struct FrameCaps'):native.index('inline void picture(')]
        source=(NV/'llpanelprofile.cpp').read_text()
        layout=source[source.index('    const S32 tileWidth = (gridWidth-'):source.index('\n    rightTop += groupsHeight+gap;')]
        policy(r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <string_view>
#include <vector>
using S32=int;using F32=float;
template<class T>T llmin(T a,T b){return std::min(a,b);}template<class T>T llmax(T a,T b){return std::max(a,b);}
S32 ll_round(float n){return int(std::lround(n));}
struct LLRect {int mLeft,mTop,mRight,mBottom;int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}int getCenterY()const{return (mTop+mBottom)/2;}};
namespace AeloNativePremium {
''' + caps + r'''
}
struct LLView {
 LLRect rect{0,112,240,0};LLView *icon=nullptr,*name=nullptr;
 LLRect getLocalRect()const{return {0,rect.getHeight(),rect.getWidth(),0};}
 template<class T>T* getChild(const char* key){return std::string_view(key)=="insignia"?icon:name;}
};
int main(){
 for(int gridWidth:{220,280,336,440,456,600,720,1200}){
  const int tileHeight=112,tileColumns=std::clamp((gridWidth+8)/228,1,3),gridHeight=600,tileCount=3;
  std::array<LLView,3> tiles{},icons{},names{};std::vector<LLView*> mShowcaseGroupTiles;
  for(int i=0;i<3;++i){tiles[i].icon=&icons[i];tiles[i].name=&names[i];mShowcaseGroupTiles.push_back(&tiles[i]);}
  const auto place=[](LLView* view,int edge,int x,int y,int w,int h){assert(w>0&&h>0);view->rect={x,edge-y,x+w,edge-y-h};};
''' + layout + r'''
  for(int i=0;i<3;++i){
   const auto well=AeloNativePremium::controlContentRect(tiles[i].getLocalRect());
   for(const auto& content:{icons[i].rect,names[i].rect}){
    assert(content.mLeft>=well.mLeft&&content.mRight<=well.mRight);
    assert(content.mTop<=well.mTop&&content.mBottom>=well.mBottom);
   }
   assert(names[i].rect.getWidth()>=96);assert(names[i].rect.getHeight()>=30);
   assert(icons[i].rect.getWidth()>=28&&icons[i].rect.mRight+8<=names[i].rect.mLeft);
  }
 }
}
''',standard='c++20')


if __name__=='__main__':unittest.main()
