from pathlib import Path
import tempfile,subprocess,os
r=Path(__file__).resolve().parents[1]
code=r'''
#include "llaurexatextfx.h"
#include <cassert>
#include <iostream>
int main(){using namespace AurexaTextFX;
for(int k=1;k<=8;++k){auto s=Settings{};s.kind=Kind(k);s.motion=true;s.strength=.9f;
bool outside=false,moving=false;float prior=0;
for(int t=0;t<40;++t){s.time=float(t)*.17f;AuraMesh m;
for(int i=0;i<600;++i)appendAura(m,s,0,16,12,0,.5f,i);
assert(m.count<=MaxAuraVertices && m.particles<=MaxAuraParticles);
for(int j=0;j<m.count;++j){const auto& v=m.vertices[j];assert(std::isfinite(v.x)&&std::isfinite(v.y));assert(v.x>=-6&&v.x<=18&&v.y>=-6&&v.y<=22);assert(v.alpha>=0 && v.alpha<=.5f);outside|=v.y<0||v.y>16;}
if(m.count){moving|=t>0 && prior!=m.vertices[0].y;prior=m.vertices[0].y;}
}
assert(outside&&moving);
for(int mode=0;mode<4;++mode){AuraMesh m;auto cfg=s;float alpha=.5f;
if(mode==0)cfg.motion=false;if(mode==1)cfg.strength=0;if(mode==2)cfg.kind=Kind::None;if(mode==3)alpha=0;
appendAura(m,cfg,0,16,12,0,alpha,0);assert(m.count==0);}
}
std::cout<<"PASS eight aura styles: motion, six-pixel bounds, alpha, fixed capacity, reduced motion and disabled effects\n";
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(code)
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fsanitize=address,undefined','-I'+str(r/'source/indra/llrender'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
s=(r/'source/indra/llrender/llfontgl.cpp').read_text()
assert 'if(AurexaTextFX::active()) AurexaTextFX::appendAura' in s
assert 'bitmap_entry.first == EFontGlyphType::Grayscale' in s
assert 'getImageGL(bitmap_entry.first,bitmap_entry.second)' in s
