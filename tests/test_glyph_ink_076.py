"""Compile the actual font foreground emitter with GL-free stand-ins; check bounds/alpha.
Run: python3 tests/test_glyph_ink_076.py (no GPU needed). Not a native viewer build.
"""
from pathlib import Path
import subprocess,tempfile,shutil
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'source/indra/llrender/llfontgl.cpp').read_text()
methods=source[source.index('void LLFontGL::renderTriangle('):]
# These are the final two methods in the pinned upstream.
assert methods.rstrip().endswith('}')
stubs=r'''
#include "llaurexatextfx.h"
#include <cassert>
#include <cstdint>
#include <iostream>
using S32=int;using F32=float;using U8=uint8_t;
constexpr int VALPHA=3,BOLD_OFFSET=1;constexpr float DROP_SHADOW_SOFT_STRENGTH=.3f;
struct LLColor4{float mV[4];LLColor4(float a,float b,float c,float d):mV{a,b,c,d}{}};
struct LLColor4U{U8 mV[4]={};LLColor4U()=default;LLColor4U(const LLColor4& c){for(int i=0;i<4;++i)mV[i]=U8(std::round(c.mV[i]*255.f));}};
struct LLVector4a{float x,y,z;void set(float a,float b,float c){x=a;y=b;z=c;}};
struct LLVector2{float x,y;void set(float a,float b){x=a;y=b;}};
struct LLRectf{float mLeft,mTop,mRight,mBottom;LLRectf(float a,float b,float c,float d):mLeft(a),mTop(b),mRight(c),mBottom(d){}
float getWidth()const{return mRight-mLeft;}float getHeight()const{return mTop-mBottom;}void translate(float x,float y){mLeft+=x;mRight+=x;mTop+=y;mBottom+=y;}};
struct Face{float getAscenderHeight()const{return 12.f;}};
class LLFontGL{public:enum ShadowType{NO_SHADOW,DROP_SHADOW,DROP_SHADOW_SOFT};enum{NORMAL=0,BOLD=1,ITALIC=2};
static LLColor4U sShadowColor;Face face;const Face* mFontFreetype=&face;
void renderTriangle(LLVector4a*,LLVector2*,LLColor4U*,const LLRectf&,const LLRectf&,const LLColor4U&,F32)const;
void drawGlyph(S32&,LLVector4a*,LLVector2*,LLColor4U*,const LLRectf&,const LLRectf&,const LLColor4U&,U8,ShadowType,F32)const;};
LLColor4U LLFontGL::sShadowColor(LLColor4(0.f,0.f,0.f,1.f));
'''
main=r'''
float lin(float c){return c<=.04045f?c/12.92f:std::pow((c+.055f)/1.055f,2.4f);}
float lum(AurexaTextFX::RGB c){return .2126f*lin(c[0])+.7152f*lin(c[1])+.0722f*lin(c[2]);}
int main(){using namespace AurexaTextFX;
const char* names[]={"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse"};
RGB backgrounds[]={{.22f,.13f,.16f},{.16f,.15f,.20f},{.21f,.18f,.16f},{.97f,.83f,.90f},{.23f,.16f,.22f},{.16f,.19f,.16f},{.76f,.91f,.94f},{.12f,.19f,.22f}};
LLFontGL font;LLVector4a v[256*6];LLVector2 uv[256*6];LLColor4U c[256*6];
assert(!active());
for(int k=0;k<8;++k){bool dark=k!=3&&k!=6;auto cfg=make(names[k],.4f,1.f,true,dark);bool moving=false;
for(int t=0;t<30;++t)for(int x=0;x<60;++x)for(int y=0;y<20;++y){cfg.time=float(t)*.1f;auto rgb=ink(cfg,float(x),float(y));for(float channel:rgb)assert(channel>=0.f&&channel<=1.f);
float a=lum(rgb),b=lum(backgrounds[k]);float contrast=(std::max(a,b)+.05f)/(std::min(a,b)+.05f);assert(contrast>=4.5f);
auto later=cfg;later.time+=1.f;moving|=rgb!=ink(later,float(x),float(y));
}
assert(moving);cfg.motion=false;auto static_a=ink(cfg,3.f,8.f);cfg.time+=9.f;assert(static_a==ink(cfg,3.f,8.f));
for(bool motion:{false,true})for(int bold:{0,1})for(int shadow:{0,1,2}){cfg.motion=motion;Scope scope(cfg);GlyphScope glyph(true);assert(active());int count=0;
font.drawGlyph(count,v,uv,c,LLRectf(0,16,12,0),LLRectf(.2f,.4f,.3f,.2f),LLColor4U(LLColor4(.9f,.9f,.9f,.5f)),U8(bold),LLFontGL::ShadowType(shadow),1.f);
assert(count<=MaxQuadsPerGlyph+5);for(int j=0;j<count*6;++j){assert(uv[j].x>=.1999f&&uv[j].x<=.3001f);assert(uv[j].y>=.1999f&&uv[j].y<=.4001f);assert(c[j].mV[3]<=128);}
if(shadow&& !bold){assert(c[0].mV[0]==0&&c[0].mV[1]==0&&c[0].mV[2]==0);}assert(c[(count-1)*6].mV[3]==128);
{GlyphScope selection(false);assert(!active());}assert(active());
}
assert(!active());}
std::cout<<"PASS eight styles: animation, static reduced motion, >=4.5:1 palette contrast, nested scopes, glyph UV bounds, foreground alpha and untouched shadows\n";
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(stubs+methods+main)
 compiler=shutil.which('clang++') or shutil.which('g++');assert compiler
 subprocess.run([compiler,'-std=c++17','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-fsanitize=address,undefined','-I'+str(ROOT/'source/indra/llrender'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
# Cache invalidation and scope wiring: links, selections and emoji retain normal handling.
text=(ROOT/'source/indra/llui/lltextbase.cpp').read_text()
assert 'useFontBuffers() && !AurexaTextFX::active()' in text
assert 'GlyphScope selected_ink(false)' in text and '!mStyle->isLink()' in text
assert 'bitmap_entry.first == EFontGlyphType::Grayscale' in source
for name in ('llchathistory.cpp','llaurexaconversation.cpp','llhudnametag.cpp'):
 assert 'AurexaShop::chatGlyphEffect(' in (ROOT/'source/indra/newview'/name).read_text()
print('PASS UI integration/cache guards; native viewer/GPU testing still required.')
