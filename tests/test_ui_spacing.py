"""Aelo layout and themed-artwork overflow regressions (no viewer runtime).

python tests/test_ui_spacing.py /path/to/viewer
"""
from pathlib import Path
import itertools, os, re, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET
REPO=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
sys.argv=sys.argv[:1]
XUI=REPO/'indra/newview/skins/default/xui/en'

class SpacingTests(unittest.TestCase):
    def test_aurexa_header_and_anchor_contract(self):
        windows=list(XUI.glob('floater_aurexa*.xml'))
        self.assertEqual(len(windows),15)
        for path in windows:
            root=ET.parse(path).getroot()
            self.assertEqual(root.get('header_height'),root.get('legacy_header_height'),path.name)
            self.assertEqual(root.get('header_height'),'25')
            if root.get('can_resize')=='false':
                for node in root:
                    if 'top' in node.attrib:self.assertTrue(node.get('follows')=='all' or 'top' in node.get('follows',''),(path.name,node.get('name')))

    def test_fixed_panel_bounds_and_sibling_separation(self):
        # Background panels and decorative icons intentionally sit underneath
        # controls. Collection uses a separate native, responsive layout test.
        for path in XUI.glob('floater_aurexa*.xml'):
            root=ET.parse(path).getroot()
            if root.get('can_resize')=='true':continue
            boxes=[]
            for n in root:
                if n.tag in ('panel','icon') or n.get('visible')=='false':continue
                if not all(key in n.attrib for key in ('left','top','width','height')):continue
                rect=tuple(int(n.get(k)) for k in ('left','top','width','height'))
                x,y,w,h=rect
                self.assertTrue(x>=0 and y>=25 and w>0 and h>0 and x+w<=int(root.get('width')) and y+h<=int(root.get('height')),(path.name,n.get('name'),rect))
                boxes.append((n.get('name'),rect))
            for scale in (.75,1.,1.25,1.5):
                for (a,ra),(b,rb) in itertools.combinations(boxes,2):
                    x,y,w,h=(v*scale for v in ra);xx,yy,ww,hh=(v*scale for v in rb)
                    overlap=min(x+w,xx+ww)>max(x,xx) and min(y+h,yy+hh)>max(y,yy)
                    self.assertFalse(overlap,(path.name,a,b,scale))

    def test_environment_rows_stay_aligned_on_open(self):
        root=ET.parse(XUI/'floater_aurexa_environment.xml').getroot()
        nodes={n.get('name'):n for n in root}
        for kind in ('sky','water','daycycle'):
            controls=[nodes[kind+suffix] for suffix in ('_previous','_preset','_next')]
            self.assertEqual(len({(n.get('top'),n.get('height')) for n in controls}),1)
            self.assertGreaterEqual(int(controls[0].get('top'))-int(nodes[kind+'_label'].get('top'))-int(nodes[kind+'_label'].get('height')),6)
        cpp=(REPO/'indra/newview/llaurexaworkspace.cpp').read_text()
        on_open=cpp.split('void LLFloaterAurexaEnvironment::onOpen',1)[1].split('void LLFloaterAurexaEnvironment::onClose',1)[0]
        self.assertNotRegex(on_open,r'\breshape\s*\(')

    def test_production_button_draw_bounds(self):
        # Execute the real geometry, focus and drawing branches with rendering
        # calls recorded. This catches both the original 32px glyph spill and
        # an incorrect fix that stretches a checkbox across its label hit area.
        source=(REPO/'indra/llui/llbutton.cpp').read_text()
        geometry=source.split('    const bool fit_themed_art =',1)[1].split('    // Highlight if needed',1)[0]
        focus=source.split('    // overlay with keyboard focus border',1)[1].split('    if (use_glow_effect)',1)[0]
        drawing=source.split('    // Draw button image, if available.',1)[1].split('    if (AurexaGlass::kitty()',1)[0]
        border=source.split('void LLButton::drawBorder(',1)[1].split('\nbool LLButton::getToggleState',1)[0]
        prefix=r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using S32=int;using F32=float;
template<class T>T llmin(T a,T b){return std::min(a,b);}
struct LLRect {int l=0,t=0,r=0,b=0;LLRect()=default;LLRect(int a,int c,int d,int e):l(a),t(c),r(d),b(e){}
int getWidth()const{return r-l;}int getHeight()const{return t-b;}
bool operator==(const LLRect&x)const{return l==x.l&&t==x.t&&r==x.r&&b==x.b;}};
struct LLColor4 {static LLColor4 pink1;LLColor4 get()const{return{};}LLColor4 operator%(float)const{return{};}};LLColor4 LLColor4::pink1;
struct LLUIImage {int w,h;std::vector<LLRect>paint,glow,focus;
LLUIImage(int a,int b):w(a),h(b){}int getWidth(){return w;}int getHeight(){return h;}
void draw(LLRect r,LLColor4){paint.push_back(r);}void draw(int x,int y,LLColor4 c){draw({x,y+h,x+w,y},c);}
void drawSolid(LLRect r,LLColor4){glow.push_back(r);}void drawSolid(int x,int y,LLColor4 c){drawSolid({x,y+h,x+w,y},c);}
void drawBorder(LLRect r,LLColor4,int){focus.push_back(r);}void drawBorder(int x,int y,LLColor4 c,int s){drawBorder({x,y+h,x+w,y},c,s);}};
struct GL {void setSceneBlendType(int){}}gGL;
struct Focus {LLColor4 getFocusColor(){return{};}int getFocusFlashWidth(){return 1;}}gFocusMgr;
struct LLRender {enum {BT_ALPHA};};
void gl_rect_2d(int,int,int,int,LLColor4,bool){}
#define LL_DEBUGS() std::cerr
#define LL_ENDL std::endl
struct Button {
LLRect rect{0,16,240,0};bool mScaleImage=false,mDrawFocusBorder=true,mFadeWhenDisabled=false;
float mCurGlowStrength=.2f;LLColor4 mDisabledImageColor;
LLRect getRect(){return rect;}LLRect getLocalRect(){return rect;}bool hasFocus(){return true;}
std::string getName(){return "fixture";}
'''
        code=prefix+'void drawBorder('+border+r'''
void render(LLUIImage* native_image,LLUIImage* imagep){
 LLUIImage*image_glow=imagep;bool enabled=true;float alpha=1;int glow_type=0;LLColor4 surface_color,glow_color;
 const bool fit_themed_art ='''+geometry+focus+drawing+r'''
}
};
int main(){
 for(int texture:{32,64,128}) for(const auto native_size : {LLRect(0,13,13,0),LLRect(0,15,14,0),LLRect(0,14,14,0)}) {
  Button b;LLUIImage native(native_size.getWidth(),native_size.getHeight()),theme(texture,texture);b.render(&native,&theme);
  const LLRect footprint(0,16,native_size.getWidth(),16-native_size.getHeight());
  assert(theme.paint.at(0)==footprint && theme.glow.at(0)==footprint && theme.focus.at(0)==footprint);
 }
 Button b;LLUIImage native(13,13);b.render(&native,&native);
 assert(native.paint.at(0)==LLRect(0,16,13,3));
 Button scaled;scaled.rect={0,32,140,0};scaled.mScaleImage=true;LLUIImage surface(128,128);scaled.render(&native,&surface);
 assert(surface.paint.at(0)==scaled.rect && surface.focus.at(0)==scaled.rect);
}
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'draw.cpp';path.write_text(code);exe=Path(td)/'draw'
            subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Werror',str(path),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

if __name__=='__main__':unittest.main()
