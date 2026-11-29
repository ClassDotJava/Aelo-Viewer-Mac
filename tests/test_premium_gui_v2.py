"""Fresh premium assets and actual native paint geometry; no viewer build/run."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import unittest
from PIL import Image
from test_native_premium_resizer import compile_helper

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'source/indra/llui'
NV = ROOT / 'source/indra/newview'
ART = ROOT / 'design/premium-gui-2026-11-27'
OUT = ROOT / 'build-work/premium-gui-2026-11-27'


def cpp_float(value):
    return format(float(value), '.9f') + 'f'


class PremiumGui(unittest.TestCase):
    def test_asset_gutters_cannot_leave_pale_rectangular_mattes(self):
        themes = json.loads((ART/'artwork.json').read_text(encoding='utf-8'))['themes']
        for theme in themes:
            with Image.open(ROOT/theme['file']) as image:
                for cell in theme['cells']:
                    l,t,r,b = cell['crop']
                    for x,y in ((l+3,t+3),(r-6,t+3),(l+3,b-6),(r-6,b-6)):
                        self.assertLessEqual(image.getpixel((x,y))[3],16,(theme['id'],cell['crop'],x,y))

    def test_small_control_materials_animate_with_pinned_edges_and_reduced_motion(self):
        native = (UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        context = 'struct MotionContext' + native.split('struct MotionContext',1)[1].split('inline F32 compassDepth',1)[0]
        quad = 'inline void quad(' + native.split('inline void quad(',1)[1].split('inline const Sample& bindCell',1)[0]
        code = r'''
#include "llaelonativemotion.h"
#include <algorithm>
#include <iostream>
#include <cassert>
#include <array>
#include <vector>
#include <string_view>
using S32=int;using F32=float;using F64=double;
constexpr float F_PI=3.141592653589793f,F_TWO_PI=F_PI*2.f;
template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}
struct LLRect{int mLeft,mTop,mRight,mBottom;LLRect(int l=0,int t=0,int r=0,int b=0):mLeft(l),mTop(t),mRight(r),mBottom(b){}
 int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}};
struct LLColor4{float mV[4]{1,1,1,1};static const LLColor4 white;};const LLColor4 LLColor4::white{};
struct Artwork{bool guiV2=true;}artwork;
struct MotionMapDraw{MotionMapDraw(){}~MotionMapDraw(){}}; // the motion-map shader hook is exercised by the viewer, not this harness
namespace LLRender{enum{TRIANGLES};}
struct Vertex{float x,y,u,v,light;};std::vector<Vertex> vertices;
struct GL{float u=0,v=0,light=1;void begin(int){}void end(){}void color4f(float r,float,float,float){light=r;}
 void texCoord2f(float x,float y){u=x;v=y;}void vertex2f(float x,float y){vertices.push_back({x,y,u,v,light});}}gGL;
''' + context + r'''
void artVertex(float x,float y,const AeloNativeMotion::Point*){assert(motionContext.stationary);gGL.vertex2f(x,y);}
''' + quad + r'''
int main(){
 for(const auto& profile:AeloNativeMotion::profiles)for(bool detailed:{false,true}){
  const LLRect box(0,8,8,0);std::vector<Vertex> initial;bool moved=false,illuminated=false;
  for(int step=0;step<25;++step){
   MotionScope scope(profile.id,box,profile.period*float(step)/25.f,true,detailed,.65f);motionContext.stationary=true;
   vertices.clear();quad(box,0.f,0.f,1.f,1.f,1.f,LLColor4::white,true);assert(vertices.size()>=24);
   if(step==0)initial=vertices;
   assert(vertices.size()==initial.size());
   for(size_t n=0;n<vertices.size();++n){const auto& p=vertices[n];const auto& first=initial[n];
    assert(p.x==first.x&&p.y==first.y);
    assert(p.u>=0.f&&p.u<=1.f&&p.v>=0.f&&p.v<=1.f);
    if(p.x==0.f||p.x==8.f||p.y==0.f||p.y==8.f){assert(std::abs(p.u-p.x/8.f)<.00001f&&std::abs(p.v-p.y/8.f)<.00001f);}
    else if(std::abs(p.u-first.u)+std::abs(p.v-first.v)>.00001f)moved=true;
    if(std::abs(p.light-first.light)>.00001f)illuminated=true;
   }
  }
  using Kind=AeloNativeMotion::Kind;
  const bool rigid=profile.kind==Kind::Metal||profile.kind==Kind::Solar||profile.kind==Kind::Neon||profile.kind==Kind::Transit||profile.kind==Kind::Embers;
  if(rigid?!illuminated:!moved){std::cerr<<"Missing material animation: "<<profile.id<<" detailed="<<detailed<<'\n';return 2;}
  for(int step=0;step<2;++step){
   MotionScope scope(profile.id,box,profile.period*float(step),false,detailed,.65f);motionContext.stationary=true;
   vertices.clear();quad(box,0.f,0.f,1.f,1.f,1.f,LLColor4::white,true);
   for(const auto& p:vertices)assert(std::abs(p.u-p.x/8.f)<.00001f&&std::abs(p.v-p.y/8.f)<.00001f&&p.light==1.f);
  }
 }
}
'''
        with tempfile.TemporaryDirectory(prefix='aelo-gui-material-') as temp:
            folder = Path(temp)
            source = folder/'material.cpp'
            source.write_text(code, encoding='utf-8')
            exe = compile_helper(folder, source)
            subprocess.run([str(exe)], check=True)

    def test_fresh_art_survives_the_real_native_optical_resizer(self):
        themes = json.loads((ART/'artwork.json').read_text(encoding='utf-8'))['themes']
        records = []
        with tempfile.TemporaryDirectory(prefix='aelo-fresh-art-pixels-') as temp:
            folder = Path(temp)
            exe = compile_helper(folder)
            cases, expected = [], {}
            for theme in themes:
                with Image.open(ROOT/theme['file']) as sheet:
                    for index in (0, 1, 7, 15):
                        image = sheet.crop(theme['cells'][index]['crop'])
                        rgba = bytearray(image.tobytes())
                        for pixel in range(3, len(rgba), 4):
                            rgba[pixel] = max(0, (rgba[pixel]-16)*255//239)
                        raw = folder/f'{theme["id"]}_{index}.rgba'
                        raw.write_bytes(rgba)
                        for size in (24, 64, 256):
                            ident = f'{theme["id"]}_{index}_{size}'
                            expected[ident] = size
                            cases.append(f'"{ident}" "{raw.as_posix()}" {image.width} {image.height} {size} {size}')
            manifest = folder/'sizes.txt'
            manifest.write_text('\n'.join(cases)+'\n', encoding='utf-8')
            result = subprocess.run([str(exe), str(manifest)], text=True, capture_output=True, check=True)
            for line in result.stdout.splitlines():
                ident, width, height, count, alpha = line.split()
                width, height, count, alpha = map(int, (width, height, count, alpha))
                self.assertEqual((width, height), (expected[ident], expected[ident]))
                self.assertEqual(count, width*height*4)
                self.assertGreater(alpha, 0, ident)
                records.append(dict(id=ident, width=width, height=height, bytes=count, alpha=alpha))
            self.assertEqual(len(records), len(expected))
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT/'optical-report.json').write_text(json.dumps(dict(method='Actual production C++ optical resizer, generated PNGs unmodified', cases=records), indent=2)+'\n', encoding='utf-8')

    def test_every_theme_has_fresh_complete_art_including_a_dedicated_top_bar(self):
        roster = json.loads((ART/'artwork.json').read_text(encoding='utf-8'))
        original = json.loads((ROOT/'design/native-premium-2026/roster.json').read_text(encoding='utf-8'))
        self.assertEqual({r['id'] for r in roster['themes']}, {r['id'] for r in original['themes']})
        self.assertEqual(roster['roles'][7], 'top_bar')
        hashes = set()
        for row in roster['themes']:
            data = (ROOT/row['file']).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            self.assertEqual(sha, row['sha256'])
            hashes.add(sha)
            with Image.open(ROOT/row['file']) as image:
                self.assertEqual(image.mode, 'RGBA')
                self.assertEqual(image.width, image.height)
                self.assertLessEqual(image.width, 2048)
            record = json.loads((ART/(row['id']+'.json')).read_text(encoding='utf-8'))
            self.assertEqual(record['tool'], 'built-in image_gen')
            self.assertIn('TOP BAR', record['prompt'])
            self.assertNotEqual(sha, hashlib.sha256((NV/f'skins/default/textures/aurexa/native-premium-v1/{row["id"]}.png').read_bytes()).hexdigest())
            self.assertEqual(len(row['cells']), 16)
            for cell in row['cells']:
                l,b,r,t = cell['content']
                self.assertTrue(0 <= l < r <= 1 and 0 <= b < t <= 1)
        self.assertEqual(len(hashes), 23)

    def test_native_gui_painter_fits_all_art_and_keeps_text_geometry_still(self):
        native = (UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        appearance = (UI/'llaeloappearance.h').read_text(encoding='utf-8')
        components = (UI/'llaurexacomponents.h').read_text(encoding='utf-8')
        mix = 'inline LLColor4 mix(' + components.split('inline LLColor4 mix(',1)[1].split('struct EdgePoint',1)[0]
        colors = 'inline F32 luminance(' + appearance.split('inline F32 luminance(',1)[1].split('inline bool scheduledDark',1)[0]
        finish = 'struct ControlFinish' + native.split('struct ControlFinish',1)[1].split('inline void quietControl',1)[0]
        painter = 'inline void guiEmblem(' + native.split('inline void guiEmblem(',1)[1].split('inline bool draw(',1)[0]
        stubs = r'''
#include "llaelopremiumlayout.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using S32=int;using F32=float;using F64=double;
template<class T>T llmin(T a,T b){return std::min(a,b);}
template<class T>T llmax(T a,T b){return std::max(a,b);}
template<class T>T llclamp(T a,T b,T c){return std::clamp(a,b,c);}
int ll_round(float value){return int(std::lround(value));}
struct LLRect{int mLeft=0,mTop=0,mRight=0,mBottom=0;
 LLRect()=default;LLRect(int l,int t,int r,int b):mLeft(l),mTop(t),mRight(r),mBottom(b){}
 int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}
 int getCenterX()const{return(mLeft+mRight)/2;}int getCenterY()const{return(mTop+mBottom)/2;}
 bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}
 void stretch(int n){mLeft-=n;mRight+=n;mBottom-=n;mTop+=n;}
};
struct LLColor4{float mV[4];LLColor4(float r=1,float g=1,float b=1,float a=1):mV{r,g,b,a}{}
 LLColor4 operator%(float a)const{return{mV[0],mV[1],mV[2],mV[3]*a};}static const LLColor4 white,black;};
const LLColor4 LLColor4::white{1,1,1,1},LLColor4::black{0,0,0,1};
namespace LLRender{enum{BF_ONE,BF_ONE_MINUS_SOURCE_ALPHA,BT_ALPHA};}
namespace LLTexUnit{enum{TT_TEXTURE};}
struct Unit{void unbind(int){}}glUnit;
struct GL{Unit*getTexUnit(int){return &glUnit;}void blendFunc(int,int){}void setSceneBlendType(int){}
 void color4f(float,float,float,float){}void pushMatrix(){}void popMatrix(){}
 void translatef(float,float,float){}void rotatef(float,float,float,float){}
}gGL;
struct LLFrameTimer{static double getElapsedSeconds(){return 2.;}};
struct Context{bool stationary=false,detailed=true;}motionContext;
struct MotionScope{Context prior;MotionScope(std::string_view,const LLRect&,double,bool,bool,float):prior(motionContext){}
 ~MotionScope(){motionContext=prior;}};
enum class Surface{Button,Hover,Pressed,Selected,Dock,VerticalDock,Compass,Window,Panel,Chat,Close,Minimize,
 Utility,UtilityHover,UtilityPressed,UtilitySelected,Field,FieldFocused,TopBar};
struct Tile{std::array<float,4>content{0,0,1,1};float aspect=1,usedU=1,usedV=1;};
struct Artwork{std::string id;bool motion=true;std::array<Tile,16>tiles;}artwork;
struct Q{int tile;LLRect r;float u0,v0,u1,v1,alpha;};std::vector<Q>quads;
int bound=0;
const Tile&bindCell(int index,float=0){bound=index;return artwork.tiles[size_t(index)];}
void quad(const LLRect&r,float u0,float v0,float u1,float v1,float alpha,const LLColor4&=LLColor4::white,bool=true){
 if(r.isEmpty())return;
 assert(u0>=0&&u0<u1&&u1<=1.00001f&&v0>=0&&v0<=1.00001f&&v1>=0&&v1<=1.00001f&&v0!=v1);
 assert(alpha>=0&&alpha<=1);
 quads.push_back({bound,r,u0,v0,u1,v1,alpha});
}
struct Face{LLRect box;float radius;LLColor4 top,bottom;};std::vector<Face>faces;
namespace AurexaProfileDraw{void rounded(const LLRect& box,float radius,const LLColor4& top,const LLColor4& bottom){faces.push_back({box,radius,top,bottom});} }
'''.replace('const LLColor4&=','const LLColor4& =')
        source = stubs + '\nnamespace AurexaProfileDraw{'+mix+'}\n'
        source += 'namespace AeloAppearance{struct Tokens{LLColor4 ink;};inline Tokens tokens;'+colors+'}\n'
        source += finish + painter
        source += r'''
void test(const char* id,LLColor4 surface,LLColor4 ink,LLColor4 accent){
 artwork.id=id;AeloAppearance::tokens.ink=ink;
 for(int width:{24,32,44,72,160,240,480})for(int height:{24,28,32,44,64}){
  for(auto role:{Surface::Button,Surface::Hover,Surface::Pressed,Surface::Selected,Surface::Utility,
      Surface::UtilityHover,Surface::UtilityPressed,Surface::UtilitySelected,Surface::Field,Surface::FieldFocused}){
   quads.clear();faces.clear();motionContext.stationary=false;
   assert(guiSurface(role,LLRect(0,height,width,0),.5f,surface,accent,.8f,true));
   // Toolbar keys and main actions wear one bezel per state; everything else
   // stays a clean native control. The well, radius and hit box never change.
   const bool bezel=role==Surface::Button||role==Surface::Hover||role==Surface::Pressed||role==Surface::Selected;
   assert(!motionContext.stationary&&faces.size()==2&&(bezel?!quads.empty():quads.empty()));
   if(bezel)
   {
    const bool icon=AeloPremiumLayout::icon(width,height);
    const int expected=icon?15:role==Surface::Pressed||role==Surface::Selected?3:2; // hover .8 lights the hover bezel
    const auto safe=AeloPremiumLayout::content(width,height);
    const int cx=width/2,cy=height/2;
    for(const auto&q:quads)
    {
     assert(q.tile==expected);
     assert(q.r.mLeft>=0&&q.r.mRight<=width&&q.r.mBottom>=0&&q.r.mTop<=height);
     // A wide button's label well stays clear of the bezel.
     if(!icon&&width>=72)assert(!(q.r.mLeft<cx&&cx<q.r.mRight&&q.r.mBottom<cy&&cy<q.r.mTop&&
        q.r.mLeft>safe[0]&&q.r.mRight<safe[2]));
    }
   }
   assert(faces[0].box.getWidth()==width&&faces[0].box.getHeight()==height);
   assert(faces[0].radius==AeloPremiumLayout::radius(width,height));
   assert(AeloAppearance::contrast(ink,faces[1].bottom)>=4.5f);
   const bool focus=role==Surface::Selected||role==Surface::UtilitySelected||role==Surface::FieldFocused;
   if(focus)assert(faces[1].box.mLeft==2&&AeloAppearance::contrast(faces[0].bottom,faces[1].bottom)>=3.f);
  }
  auto label=AeloPremiumLayout::content(width,height);assert(label[0]<label[2]&&label[1]<label[3]);
 }
 const int dockInset=AeloPremiumLayout::dockPadding(76,id)+8,dockWidth=460+2*dockInset;
 assert(dockInset<=132&&dockInset<int(std::ceil(76*AeloPremiumLayout::dockEndRatio(id)))+12);
 std::cout<<"LAYOUT "<<id<<' '<<dockWidth<<' '<<dockInset<<'\n';
 for(auto entry:{std::pair{Surface::Button,LLRect(0,32,160,0)},std::pair{Surface::Selected,LLRect(0,32,160,0)},
    std::pair{Surface::Utility,LLRect(0,28,160,0)},std::pair{Surface::Field,LLRect(0,32,240,0)},
    std::pair{Surface::Close,LLRect(0,24,24,0)},std::pair{Surface::Minimize,LLRect(0,24,24,0)},
    std::pair{Surface::Window,LLRect(0,660,1040,0)},std::pair{Surface::TopBar,LLRect(0,56,1540,0)},
    std::pair{Surface::Dock,LLRect(0,76,dockWidth,0)},std::pair{Surface::Button,LLRect(0,44,44,0)},
    std::pair{Surface::Field,LLRect(0,36,724,0)},std::pair{Surface::TopBar,LLRect(0,48,1076,0)},
    std::pair{Surface::TopBar,LLRect(0,48,3800,0)}}){
  quads.clear();faces.clear();assert(guiSurface(entry.first,entry.second,1.f,surface,accent,0.f,true));
  const bool illustrated=entry.first==Surface::TopBar||entry.first==Surface::Window||entry.first==Surface::Dock||
      entry.first==Surface::Button||entry.first==Surface::Selected;
  assert(illustrated?!quads.empty():quads.empty());
  const int role=entry.first==Surface::Button&&entry.second.getWidth()==44?100:
                 entry.first==Surface::Field&&entry.second.getWidth()==724?101:
                 entry.first==Surface::TopBar&&entry.second.getWidth()==1076?102:
                 entry.first==Surface::TopBar&&entry.second.getWidth()==3800?103:int(entry.first);
  for(const auto&q:quads){
   if(entry.first==Surface::TopBar)assert(q.tile==7||q.tile==8||q.tile==9);
   if(entry.first==Surface::Dock)assert(q.tile>=4&&q.tile<=6&&q.r.mBottom>=-1&&q.r.mTop<=77);
   std::cout<<id<<' '<<role<<' '<<q.tile<<' '<<q.r.mLeft<<' '<<q.r.mTop<<' '<<q.r.mRight<<' '<<q.r.mBottom
    <<' '<<q.u0<<' '<<q.v0<<' '<<q.u1<<' '<<q.v1<<' '<<q.alpha<<'\n';
  }
  if(entry.first==Surface::TopBar)assert(faces.size()==1);
  for(const auto& f:faces){std::cout<<"FACE "<<id<<' '<<role<<' '<<f.box.mLeft<<' '<<f.box.mTop<<' '<<f.box.mRight<<' '<<f.box.mBottom<<' '<<f.radius;
   for(float value:f.top.mV)std::cout<<' '<<value;
   for(float value:f.bottom.mV)std::cout<<' '<<value;
   std::cout<<'\n';}
 }
 quads.clear();guiSurface(Surface::Panel,LLRect(0,100,200,0),1.f,surface,accent,0.f,true);assert(quads.empty());
 quads.clear();guiSurface(Surface::Button,LLRect(0,32,160,0),1.f,surface,accent,0.f,false);assert(quads.empty());
 for(int width:{1100,1540,3840}){
  quads.clear();faces.clear();guiSurface(Surface::TopBar,LLRect(0,48,width,0),1.f,surface,accent,0.f,true);
  const auto geometry=AeloPremiumLayout::headerGeometry(id,48);
  assert(faces.size()==1&&faces[0].box.mLeft>=12&&faces[0].box.mRight<=width-12&&faces[0].box.getHeight()>=30);
  assert(geometry.margin>=geometry.top-48+6);
  const auto band=AeloPremiumLayout::topBarBand(id);
  bool leftCorner=false,rightCorner=false;
  for(const auto&q:quads){
   if(q.tile==7){assert(q.r.mTop==geometry.top&&q.r.mBottom==geometry.bottom&&q.r.mLeft>=-6&&q.r.mRight<=width+6);
    assert(std::abs(q.v0-band[0])<.000001f&&std::abs(q.v1-band[1])<.000001f);}
   else{assert((q.tile==8||q.tile==9)&&q.r.mTop<=9&&q.r.mBottom>=-15&&q.r.mLeft>=-4&&q.r.mRight<=width+4);
    leftCorner|=q.tile==8;rightCorner|=q.tile==9;}
  }
  assert(leftCorner&&rightCorner);
 }
}
int main(){
'''
        themes = json.loads((ART/'artwork.json').read_text(encoding='utf-8'))['themes']
        palettes = json.loads((NV/'app_settings/aurexa_theme_manifests.json').read_text(encoding='utf-8'))['themes']
        for theme in themes:
            for index, cell in enumerate(theme['cells']):
                source += f'artwork.tiles[{index}].content=' + '{' + ','.join(map(cpp_float,cell['content'])) + '};'
                source += f'artwork.tiles[{index}].aspect={cpp_float(cell["aspect"])};\n'
            colors_cpp = ['LLColor4('+','.join(map(cpp_float,palettes[theme['id']]['palette'][key]))+')'
                          for key in ('surface','text','accent')]
            source += 'test("'+theme['id']+'",'+','.join(colors_cpp)+');\n'
        source += '}\n'
        with tempfile.TemporaryDirectory(prefix='aelo-gui-paint-') as temp:
            folder = Path(temp)
            path = folder/'gui.cpp'
            path.write_text(source,encoding='utf-8')
            exe = compile_helper(folder,path)
            result = subprocess.run([str(exe)],text=True,capture_output=True,check=True)
        records, layouts, faces = [], {}, []
        for line in result.stdout.splitlines():
            v = line.split()
            if v[0]=='LAYOUT':
                layouts[v[1]]=dict(dockWidth=int(v[2]), dockInset=int(v[3]))
                continue
            if v[0]=='FACE':
                faces.append(dict(id=v[1],role=int(v[2]),rect=list(map(int,v[3:7])),radius=float(v[7]),top=list(map(float,v[8:12])),bottom=list(map(float,v[12:16]))))
                continue
            records.append({'id':v[0],'role':int(v[1]),'tile':int(v[2]),'rect':list(map(int,v[3:7])),
                            'uv':list(map(float,v[7:11])),'alpha':float(v[11])})
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/'native-paint.json').write_text(json.dumps({'method':'Actual C++ GUI painter with recording GL/texture boundary; not viewer runtime','layouts':layouts,'faces':faces,'quads':records},indent=2)+'\n',encoding='utf-8')
        self.assertEqual({r['id'] for r in records},{t['id'] for t in themes})

    def test_new_presenters_and_top_bar_use_the_shared_premium_painter(self):
        topbar = (NV/'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('Surface::TopBar,mBarRect',topbar)
        presenter = (NV/'llfloateraelorplabel.cpp').read_text(encoding='utf-8')
        for name in ('void wash(', 'void outlined(', 'void primary('):
            body = presenter.split(name,1)[1].split('\n}\n',1)[0]
            self.assertIn('AurexaGlass::nativeSurface(',body)
        native = (UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        self.assertIn('motionContext.stationary=!dock',native)
        self.assertIn('guiV2=true',native)
        loader = (NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        self.assertIn('native-premium-gui-v2/',loader)
        self.assertIn('oldName="aurexa/native-premium-v1/',loader)
        self.assertIn('result.cursor=AeloNativePixels::cursors(cursor,id)',loader)


if __name__ == '__main__':
    unittest.main()
