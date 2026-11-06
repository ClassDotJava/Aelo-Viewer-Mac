"""Native workspace policy, assets, contrast and theme-switch regressions.
Usage: python tests/test_workspace_themes.py /path/to/viewer
"""
from pathlib import Path
import json, subprocess, sys, tempfile, unittest, xml.etree.ElementTree as ET
from PIL import Image
REPO=Path(sys.argv[1]).resolve();sys.argv=sys.argv[:1]
UI=REPO/'indra/llui';NV=REPO/'indra/newview'

def run_cpp(source):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'test.cpp';p.write_text(source);exe=Path(t)/'test'
        subprocess.run(['g++','-std=c++17','-I'+str(UI),str(p),'-o',str(exe)],check=True)
        return subprocess.check_output([str(exe)],text=True)
def luminance(rgb):
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))

class WorkspaceTests(unittest.TestCase):
    def test_layout_profiles_keep_all_native_commands(self):
        def commands(p):return [n.get('name') for n in ET.parse(p).iter('command')]
        original=commands(NV/'app_settings/toolbars.xml')
        for style in ['sims','macos']:
            p=NV/f'app_settings/toolbars-aurexa-{style}.xml'
            current=commands(p)
            self.assertCountEqual(current,original)
            self.assertEqual(len(current),len(set(current)))
        self.assertNotEqual((NV/'app_settings/toolbars-aurexa-sims.xml').read_bytes(),
                            (NV/'app_settings/toolbars-aurexa-macos.xml').read_bytes())

    def test_actual_policy_and_compact_home_geometry(self):
        names=run_cpp(r'''
#include "llaurexalayout.h"
#include "llaurexadock.h"
#include <cassert>
#include <iostream>
#include <set>
int main(){
 assert(AurexaLayout::toolbarFile("sims")=="toolbars-aurexa-sims.xml");
 assert(AurexaLayout::toolbarFile("macos")=="toolbars-aurexa-macos.xml");
 for(auto s:{"","kitty","chrome_hearts","../unsafe"}) assert(AurexaLayout::toolbarFile(s)=="toolbars.xml");
 for(int width:{320,800,1280,1920}) for(int height:{300,600,900})
 for(int size:{32,44,52,72}) for(int count:{1,4,8,10}) for(int side=0;side<3;++side){
   auto g=AurexaDock::geometry(size,false,1);
   int pw=side==2?std::min(width,2*g.padding+size*count+g.gap*(count-1)):size+2*g.padding;
   int ph=side==2?size+2*g.padding:std::min(height,2*g.padding+size*count+g.gap*(count-1));
   int x=(width-pw)/2,y=(height-ph)/2;
   auto delta=AurexaLayout::offset("sims",side,width,height,x,y,pw,ph);
   assert(x+delta.x>=0 && x+delta.x+pw<=width);
   assert(y+delta.y>=0 && y+delta.y+ph<=height);
   auto mac=AurexaLayout::offset("macos",side,width,height,x,y,pw,ph);
   assert(mac.x==0 && mac.y==0);
 }
 const auto& deck=AurexaLayout::lifeHome();std::set<std::string> names;
 for(const auto& a:deck){
   assert(a.left>=0 && a.top>=25 && a.left+a.width<=924 && a.top+a.height<=370);
   assert(names.insert(a.name).second);std::cout<<a.name<<"\n";
   for(const auto& b:deck){if(&a==&b)continue;
     assert(a.left+a.width<=b.left || b.left+b.width<=a.left || a.top+a.height<=b.top || b.top+b.height<=a.top);
   }
 }
}
''').splitlines()
        home=ET.parse(NV/'skins/default/xui/en/floater_aurexa_home.xml').getroot()
        originals={x.get('name') for x in home}
        self.assertTrue(set(names)<=originals)
        required={'open_collection','open_outfits','open_ao','open_chat','open_people','open_map','open_theme','open_settings','quick_nearby','quick_sky','quick_graphics','collection_search','search_go','return_world'}
        self.assertTrue(required<=set(names))

    def test_production_switch_keeps_each_layout_and_failed_save(self):
        s=(NV/'lltoolbarview.cpp').read_text()
        method=s[s.index('bool LLToolBarView::switchThemeLayout()'):s.index('void LLToolBarView::saveToolbars() const')]
        run_cpp(r'''
#include "llaurexalayout.h"
#include <string>
#include <map>
#include <cassert>
namespace AurexaGlass {std::string current; std::string decorativeStyle(){return current;}}
struct LLToolBarView {
 bool mToolbarsLoaded=true,can_save=true;
 std::string mAurexaLayoutFile="toolbars.xml",buttons="my custom original";
 std::map<std::string,std::string>disk;
 int loads=0,saves=0;
 bool saveToolbarsTo(const std::string&p){++saves;if(!can_save)return false;disk[p]=buttons;return true;}
 bool loadToolbars(bool){++loads;mAurexaLayoutFile=AurexaLayout::toolbarFile(AurexaGlass::current);
 buttons=disk.count(mAurexaLayoutFile)?disk[mAurexaLayoutFile]:"new default";return true;}
 bool switchThemeLayout();
};
'''+method+r'''
int main(){
 LLToolBarView v;
 AurexaGlass::current="sims";assert(v.switchThemeLayout());
 assert(v.disk["toolbars.xml"]=="my custom original");v.buttons="my life layout";
 AurexaGlass::current="macos";assert(v.switchThemeLayout());v.buttons="my desktop layout";
 AurexaGlass::current="";assert(v.switchThemeLayout());assert(v.buttons=="my custom original");
 AurexaGlass::current="sims";assert(v.switchThemeLayout());assert(v.buttons=="my life layout");
 int count=v.loads;assert(v.switchThemeLayout());assert(v.loads==count);
 v.can_save=false;AurexaGlass::current="macos";assert(!v.switchThemeLayout());
 assert(v.buttons=="my life layout" && v.mAurexaLayoutFile=="toolbars-aurexa-sims.xml");
 v.can_save=true;assert(v.switchThemeLayout());assert(v.buttons=="my desktop layout");
 LLToolBarView login;login.mToolbarsLoaded=false;assert(login.switchThemeLayout());
 assert(login.saves==0 && login.loads==0);
}
''')

    def test_production_dock_preferences_round_trip(self):
        source=(NV/'llaurexatheme.cpp').read_text()
        function=source[source.index('void switchWorkspacePreferences('):source.index('F32 luminance(')]
        run_cpp(r"""
#include "llaurexalayout.h"
#include <map>
#include <string>
#include <cassert>
struct LLSD {
 std::map<std::string,LLSD> m; double value=0;
 using map_const_iterator=std::map<std::string,LLSD>::const_iterator;
 LLSD()=default;LLSD(int v):value(v){} LLSD(bool v):value(v){}
 static LLSD emptyMap(){return {};}
 LLSD&operator[](const std::string&k){return m[k];}
 bool has(const std::string&k)const{return m.count(k);}
 map_const_iterator beginMap()const{return m.begin();}map_const_iterator endMap()const{return m.end();}
};
struct Control {LLSD v;LLSD getValue(){return v;}void setValue(const LLSD&x){v=x;}};
struct Settings {
 std::map<std::string,Control> controls;LLSD profiles;
 LLSD getLLSD(const std::string&){return profiles;}
 void setLLSD(const std::string&,const LLSD&x){profiles=x;}
 Control*getControl(const std::string&k){return controls.count(k)?&controls[k]:nullptr;}
}gSavedSettings;
"""+function+r"""
int main(){
 auto&c=gSavedSettings.controls;
 for(auto n:{"AurexaDockSize","AurexaDockIconScale","AurexaDockAutoHide","AurexaDockMagnify","AurexaDockZoom","AurexaDockHideDelay"})c[n].v=1;
 c["AurexaDockSize"].v=68;c["Unrelated"].v=9;
 switchWorkspacePreferences("","sims");assert(c["AurexaDockSize"].v.value==44);assert(c["AurexaDockAutoHide"].v.value==0);
 c["AurexaDockSize"].v=38;
 switchWorkspacePreferences("sims","macos");assert(c["AurexaDockSize"].v.value==52);assert(c["AurexaDockAutoHide"].v.value==1);
 c["AurexaDockSize"].v=60;
 switchWorkspacePreferences("macos","kitty");assert(c["AurexaDockSize"].v.value==68);assert(c["AurexaDockAutoHide"].v.value==1);
 switchWorkspacePreferences("kitty","sims");assert(c["AurexaDockSize"].v.value==38);
 switchWorkspacePreferences("sims","sims");assert(c["AurexaDockSize"].v.value==38);
 switchWorkspacePreferences("sims","macos");assert(c["AurexaDockSize"].v.value==60);
 assert(c["Unrelated"].v.value==9);
}
""")

    def test_all_native_art_registered_and_light_ink_contrast(self):
        textures=NV/'skins/default/textures'
        mapping={x.get('name'):x for x in ET.parse(textures/'textures.xml').getroot()}
        tokens=json.loads((NV/'app_settings/aurexa_theme.json').read_text())
        s=(UI/'llaurexaglass.h').read_text()
        ink=s[s.index('inline LLColor4 ink('):s.index('inline bool buttonSurface(')]
        out=run_cpp(r'''
#include <algorithm>
#include <iostream>
using S32=int;using F32=float;
template<class T>T llmax(T a,T b){return std::max(a,b);}template<class T>T llmin(T a,T b){return std::min(a,b);}
struct LLView{};struct LLColor4 {float mV[4];LLColor4(float r,float g,float b,float a=1):mV{r,g,b,a}{}};
bool enabled(const LLView*){return true;}bool lightSurface(){return true;}bool kitty(){return false;}bool lofi(){return false;}
'''+ink+r'''
int main(){for(auto c:{LLColor4(1,1,1),LLColor4(.8,.8,.8),LLColor4(1,1,0),LLColor4(0,1,0),LLColor4(0,1,1),LLColor4(.34,.38,.43)}){auto i=ink(c);std::cout<<i.mV[0]<<" "<<i.mV[1]<<" "<<i.mV[2]<<"\n";}}
''')
        inks=[list(map(float,l.split())) for l in out.splitlines()]
        for style,prefix in [('sims','Sims'),('macos','MacOS')]:
            for suffix in ['Surface','Card','Control','Hover','Selected','FocusOutline','DockTile','DockOutline','CheckOn','CheckOff','RadioOn','RadioOff','Emblem']:
                asset=textures/mapping['Aelo'+prefix+suffix].get('file_name')
                with Image.open(asset) as im:
                    self.assertEqual(im.mode,'RGBA');self.assertGreaterEqual(min(im.size),32)
            for key in ['surface_rgba','card_rgba','control_rgba','hover_rgba','dock_rgba']:
                color=tokens[style][key];alpha=color[3]/255
                # Worst case: transparent fill composited over black.
                bg=luminance([v/255*alpha for v in color[:3]])
                for fg in inks:self.assertGreaterEqual((bg+.05)/(luminance(fg)+.05),4.5,(style,key,fg))

if __name__=='__main__':unittest.main()
