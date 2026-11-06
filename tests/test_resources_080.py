"""Execute production theme name resolver and check registered, packaged textures."""
from pathlib import Path
import subprocess,tempfile,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[1]/'source'
s=(R/'indra/llui/llaurexaglass.h').read_text()
logic=s[s.index('inline std::string premiumStyle()'):s.index('inline bool enabled(')]
button=s[s.index('inline bool buttonSurface('):s.rindex('\n}\n#endif')]
pre=r"""
#include <string>
#include <map>
#include <cmath>
#include <iostream>
#include <cassert>
std::map<std::string,std::string> strings;
std::map<std::string,bool> booleans;
template<class T>struct LLUICachedControl;
template<>struct LLUICachedControl<std::string>{std::string key,fallback;LLUICachedControl(const char* k,const char* v):key(k),fallback(v){} operator std::string()const{auto it=strings.find(key);return it==strings.end()?fallback:it->second;}};
template<>struct LLUICachedControl<bool>{std::string key;bool fallback;LLUICachedControl(const char* k,bool v):key(k),fallback(v){} operator bool()const{auto it=booleans.find(key);return it==booleans.end()?fallback:it->second;}};
using LLUIImagePtr=std::string;
struct LLUI{static std::string getUIImage(const std::string& n){return n;}};
struct LLView{const LLView* getParent()const{return nullptr;}std::string getName()const{return "";}};
struct LLFrameTimer{static double getElapsedSeconds(){return 0.;}};
namespace AurexaAtelier{bool supported(const std::string&){return false;}}
"""
main=r"""
int main(){
 assert(buttonSurface("AurexaChromeNeutral"));assert(buttonSurface("AurexaGlassSelected"));
 assert(!buttonSurface("AurexaTransparent"));assert(!buttonSurface("AurexaThemeCard_lofi"));
 assert(!buttonSurface("AurexaSlotSelected"));assert(!buttonSurface("AurexaSlotHover"));
 for(const char* theme:{"dashboard","white_matte","modern","glass","kitty","kuromi","y2k","chrome_hearts","sims","macos","lofi","windows11","pupcore","cutecore","crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse"}){
  std::string t=theme;bool premium=t=="crimson_court"||t=="gothic_eclipse"||t=="lofi_afterhours"||t=="sakura_daydream"||t=="velvet_senpai"||t=="static_hearts"||t=="seaside_reverie"||t=="mecha_pulse";
  strings["AurexaActivePremiumTheme"]=premium?t:"";
  strings["AurexaDecorativeTheme"]=premium||t=="dashboard"||t=="white_matte"||t=="modern"||t=="glass"?"":t;
  booleans["AurexaDashboardTheme"]=t=="dashboard"||t=="white_matte";booleans["AurexaWhiteMatte"]=t=="white_matte";booleans["AurexaGlassTheme"]=t=="glass";
  for(const char* part:{"Control","Hover","Selected","Surface","Card","Backdrop"})std::cout<<loginImage(part)<<"\n";
  if(t!="glass")for(const char* part:{"Control","Hover","Selected","Surface","Card"})std::cout<<themedImage(part)<<"\n";
  if(decorative())for(const char* part:{"CheckOn","CheckOff","RadioOn","RadioOff","DockOutline","FocusOutline"})std::cout<<themedImage(part)<<"\n";
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(pre+logic+button+main)
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 names=subprocess.check_output([str(p/'test')],text=True).splitlines()
 registry={x.get('name'):x.get('file_name') for x in E.parse(R/'indra/newview/skins/default/textures/textures.xml').getroot()}
 for name in names:
  assert name in registry,('Missing ID',name)
  assert (R/'indra/newview/skins/default/textures'/registry[name]).is_file(),('Missing artwork',name,registry[name])
 print('PASS:',len(names),'resolved texture requests across all 22 themes; files present.')
