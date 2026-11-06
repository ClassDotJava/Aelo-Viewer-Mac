"""Compile the actual profile geometry helper against minimal render stubs."""
from pathlib import Path
import tempfile,subprocess,sys
source=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)
 (p/'llrender.h').write_text('''#pragma once
#include <algorithm>
#include <vector>
#include <utility>
using F32=float; using S32=int;
template<class T>T llmin(T a,T b){return std::min(a,b);}
template<class T>struct Rect {T mLeft,mTop,mRight,mBottom;Rect(T a,T b,T c,T d):mLeft(a),mTop(b),mRight(c),mBottom(d){}T getWidth()const{return mRight-mLeft;}T getHeight()const{return mTop-mBottom;}};
using LLRect=Rect<int>;using LLRectf=Rect<float>;
struct LLColor4 {float mV[4];};struct LLTexture{};
struct LLTexUnit{enum{TT_TEXTURE};void bind(LLTexture*){}void unbind(int){}};
struct LLRender{enum{TRIANGLE_FAN};};
struct GL{std::vector<std::pair<float,float>> vertices,uvs;LLTexUnit tex;LLTexUnit* getTexUnit(int){return &tex;}void color4fv(const float*){}void color4f(float,float,float,float){}void texCoord2f(float x,float y){uvs.emplace_back(x,y);}void vertex2f(float x,float y){vertices.emplace_back(x,y);}void begin(int){}void end(){}};inline GL gGL;
''')
 for f in ['llrect.h','v4color.h']:(p/f).write_text('#include "llrender.h"\n')
 (p/'test.cpp').write_text('''#include "llaurexaprofiledraw.h"
#include <cassert>
int main(){
 LLTexture texture;LLColor4 tint{{1,1,1,1}};
 for(int size:{16,32,128,256})for(int frame=0;frame<16;++frame){
  LLRect rect(10,20+size,10+size,20);
  float x=float(frame%4)*.25f,y=1.f-float(frame/4)*.25f;
  LLRectf clip(x,y,x+.25f,y-.25f);
  gGL.vertices.clear();gGL.uvs.clear();
  AurexaProfileDraw::rounded(rect,0.f,tint,tint,&texture,clip);
  assert(!gGL.vertices.empty());
  for(auto v:gGL.vertices){assert(v.first>=10 && v.first<=10+size);assert(v.second>=20 && v.second<=20+size);}
  for(auto uv:gGL.uvs){assert(uv.first>=clip.mLeft && uv.first<=clip.mRight);assert(uv.second>=clip.mBottom && uv.second<=clip.mTop);}
 }

 auto c=AurexaProfileDraw::clippedCover(LLRectf(0,1,.75f,0),768,256,768,256);
 assert(c.mLeft==0 && c.mRight==.75f && c.mTop==1 && c.mBottom==0);
 c=AurexaProfileDraw::clippedCover(LLRectf(.125f,.875f,.875f,.125f),768,256,512,256);
 assert(std::abs(c.mLeft-.25f)<.0001f && std::abs(c.mRight-.75f)<.0001f);
 c=AurexaProfileDraw::clippedCover(LLRectf(0,1,.75f,0),768,256,1000,170);
 assert(c.mRight<=.75f && c.mBottom>0 && c.mTop<1);
}
''')
 subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(p),'-I'+str(source/'indra/newview'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS actual upload renderer: all 16 atlas cells, 16/32/128/256 px borders remain within bounds; crop tests pass.')
