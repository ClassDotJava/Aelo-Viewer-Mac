"""Regression for depth accumulation in the actual HUD outline/foreground block.
The font stub models LLFontGL's documented MODELVIEW translation, not rasterization.
Run: python tests/test_hud_depth.py [source-root] [optional-old-source-file]
"""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
def block(source):
 start=source.index('    const F32 edge = llclamp(F32(outline_width), 0.f, 2.f);')
 return source[start:source.index('    LLUI::popMatrix();',start)]
harness=r'''
#include <algorithm>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
using F32=float; using S32=int;
struct LLColor4 {F32 mV[4];};
struct LLVector2 {F32 mV[2];LLVector2(F32 x,F32 y):mV{x,y}{}};
template<class T>T llclamp(T v,T a,T b){return std::clamp(v,a,b);}
struct GL {
 F32 z=0; std::vector<F32> stack;
 void pushMatrix(){stack.push_back(z);}
 void popMatrix(){z=stack.back();stack.pop_back();}
} gGL;
struct Pass {F32 z;LLColor4 color;bool foreground;};
std::vector<Pass> passes;
struct LLFontGL {
 enum ShadowType {NO_SHADOW,DROP_SHADOW_SOFT};enum {LEFT,BASELINE};
 static F32 sCurDepth;
 void render(const std::wstring&,int,F32,F32,LLColor4 color,int,int,int,ShadowType,int,int,F32*,bool,bool use_color) const {
  // Actual LLFontGL::render does this MODELVIEW translation, but its push/pop
  // only saves UI offset/scale. The caller must isolate successive font passes.
  gGL.z+=sCurDepth;
  passes.push_back({gGL.z,color,use_color});
 }
};F32 LLFontGL::sCurDepth=0;
void draw(F32 outline_width, F32 opacity) {
 const LLFontGL font; const std::wstring wstr=L"Avatar chat and name";
 const int style=0;F32 right_x=0;
 LLColor4 outline{{0,0,0,opacity}},color{{.94f,.97f,1.f,opacity}};
'''
checks=r'''
}
int main(){
 int tested=0;
 for(F32 depth:{-.9999f,-.99f,-.8f,-.2f,0.f,.2f,.8f,.99f})
 for(F32 width:{1.f,0.f,2.f})
 for(F32 alpha:{.1f,.5f,1.f}) {
  passes.clear();gGL.z=0;gGL.stack.clear();LLFontGL::sCurDepth=depth;
  draw(width,alpha);
  if(passes.size()!=(width>0?5u:1u)) return 2;
  const auto& fg=passes.back();
  if(std::abs(fg.z)>1.f || std::abs(fg.z-depth)>1e-6f) {
   std::cerr<<"Foreground clipped/displaced: depth="<<fg.z<<", expected="<<depth<<"\n";return 3;
  }
  for(const auto& p:passes) if(std::abs(p.z-depth)>1e-6f || p.color.mV[3]!=alpha) return 4;
  if(!fg.foreground || fg.color.mV[0]!=.94f || !gGL.stack.empty() || gGL.z!=0) return 5;
  ++tested;
 }
 std::cout<<"PASS "<<tested<<" outline/depth/fade combinations: foreground and outlines share depth; caller matrix restored.\n";
}
'''
with tempfile.TemporaryDirectory() as td:
 for index,path in enumerate([root/'indra/newview/llhudrender.cpp',*map(Path,sys.argv[2:])]):
  cpp=Path(td)/f'hud{index}.cpp';exe=Path(td)/f'hud{index}';cpp.write_text(harness+block(path.read_text())+checks)
  subprocess.run(['g++','-std=c++17',str(cpp),'-o',str(exe)],check=True)
  result=subprocess.run([str(exe)],capture_output=True,text=True)
  if index==0:
   print(result.stdout,end='');assert result.returncode==0,result.stderr
  else:
   assert result.returncode==3,('Expected old foreground clipping',result.returncode,result.stderr)
   print('CONFIRMED pre-fix failure:',result.stderr.strip())
