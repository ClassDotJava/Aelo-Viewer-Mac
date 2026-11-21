"""Actual loop pixels, playback/geometry and native call sites; no viewer build."""
from pathlib import Path
import hashlib,json,unittest
import numpy as np
from PIL import Image
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'
PROJECT=ROOT/'design/nametag-interiors-2026'


class AnimatedInteriors(unittest.TestCase):
    def test_actual_native_scene_draw_restores_gl_state_and_keeps_grouped_caps(self):
        source=(NV/'llaelodecorationart.cpp').read_text(encoding='utf-8')
        start=source.index('bool sceneInterior(')
        body=source[start:source.index('\n}\nbool interior(',start)]
        policy(r'''
#include "llaelodecorationartdata.h"
#include "llaelonametagscenes.h"
#include <cassert>
#include <string>
#include <vector>
using S32=int;using F32=float;
constexpr float F_PI=3.14159265358979323846f;
template<class T>T llmin(T a,T b){return std::min(a,b);}template<class T>T llmax(T a,T b){return std::max(a,b);}
struct LLRect {int mLeft,mTop,mRight,mBottom;bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}int getCenterX()const{return (mLeft+mRight)/2;}int getCenterY()const{return (mTop+mBottom)/2;}};
struct LLVector3{float mV[3];LLVector3 operator*(float n)const{return {{mV[0]*n,mV[1]*n,mV[2]*n}};}LLVector3 operator+(LLVector3 b)const{return {{mV[0]+b.mV[0],mV[1]+b.mV[1],mV[2]+b.mV[2]}};}};
struct LLColor4{float mV[4];};
struct LLRender{enum{TRIANGLE_FAN,BT_ALPHA,BF_ONE,BF_ZERO};struct Scale{float mV[2]={1,1};};static Scale sUIGLScaleFactor;};LLRender::Scale LLRender::sUIGLScaleFactor;
struct LLTexUnit{enum{TT_TEXTURE};bool bound=false;void unbind(int){bound=false;}void bind(void*){bound=true;}};
struct Draw{float color[4];bool textured=false;};
struct GL{LLTexUnit unit;Draw current{};std::vector<Draw> draws;bool alpha=true;LLTexUnit* getTexUnit(int){return &unit;}
 void color4f(float a,float b,float c,float d){current={{a,b,c,d},unit.bound};}void color4fv(const float* p){color4f(p[0],p[1],p[2],p[3]);}
 void begin(int mode){assert(mode==LLRender::TRIANGLE_FAN);}void end(){draws.push_back(current);}
 void vertex2f(float x,float y){assert(std::isfinite(x)&&std::isfinite(y)&&x>=-.001f&&y>=-.001f&&x<=560.001f&&y<=90.001f);}void vertex3fv(const float* p){for(int n=0;n<3;++n)assert(std::isfinite(p[n]));}
 void texCoord2f(float u,float v){assert(u>=0&&u<=1&&v>=0&&v<=1);}
 void setSceneBlendType(int){alpha=true;}void blendFunc(int a,int b,int c,int d){assert(a==LLRender::BF_ONE&&b==LLRender::BF_ONE&&c==LLRender::BF_ZERO&&d==LLRender::BF_ONE);alpha=false;}
}gGL;
bool motion=true,loaded=true;double clockTime=.0625;
struct LLFrameTimer{static double getElapsedSeconds(){return clockTime;}};
bool animated(){return motion;}
struct Resource {struct Ref{void* get(){return this;}} texture;float u=1,v=1;} fixtureImage;
Resource* resource(const AeloDecorationData::Entry& asset,int pixels){assert(std::string(asset.id).ends_with("_scene"));assert(pixels==1024||pixels==2048);return loaded?&fixtureImage:nullptr;}
'''+body+r'''
int main(){const LLRect box{0,90,560,0};const LLColor4 wash{{.95f,.9f,.95f,.68f}};
 for(bool top:{false,true})for(bool bottom:{false,true}){
  gGL.draws.clear();assert(sceneInterior("crimson_court_chat",box,1.f,nullptr,nullptr,nullptr,&wash,top,bottom));
  assert(gGL.draws.size()==4&&gGL.alpha&&!gGL.unit.bound);
  assert(gGL.draws[0].color[0]==0.f&&gGL.draws[0].color[3]==1.f);
  assert(std::abs(gGL.draws[1].color[0]+gGL.draws[2].color[0]-1.f)<.0001f);
 }
 motion=false;gGL.draws.clear();assert(sceneInterior("moonveil_nametag",box,.4f,nullptr,nullptr,nullptr,nullptr,true,true));assert(gGL.draws.size()==2&&gGL.alpha);
 loaded=false;gGL.draws.clear();assert(sceneInterior("moonveil_nametag",box,1.f,nullptr,nullptr,nullptr,&wash,true,true));assert(gGL.draws.size()==2);
 assert(!sceneInterior("unknown_creator_chat",box,1.f,nullptr,nullptr,nullptr,&wash,true,true));
 loaded=true;LLVector3 origin{{1,2,3}},x{{1,0,0}},y{{0,1,0}};
 assert(sceneInterior("kitty_hotline_nametag",box,1.f,&origin,&x,&y,nullptr,true,true));
}
''',standard='c++20')

    def test_every_tag_has_a_real_32_frame_loop_with_bounded_atlas(self):
        report=json.loads((PROJECT/'build-report.json').read_text(encoding='utf-8'))
        rows=report['artwork'];self.assertEqual(len(rows),33)
        for row in rows:
            with self.subTest(id=row['id']):
                path=NV/'skins/default/textures'/row['atlas']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),row['sha256'])
                with Image.open(path) as image:
                    self.assertEqual(image.size,(2048,1024));self.assertEqual(image.mode,'RGBA')
                    gutter=row['gutter']
                    frames=[np.asarray(image.crop(((n%4)*512+gutter,(n//4)*128+gutter,(n%4+1)*512-gutter,(n//4+1)*128-gutter))).copy() for n in range(32)]
                self.assertEqual(len({hashlib.sha256(f.tobytes()).digest() for f in frames}),32)
                changed=np.max(np.abs(frames[0][:,:,:3].astype(int)-frames[8][:,:,:3].astype(int)),axis=2)
                self.assertGreater(float((changed>5).mean()),.1)
                self.assertTrue(all(int(f[:,:,3].min())==255 for f in frames))
                with Image.open(ROOT/row['preview']) as gif:
                    self.assertEqual(gif.n_frames,32);self.assertEqual(gif.info['loop'],0)

    def test_every_chat_pack_resolves_to_a_matching_loop(self):
        report=json.loads((ROOT/'design/decoration-art-2026/build-report.json').read_text())
        scenes={r['id'] for r in json.loads((PROJECT/'build-report.json').read_text())['artwork']}
        chats=[r for r in report['artwork'] if r['kind']=='chat']
        self.assertEqual(len(chats),17)
        for row in chats:self.assertIn(row['id'].removesuffix('_chat')+'_nametag',scenes)

    def test_actual_cpp_playback_is_seamless_smooth_and_respects_reduced_motion(self):
        policy(r'''
#include "llaelonametagscenes.h"
#include <cassert>
#include <limits>
int main(){using namespace AeloNameTagScenes;
 assert(entries.size()==33);auto a=playback(0.,true);assert(a.first==0&&a.second==1&&a.blend==0.f);
 a=playback(3.999,true);assert(a.first==31&&a.second==0&&a.blend>.99f);
 a=playback(4.,true);assert(a.first==0&&a.blend==0.f);
 for(double t:{0.,.025,2.,4.,1.e6}){a=playback(t,false);assert(a.first==0&&a.second==0&&a.blend==0.f);}
 assert(playback(std::numeric_limits<double>::quiet_NaN(),true).first==0);
 for(int n=0;n<32;++n){const auto box=uv(n);assert(box[0]>=0.f&&box[1]>=0.f&&box[2]<=1.f&&box[3]<=1.f);assert(box[2]>box[0]&&box[3]>box[1]);}
}
''',standard='c++20')

    def test_fixed_bezel_ornaments_keep_uniform_source_scale(self):
        policy(r'''
#include "llaelodecorationgeometry.h"
#include <cassert>
int main(){using namespace AeloDecorationGeometry;
 for(const auto& art:AeloDecorationData::entries){if(std::string_view(art.kind)!="nametag")continue;
  for(const auto size:{std::array{80,54},std::array{238,88},std::array{384,104}}){
   const Rect box{0,size[1],size[0],0};const float f=scale(art,box);
   compose(art,box,true,true,[&](Rect r,float u0,float v0,float u1,float v1){
    const float w=(u1-u0)*art.width,h=(v1-v0)*art.height;
    // Only one-pixel connectors may grow; every painted feature keeps scale.
    if(w>2.1f&&h>2.1f){assert(std::abs(r.width()-w*f)<=1.1f);assert(std::abs(r.height()-h*f)<=1.1f);}
   });
  }
 }
}
''',standard='c++20')

    def test_native_interiors_cover_the_gap_beneath_the_rim(self):
        shop=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
        art=(NV/'llaelodecorationart.cpp').read_text(encoding='utf-8')
        self.assertIn('AeloDecorationArt::interior(activeChat+"_chat",body,alpha,chatSurface(own)%(.68f*alpha),topCap,bottomCap)',shop)
        self.assertIn('AeloDecorationArt::worldInterior(tag,body,origin,xAxis,yAxis,alpha)',shop)
        self.assertGreaterEqual(shop.count('body.stretch(-7)'),2)
        self.assertIn('AeloNameTagScenes::playback(',art)
        self.assertIn('frame.second:frame.first',art)
        self.assertIn('density>1.25f?2048:1024',art)
        self.assertIn('LLRender::BF_ZERO,LLRender::BF_ONE',art)
        self.assertIn('gGL.setSceneBlendType(LLRender::BT_ALPHA);gGL.color4f(1.f,1.f,1.f,1.f)',art)


if __name__=='__main__':unittest.main()
