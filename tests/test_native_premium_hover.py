"""Execute the actual native paint dispatcher with a recording GL boundary."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest
from test_native_premium_resizer import compile_helper,ROOT,PROJECT

STUBS=r'''
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
using S32=int;using F32=float;using F64=double;
template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}
template<class T>T llmin(T a,T b){return std::min(a,b);}
template<class T>T llmax(T a,T b){return std::max(a,b);}
int ll_round(float f){return int(std::lround(f));}
constexpr float F_TWO_PI=6.283185307179586f;
struct LLRect{int mLeft=0,mTop=0,mRight=0,mBottom=0;
 LLRect()=default;LLRect(int l,int t,int r,int b):mLeft(l),mTop(t),mRight(r),mBottom(b){}
 int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}
 int getCenterX()const{return(mLeft+mRight)/2;}int getCenterY()const{return(mTop+mBottom)/2;}
 bool isEmpty()const{return getWidth()<=0||getHeight()<=0;}
 void translate(int x,int y){mLeft+=x;mRight+=x;mTop+=y;mBottom+=y;}
 void stretch(int x){mLeft-=x;mRight+=x;mTop+=x;mBottom-=x;}
};
struct LLColor4{float mV[4];LLColor4(float x=1,float y=1,float z=1,float w=1):mV{x,y,z,w}{}
 LLColor4 operator%(float alpha)const{return{mV[0],mV[1],mV[2],mV[3]*alpha};}static const LLColor4 white,black;};
const LLColor4 LLColor4::white{1,1,1,1},LLColor4::black{0,0,0,1};
namespace LLRender{enum{BF_ONE,BF_ONE_MINUS_SOURCE_ALPHA,BT_ALPHA};}
namespace LLTexUnit{enum{TT_TEXTURE};}
struct Unit{void unbind(int){}}unit;
struct GL{Unit* getTexUnit(int){return &unit;}void color4f(float,float,float,float){}
 void blendFunc(int,int){}void setSceneBlendType(int){}void pushMatrix(){}void popMatrix(){}
 void translatef(float,float,float){}void rotatef(float,float,float,float){}
}gGL;
struct LLFrameTimer{static double getElapsedSeconds(){return 2.;}};
namespace AurexaProfileDraw{void rounded(const LLRect&,float,const LLColor4&,const LLColor4&){} }
namespace AeloNativeOriginals{struct Art{bool integratedDock=true,dockIllustrated=true;};Art art;
 const Art* find(std::string_view){return &art;}}
enum class Surface{Button,Hover,Pressed,Selected,Dock,VerticalDock,Compass,Window,Panel,Chat,Close,Minimize,
 Utility,UtilityHover,UtilityPressed,UtilitySelected,Field,FieldFocused,TopBar};
struct Picture{bool texture=true;};
struct Artwork{std::string id="test";bool texture=true,motion=false,guiV2=false;double readyAt=0.;std::array<Picture,3> originals;}artwork;
bool artworkLoadFailed=false;
bool find(std::string_view){return true;}
struct MotionScope{MotionScope(std::string_view,const LLRect&,double,bool,bool,float){}};
struct Layout{LLRect body,leftWing,rightWing,crest;};
Layout compassLayout(std::string_view,const LLRect& box){return{box,box,box,box};}
const AeloNativeOriginals::Art* compassWarp=nullptr;LLRect compassWarpBox;
struct Paint{int state,width,height;float alpha,light;};
std::vector<Paint> bezels,wells;
void controlBacking(int state,const LLRect& r,const LLColor4& c,float){wells.push_back({state,r.getWidth(),r.getHeight(),c.mV[3],c.mV[0]});}
void border(int state,const LLRect& r,int,float a,const LLColor4& c=LLColor4::white){bezels.push_back({state,r.getWidth(),r.getHeight(),a,c.mV[0]});}
void fitted(int,const LLRect&,float){}void picture(const Picture&,const LLRect&,float){}
void integratedDockPicture(const Picture&,const LLRect&,float){}void widePicture(const Picture&,const LLRect&,float){}
void motif(int,const LLRect&,float,float,std::string_view){}void dockEnds(std::string_view,const LLRect&,float,float,bool){}
void quietControl(Surface,const LLRect&,float,const LLColor4&,const LLColor4&,float,float,bool){}
bool guiSurface(Surface,const LLRect&,float,const LLColor4&,const LLColor4&,float,bool){return true;}
constexpr int windowRimOutset=9;
void border(int state,const LLRect& r,int cap,float a,const LLColor4& c,bool,bool){border(state,r,cap,a,c);}
'''

MAIN=r'''
int main(){
 for(float hover:{0.f,.14f,.16f,.5f,1.f}){
  bezels.clear();wells.clear();
  const auto role=hover>.15f?Surface::Hover:Surface::Button;
  draw("test",role,LLRect(0,40,40,0),1.f,LLColor4(),LLColor4(),hover,true);
  if(bezels.size()!=1||wells.size()!=1||bezels[0].state!=0||wells[0].state!=0)return 10;
  if(std::abs(bezels[0].alpha-1.f)>.001f)return 11;
  std::cout<<hover<<' '<<bezels.size()<<' '<<bezels[0].light<<' '<<wells[0].width<<'\n';
 }
 return 0;
}
'''


class NativePremiumHover(unittest.TestCase):
    def test_hover_uses_one_stable_opaque_bezel_across_the_role_threshold(self):
        header=Path(os.environ.get('AELO_HOVER_TEST_HEADER',ROOT/'source/indra/llui/llaelonativepremium.h'))
        text=header.read_text(encoding='utf-8')
        draw=text.split('inline bool draw(',1)[1].split('inline bool scene(',1)[0]
        code=STUBS+'\ninline bool draw('+draw+MAIN
        with tempfile.TemporaryDirectory(prefix='aelo-hover-test-') as temp:
            folder=Path(temp);source=folder/'hover.cpp';source.write_text(code,encoding='utf-8')
            exe=compile_helper(folder,source)
            result=subprocess.run([str(exe)],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        records=[list(map(float,line.split())) for line in result.stdout.splitlines()]
        self.assertEqual(len(records),5)
        self.assertTrue(all(r[1]==1 for r in records))
        self.assertEqual(len({r[3] for r in records}),1)
        self.assertTrue(all(a[2]<b[2] for a,b in zip(records,records[1:])))
        (PROJECT/'native-hover-regression.json').write_text(json.dumps(dict(
            method='actual C++ paint dispatcher; recording GL/texture boundary, no viewer build',
            samples=records),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':unittest.main()
