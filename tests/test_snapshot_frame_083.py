"""Exercise production capture scopes and matte clears without building the viewer."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]
NEWVIEW=ROOT/'source/indra/newview'


class SnapshotFrame(unittest.TestCase):
 def test_matte_clear_replaces_diagnostic_pink_only_for_isolation(self):
  text=(NEWVIEW/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  a=text.index('bool AeloPhoto::backgroundColor(')
  helper=text[a:text.index('bool AeloPhoto::gradingCutout(',a)]
  display=(NEWVIEW/'llviewerdisplay.cpp').read_text(encoding='utf-8')
  a=display.index('        LLColor4 photo_background;')
  code=display[a:display.index('        gPipeline.mRT->deferredScreen.clear();',a)]
  policy(r'''
#include <cassert>
#include <algorithm>
using F32=float;
bool isolate=false,choosingSubject=false,capturing=false,gUseWireframe=false;int matte=-1;
struct LLColor4{float mV[4];LLColor4():mV{}{}LLColor4(float r,float g,float b,float a):mV{r,g,b,a}{}};
struct LLPipeline{static bool sShadowRender,sReflectionRender,sRenderingHUDs;};
bool LLPipeline::sShadowRender=false,LLPipeline::sReflectionRender=false,LLPipeline::sRenderingHUDs=false;
namespace AeloPhoto{bool isolatingSubjects(){return isolate;}bool mattePass(){return capturing&&matte>=0&&matte<2;}bool backgroundColor(LLColor4&);}
float clearColor[4];void glClearColor(float r,float g,float b,float a){clearColor[0]=r;clearColor[1]=g;clearColor[2]=b;clearColor[3]=a;}
'''+helper+r'''
void displayClear(){
'''+code+r'''
}
void expect(float r,float g,float b,float a){displayClear();assert(clearColor[0]==r&&clearColor[1]==g&&clearColor[2]==b&&clearColor[3]==a);}
int main(){expect(1,0,1,1);gUseWireframe=true;expect(.5f,.5f,.5f,1);isolate=true;expect(0,0,0,0);capturing=true;matte=0;expect(0,0,0,0);matte=1;expect(1,1,1,0);gUseWireframe=false;LLPipeline::sReflectionRender=true;expect(1,0,1,1);LLPipeline::sReflectionRender=false;LLPipeline::sShadowRender=true;expect(1,0,1,1);LLPipeline::sShadowRender=false;choosingSubject=true;expect(1,0,1,1);}
''')

 def test_capture_scope_restores_clip_state_on_failure(self):
  text=(NEWVIEW/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  a=text.index(' struct Guard {',text.index('LLPointer<LLImageRaw> capturePhoto('))
  guard=text[a:text.index(' } guard;',a)+len(' } guard;')]
  policy(r'''
#include <cassert>
#include <algorithm>
#include <stdexcept>
#include <vector>
using GLint=int;using GLfloat=float;using F32=float;
enum{GL_SCISSOR_TEST,GL_STENCIL_TEST,GL_COLOR_CLEAR_VALUE,GL_VIEWPORT};
bool capturing=false,suppressTags=false,alphaGrading=false;int matte=-1;
std::vector<F32> mattePixels[2];
bool flags[]={true,true};float clearColor[]={.7f,.2f,.8f,1.f};int viewport[]={3,4,1920,1080},gGLViewport[]={3,4,1920,1080};
void glGetFloatv(int,float* out){std::copy(clearColor,clearColor+4,out);}void glGetIntegerv(int,int* out){std::copy(viewport,viewport+4,out);}
void glClearColor(float r,float g,float b,float a){clearColor[0]=r;clearColor[1]=g;clearColor[2]=b;clearColor[3]=a;}
void glViewport(int x,int y,int w,int h){viewport[0]=x;viewport[1]=y;viewport[2]=w;viewport[3]=h;}
struct LLGLDisable{int key;bool before;explicit LLGLDisable(int k):key(k),before(flags[k]){flags[k]=false;}~LLGLDisable(){flags[key]=before;}};
struct LLRender{enum{MM_PROJECTION,MM_MODELVIEW,BT_ALPHA};};
struct GL{void flush(){}void matrixMode(int){}void pushMatrix(){}void popMatrix(){}void setSceneBlendType(int){}}gGL;
struct LLGLSLShader{static LLGLSLShader* sCurBoundShaderPtr;void bind(){}}gUIProgram;LLGLSLShader* LLGLSLShader::sCurBoundShaderPtr=nullptr;
void capture(bool fail){
'''+guard+r'''
assert(capturing&&suppressTags&&!flags[0]&&!flags[1]);
glClearColor(1,0,1,1);glViewport(0,0,3840,2160);mattePixels[0].resize(20);matte=1;alphaGrading=true;
if(fail)throw std::runtime_error("fixture abort");
}
void restored(){assert(!capturing&&!suppressTags&&!alphaGrading&&matte==-1&&flags[0]&&flags[1]);assert(clearColor[0]==.7f&&clearColor[1]==.2f&&clearColor[2]==.8f&&clearColor[3]==1.f);assert(viewport[0]==3&&viewport[1]==4&&viewport[2]==1920&&viewport[3]==1080);assert(mattePixels[0].empty());}
int main(){capture(false);restored();try{capture(true);assert(false);}catch(const std::runtime_error&){}restored();}
''')

 def test_final_rgba_keeps_legitimate_pink_and_soft_coverage(self):
  text=(NEWVIEW/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  a=text.index(' for(size_t i=0;i<count;++i){U8* pixel=output->getData()')
  code=text[a:text.index('\n return output;',a)]
  policy(r'''
#include <cassert>
#include <algorithm>
#include <cstddef>
#include <vector>
using U8=unsigned char;template<class T>T llclamp(T v,T lo,T hi){return std::clamp(v,lo,hi);}
struct Image{U8 data[16]={255,0,255,255,255,0,255,255,128,128,128,255,80,80,80,255};U8* getData(){return data;}};
int main(){const size_t count=4;Image image;Image* output=&image;std::vector<float> straight={0,0,0,0,1,0,1,1,.5f,.5f,.5f,.5f,.3f,.3f,.3f,.25f};
'''+code+r'''
assert(image.data[0]==0&&image.data[1]==0&&image.data[2]==0&&image.data[3]==0);
assert(image.data[4]==255&&image.data[5]==0&&image.data[6]==255&&image.data[7]==255);
assert(image.data[11]==128&&image.data[15]==64);
}
''')


if __name__=='__main__':unittest.main()
