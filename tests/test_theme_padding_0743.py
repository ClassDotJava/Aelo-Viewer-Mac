"""Regression: provider padding must survive tile sampling and async load updates.
Compiles production headers against an API recorder, not a native viewer build.
"""
import shutil, subprocess, tempfile, unittest
from pathlib import Path
from generate_premium_073 import STUB, R

class ThemePadding(unittest.TestCase):
 def test_padding_async_and_macos_motion(self):
  stub=STUB[:STUB.index('inline void gl_draw_scaled_image')]+r'''
#include <map>
inline LLRectf sampled;inline int draws=0;
inline void gl_draw_scaled_image(S32,S32,S32,S32,LLUIImage*,const LLColor4&,const LLRectf& uv){sampled=uv;++draws;}
struct LLUI{static LLUIImagePtr getUIImage(const std::string& n){static std::map<std::string,LLUIImagePtr> images;auto& p=images[n];if(!p)p=std::make_shared<LLUIImage>(n);return p;}};
'''
  main=r'''
#include "llaurexapremium.h"
#include <cassert>
#include <sstream>
void eq(float a,float b){assert(std::abs(a-b)<.00001f);}
int main(){
 for(const std::string s:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse"}){
  auto image=LLUI::getUIImage("AurexaAtelier74_"+s+"_Frame_0");
  for(auto content:{LLRectf(0,1,1,0),LLRectf(0,1254.f/2048.f,1254.f/2048.f,0),LLRectf(.1f,.8f,.7f,.2f)}){
   image->clip=content; // Simulate the provider updating after asynchronous loading.
   for(const std::string part:{"Frame","Tile","Button","Cradle"}){
    int n=part=="Frame"?25:part=="Tile"?1:part=="Button"?3:5;
    for(int i=0;i<n;++i){auto tile=AurexaAtelier::clip(s,part,i);
     AurexaAtelier::piece(s,part,i,LLRect(10,80,90,20),1.f);
     eq(sampled.mLeft,content.mLeft+tile.mLeft*(content.mRight-content.mLeft));
     eq(sampled.mTop,content.mBottom+tile.mTop*(content.mTop-content.mBottom));
     eq(sampled.mRight,content.mLeft+tile.mRight*(content.mRight-content.mLeft));
     eq(sampled.mBottom,content.mBottom+tile.mBottom*(content.mTop-content.mBottom));
     eq(image->clip.mLeft,content.mLeft);eq(image->clip.mTop,content.mTop);
     eq(image->clip.mRight,content.mRight);eq(image->clip.mBottom,content.mBottom);
    }
   }
  }
 }
 int before=draws;std::ostringstream a,b;auto* save=std::cout.rdbuf(a.rdbuf());
 auto scene=[](float t){LLRect box(0,100,200,0);AurexaPremium::panel("macos",box,1.f);AurexaPremium::buttonSurface("macos",box,1.f,false,false,0.f,true);AurexaPremium::frame("macos",box,t,true,1.f);AurexaPremium::dockAccent("macos",box,t,true,true,1.f);AurexaAtelier::draw("macos","Cradle",box,1.f);};
 scene(0);std::cout.rdbuf(b.rdbuf());scene(9.5f);std::cout.rdbuf(save);
 assert(!a.str().empty());assert(a.str()==b.str());assert(draws==before);
 std::ostringstream c;std::cout.rdbuf(c.rdbuf());AurexaPremium::buttonSurface("macos",LLRect(0,100,200,0),1.f,true,false,1.f,true);std::cout.rdbuf(save);assert(!c.str().empty());
}
'''
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'stub.h').write_text(stub)
   for name in ['llui.h','lluiimage.h','llrender2dutils.h']:(p/name).write_text('#include "stub.h"\n')
   for name in ['llaurexaatelier.h','llaurexapremium.h','llaurexamacos.h','llaelocoastal.h','llaelomoonveil.h','llaurexarpstyle.h']:shutil.copyfile(R/'source/indra/llui'/name,p/name)
   (p/'test.cpp').write_text(main)
   subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+d,str(p/'test.cpp'),'-o',str(p/'test')],check=True)
   subprocess.run([str(p/'test')],check=True)
if __name__=='__main__':unittest.main()
