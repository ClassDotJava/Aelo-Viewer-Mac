"""Check production white-matte ink against its actual surface tokens."""
from pathlib import Path
import json, subprocess, sys, tempfile, xml.etree.ElementTree as E

repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
tokens=json.loads((repo/'indra/newview/app_settings/aurexa_theme.json').read_text())['white_matte']
s=(repo/'indra/llui/llaurexaglass.h').read_text()
ink=s[s.index('inline LLColor4 ink('):s.index('inline bool buttonSurface(')]
pre=r'''
#include <algorithm>
#include <iostream>
#include <cassert>
using S32=int;using F32=float;
template<class T>T llmax(T a,T b){return std::max(a,b);}
template<class T>T llmin(T a,T b){return std::min(a,b);}
struct LLView{};
struct LLColor4{float mV[4];LLColor4(float r,float g,float b,float a=1):mV{r,g,b,a}{}};
bool enabled(const LLView*){return true;}bool lightSurface(){return true;}bool kitty(){return false;}
'''
post=r'''
int main(){
 for(auto c:{LLColor4(1,1,1),LLColor4(0,0,0),LLColor4(.8f,.8f,.8f),LLColor4(1,1,0),LLColor4(0,1,0),LLColor4(0,1,1),LLColor4(1,.4f,.8f),LLColor4(.4f,.4f,.4f)}){
   auto v=ink(c);std::cout<<v.mV[0]<<" "<<v.mV[1]<<" "<<v.mV[2]<<"\n";
 }
 assert(ink(LLColor4(1,1,1,.3f)).mV[3]==.3f);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'white.cpp';p.write_text(pre+ink+post);exe=Path(d)/'white'
    subprocess.run(['g++','-std=c++17','-Werror=float-conversion',str(p),'-o',str(exe)],check=True)
    inks=[list(map(float,l.split())) for l in subprocess.check_output([str(exe)],text=True).splitlines()]
def lum(c):
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c[:3]]
    return sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))
for key in ('text_rgba','muted_rgba'):
    inks.append([v/255 for v in tokens[key][:3]])
for key in ('surface_rgba','card_rgba','control_rgba','hover_rgba'):
    bg=lum([v/255 for v in tokens[key][:3]])
    for ink_color in inks:
        ratio=(bg+.05)/(lum(ink_color)+.05)
        assert ratio>=4.5,(key,ink_color,ratio)
textures=E.parse(repo/'indra/newview/skins/default/textures/textures.xml').getroot()
names={n.get('name'):n for n in textures}
for suffix in ('Surface','Card','Control','Hover','Selected'):
    t=names['AurexaWhiteMatte'+suffix]
    assert (repo/'indra/newview/skins/default/textures'/t.get('file_name')).is_file()
print('PASS White Matte normal text and sampled semantic ink meet 4.5:1 on all surface tokens; disabled alpha and assets preserved.')
