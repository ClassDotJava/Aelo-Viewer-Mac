"""Snapshot backdrop and shader-cache regressions without building the viewer."""
from pathlib import Path
import json,tempfile,unittest
from test_roleplay_stickers_083 import policy
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'

class TransparentPhoto(unittest.TestCase):
 def test_cutout_grade_overwrites_target_and_restores_ui_blending(self):
  text=(N/'llaelophotostudio.cpp').read_text(encoding='utf-8');a=text.index('void gradeCutout(');code=text[a:text.index('LLPointer<LLImageRaw> capturePhoto(',a)]
  policy(r'''
#include <cassert>
#include <stdexcept>
#include <algorithm>
using GLfloat=float;
bool alphaGrading=false,fail=false;enum{GL_BLEND,GL_SCISSOR_TEST,GL_STENCIL_TEST,GL_CULL_FACE,GL_COLOR_CLEAR_VALUE,GL_COLOR_BUFFER_BIT};
bool states[]={true,true,true,true};float clearColor[]={1,0,1,1};int initialized=0;
void glGetFloatv(int,float* out){std::copy(clearColor,clearColor+4,out);}
void glClearColor(float r,float g,float b,float a){clearColor[0]=r;clearColor[1]=g;clearColor[2]=b;clearColor[3]=a;}
struct GL{void flush(){}}gGL;
struct LLGLDisable{int key;bool before;explicit LLGLDisable(int k):key(k),before(states[k]){states[k]=false;}~LLGLDisable(){states[key]=before;}};
struct LLRenderTarget{void bindTarget(){}void flush(){}void clear(int){assert(!states[GL_SCISSOR_TEST]&&!states[GL_STENCIL_TEST]);for(float c:clearColor)assert(c==0);++initialized;}};
struct Pipeline{void tonemap(LLRenderTarget*,LLRenderTarget*,bool gamma){assert(gamma&&alphaGrading&&!states[GL_BLEND]&&!states[GL_SCISSOR_TEST]&&!states[GL_STENCIL_TEST]&&!states[GL_CULL_FACE]);assert(initialized>0);if(fail)throw std::runtime_error("fixture");}}gPipeline;
'''+code+r'''
int main(){LLRenderTarget src,dst;gradeCutout(src,dst);assert(!alphaGrading&&states[GL_BLEND]);assert(clearColor[0]==1&&clearColor[1]==0&&clearColor[2]==1&&clearColor[3]==1);for(bool enabled:states)assert(enabled);fail=true;try{gradeCutout(src,dst);assert(false);}catch(const std::runtime_error&){}assert(!alphaGrading);for(bool enabled:states)assert(enabled);fail=false;states[GL_BLEND]=false;gradeCutout(src,dst);assert(!alphaGrading&&!states[GL_BLEND]);}
''')

 def test_transparent_captures_omit_selection_and_debug_overlays(self):
  text=(N/'pipeline.cpp').read_text(encoding='utf-8');a=text.rindex('    if (',0,text.index('        // debug displays'))
  code=text[a:text.index('\n    if (gUseWireframe)',a)]
  policy(r'''
#include <cassert>
#include <vector>
bool gCubeSnapshot=false,gSnapshot=false,matte=false;int highlights=0,debug=0,previews=0,grids=0,placements=0;
namespace AeloPhoto{bool mattePass(){return matte;}}
namespace AurexaLivePreview{void render(){++previews;}}
namespace AurexaTools{void renderGrid(){++grids;}}
namespace AeloSurfacePlacement{void render(){++placements;}}
struct Pipeline{std::vector<int> mHighlightFaces;void renderHighlights(){++highlights;}void renderDebug(){++debug;}void draw(){
'''+code+r'''
}};
int main(){Pipeline p;matte=true;p.draw();assert(highlights==0&&debug==0&&previews==0&&grids==0&&placements==0);matte=false;p.draw();assert(highlights==1&&debug==1&&previews==1&&grids==1&&placements==1);gCubeSnapshot=true;p.draw();assert(highlights==1&&debug==1&&placements==1);gCubeSnapshot=false;gSnapshot=true;p.draw();assert(placements==1);}
''')

 def test_capture_mattes_stay_black_white_and_review_uses_checkerboard(self):
  text=(N/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  a=text.index('void AeloPhoto::renderBackground()');code=text[a:text.index('void AeloPhoto::drawGuides(',a)]
  a=text.index('bool AeloPhoto::backgroundColor(');background=text[a:text.index('bool AeloPhoto::gradingCutout(',a)]
  a=text.index('  LLPanel::draw();const auto r=getLocalRect();');preview=text[a:text.index('  if(auto* image=texture?',a)]
  policy(r'''
#include <cassert>
#include <vector>
#include <string>
#include <algorithm>
using S32=int;using F32=float;
enum {GL_BLEND,GL_CULL_FACE,GL_FALSE,GL_TRUE,GL_LEQUAL};
bool local=false,empty=false,studioActive=true,isolating=true,choosingSubject=false,capturing=false;int matte=-1;
namespace AurexaVisibility{bool active(){return local;}bool empty(){return ::empty;}}
struct LLPipeline{static bool sShadowRender,sReflectionRender,sRenderingHUDs;};bool LLPipeline::sShadowRender=false,LLPipeline::sReflectionRender=false,LLPipeline::sRenderingHUDs=false;
int depthEnabled=-1,vertices=0,rectangles=0;std::vector<float> shades;
struct LLGLDisable{explicit LLGLDisable(int){}};struct LLGLDepthTest{LLGLDepthTest(int a,int,int){depthEnabled=a;}};
struct LLTexUnit{enum{TT_TEXTURE};void unbind(int){}};
struct LLRender{enum{MM_PROJECTION,MM_MODELVIEW,TRIANGLES};};
struct GL{LLTexUnit unit;void flush(){}void matrixMode(int){}void pushMatrix(){}void popMatrix(){}void loadIdentity(){}LLTexUnit* getTexUnit(int){return &unit;}void diffuseColor4fv(const float* color){assert(color[0]==color[1]&&color[1]==color[2]&&color[3]==0);shades.push_back(color[0]);}void begin(int){}void end(){}void vertex3f(float x,float y,float z){assert(x>=-1&&x<=1&&y>=-1&&y<=1&&z==1);++vertices;}}gGL;
struct Program{void bind(){}void unbind(){}}gDebugProgram;
struct LLRect{int getWidth()const{return 40;}int getHeight()const{return 40;}};struct LLColor4{float mV[4];LLColor4():mV{}{}LLColor4(float x,float y,float z,float w):mV{x,y,z,w}{}
 LLColor4 operator*(float scale)const{return {mV[0]*scale,mV[1]*scale,mV[2]*scale,mV[3]};}
 LLColor4 operator+(const LLColor4& b)const{return {mV[0]+b.mV[0],mV[1]+b.mV[1],mV[2]+b.mV[2],mV[3]+b.mV[3]};}};
struct LLUIColorTable{static LLUIColorTable& instance(){static LLUIColorTable colors;return colors;}LLColor4 getColor(const char* name){return std::string(name)=="AurexaText"?LLColor4(.9f,.9f,.9f,1):LLColor4(.1f,.1f,.1f,1);}};
template<class T>T llmin(T a,T b){return std::min(a,b);}std::vector<float> previewShades;
namespace AeloPhoto{bool mattePass(){return capturing&&matte>=0&&matte<2;}bool isolatingSubjects(){return local||(studioActive&&isolating);}bool backgroundColor(LLColor4&);void renderBackground();}
void gl_rect_2d(int left,int top,int right,int bottom,LLColor4 color){assert(right-left==20&&top-bottom==20&&left>=0&&top<=40&&color.mV[3]==1);previewShades.push_back(color.mV[0]);++rectangles;}
struct LLPanel{void draw(){}LLRect getLocalRect(){return {};}};
struct Preview:LLPanel{void draw(){
'''+preview+r'''
 (void)r;
}};
'''+background+code+r'''
void clear(){vertices=0;shades.clear();}
int main(){
 AeloPhoto::renderBackground();assert(vertices==6&&shades.size()==1&&shades[0]==0);
 capturing=true;matte=0;clear();AeloPhoto::renderBackground();assert(vertices==6&&shades[0]==0);
 matte=1;clear();AeloPhoto::renderBackground();assert(vertices==6&&shades[0]==1);
 capturing=false;matte=-1;local=empty=true;clear();AeloPhoto::renderBackground();assert(depthEnabled==GL_FALSE&&shades[0]==0);
 LLPipeline::sReflectionRender=true;clear();AeloPhoto::renderBackground();assert(vertices==0);LLPipeline::sReflectionRender=false;
 choosingSubject=true;AeloPhoto::renderBackground();assert(vertices==0);choosingSubject=false;
 local=studioActive=false;AeloPhoto::renderBackground();assert(vertices==0);
 Preview p;p.draw();assert(rectangles==4&&previewShades[0]!=previewShades[1]&&previewShades[0]==previewShades[3]);
}
''')

 def test_edited_tonemap_invalidates_cached_shader_at_same_version(self):
  header=(N/'llaurexashadercache.h').read_text(encoding='utf-8').replace('#include "llfile.h"','using llifstream=std::ifstream;')
  with tempfile.TemporaryDirectory() as folder:
   prefix=Path(folder).as_posix()+'/class'
   for part in ['1/deferred/aurexaGemF.glsl','3/deferred/softenLightF.glsl','3/deferred/materialF.glsl',
                '1/deferred/shadowUtil.glsl','1/deferred/aoUtil.glsl','1/deferred/blurLightF.glsl','1/deferred/deferredUtil.glsl',
                '3/deferred/pointLightF.glsl','3/deferred/multiPointLightF.glsl','3/deferred/spotLightF.glsl',
                '1/deferred/postDeferredVisualizeBuffers.glsl','1/deferred/postDeferredTonemap.glsl']:
    p=Path(prefix+part);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('original shader')
   policy('#include <fstream>\n#include <sstream>\n#include <cassert>\n'+header+r'''
struct Hash{std::string data;void update(const std::string& s){data+=s;}void update(std::istream& stream){std::ostringstream out;out<<stream.rdbuf();data+=out.str();}};
int main(){std::string prefix='''+json.dumps(prefix)+r''';Hash before,after;assert(AurexaShaderCache::appendFacetSources(before,prefix));
 std::ofstream(prefix+"1/deferred/postDeferredTonemap.glsl")<<"updated alpha edge shader";assert(AurexaShaderCache::appendFacetSources(after,prefix));assert(before.data!=after.data);
}
''')

if __name__=='__main__':unittest.main()
