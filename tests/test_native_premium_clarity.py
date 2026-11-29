"""Run native control paint/color policies without building or launching the viewer."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

from test_native_premium_hover import STUBS
from test_native_premium_resizer import ROOT, compile_helper

UI = ROOT / 'source/indra/llui'
OUTPUT = ROOT / 'build-work/premium-clarity'


class PremiumClarity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native = (UI / 'llaelonativepremium.h').read_text(encoding='utf-8')
        appearance = (UI / 'llaeloappearance.h').read_text(encoding='utf-8')
        components = (UI / 'llaurexacomponents.h').read_text(encoding='utf-8')
        mix = 'inline LLColor4 mix(' + components.split('inline LLColor4 mix(', 1)[1].split('struct EdgePoint', 1)[0]
        colors = 'inline F32 luminance(' + appearance.split('inline F32 luminance(', 1)[1].split('inline bool scheduledDark', 1)[0]
        helpers = 'struct ControlFinish' + native.split('struct ControlFinish', 1)[1].split('enum class Motion', 1)[0]
        draw = 'inline bool draw(' + native.split('inline bool draw(', 1)[1].split('inline bool scene(', 1)[0]
        stubs = STUBS.replace('void quietControl(Surface,const LLRect&,float,const LLColor4&,const LLColor4&,float,float,bool){}', '')
        stubs = stubs.replace('namespace AurexaProfileDraw{void rounded(const LLRect&,float,const LLColor4&,const LLColor4&){} }', r'''
struct Face { LLRect box; LLColor4 top,bottom; };
std::vector<Face> faces;
namespace AurexaProfileDraw { void rounded(const LLRect& r,float,const LLColor4& t,const LLColor4& b){faces.push_back({r,t,b});} }
''')
        old_border = 'void border(int state,const LLRect& r,int,float a,const LLColor4& c=LLColor4::white){bezels.push_back({state,r.getWidth(),r.getHeight(),a,c.r});}'
        # The hover harness uses mV like LLColor4. Keep this replacement explicit
        # so an accidental mock mismatch cannot silently skip the paint checks.
        old_border = old_border.replace('c.r', 'c.mV[0]')
        stubs = stubs.replace(old_border, r'''
int trimCap=0;bool quietTrim=false;
void border(int state,const LLRect& r,int cap,float a,const LLColor4& c=LLColor4::white,bool quiet=false){
 bezels.push_back({state,r.getWidth(),r.getHeight(),a,c.mV[0]});trimCap=cap;quietTrim=quiet;
}
''')
        cls.assert_stub_replaced = 'int trimCap=0' in stubs
        if not cls.assert_stub_replaced:
            raise AssertionError('Recording boundary no longer matches hover harness')
        roster = json.loads((ROOT / 'design/native-premium-2026/roster.json').read_text())['themes']
        manifests = json.loads((ROOT / 'source/indra/newview/app_settings/aurexa_theme_manifests.json').read_text())['themes']
        cls.themes = [{**t, 'palette': manifests[t['id']]['palette']} for t in roster]
        cases = []
        for theme in cls.themes:
            colors_cpp = [f'LLColor4({",".join(str(float(v))+"f" for v in theme["palette"][key])})'
                          for key in ('surface', 'text', 'accent')]
            cases.append('test("' + theme['id'] + '",' + ','.join(colors_cpp) + ');')
        main = r'''
void clear(){faces.clear();bezels.clear();wells.clear();trimCap=0;quietTrim=false;}
void color(const LLColor4& c){for(int i=0;i<4;++i)std::cout<<' '<<c.mV[i];}
void test(const char* id,LLColor4 surface,LLColor4 ink,LLColor4 accent){
 AeloAppearance::tokens.ink=ink;artwork.id=id;
 const std::array roles{Surface::Utility,Surface::UtilityHover,Surface::UtilityPressed,Surface::UtilitySelected,Surface::Field,Surface::FieldFocused};
 int index=0;
 for(auto role:roles){
  for(float hover:{0.f,.14f,.16f,.5f,1.f}){
   auto finish=controlFinish(role,surface,ink,accent,hover);
   std::cout<<id<<' '<<index<<' '<<hover<<' '<<AeloAppearance::contrast(ink,finish.face)<<' '
     <<AeloAppearance::contrast(ink,finish.top)<<' '<<AeloAppearance::contrast(finish.edge,finish.face);
   color(finish.face);color(finish.edge);color(finish.top);std::cout<<' '<<finish.trim<<' '<<finish.inset<<'\n';
   clear();draw(id,role,LLRect(0,28,180,0),.7f,surface,accent,hover,true);
   if(faces.size()!=2||!wells.empty())throw 10;
   for(const auto& face:faces)if(std::abs(face.top.mV[3]-.7f)>.001f||std::abs(face.bottom.mV[3]-.7f)>.001f)throw 11;
   if(index>=4){if(!bezels.empty())throw 12;}
   else if(bezels.size()!=1||!quietTrim||trimCap>5||trimCap<3)throw 13;
  }
  ++index;
 }
 // Loading must never reveal a retired full bezel or lose the readable well.
 artwork.texture=false;clear();draw(id,Surface::Utility,LLRect(0,28,180,0),1.f,surface,accent);
 if(faces.size()!=2||!bezels.empty()||!wells.empty())throw 14;
 artwork.texture=true;
 // Reading panels have a single quiet, opaque well at every size.
 for(int height:{24,96,97,400}){
  clear();surface.mV[3]=.2f;draw(id,Surface::Panel,LLRect(0,height,400,0),.8f,surface,accent);
  if(faces.size()!=1||!bezels.empty()||!wells.empty()||std::abs(faces[0].top.mV[3]-.8f)>.001f)throw 15;
 }
}
int main(){try{__CASES__}catch(int code){return code;}return 0;}
'''.replace('__CASES__', ''.join(cases))
        code = stubs + '\nnamespace AurexaProfileDraw{\n' + mix + '}\n'
        code += 'namespace AeloAppearance{struct Tokens{LLColor4 ink;};inline Tokens tokens;\n' + colors + '}\n'
        code += helpers + draw + main
        with tempfile.TemporaryDirectory(prefix='aelo-clarity-') as temp:
            folder = Path(temp)
            source = folder / 'clarity.cpp'
            source.write_text(code, encoding='utf-8')
            exe = compile_helper(folder, source)
            result = subprocess.run([str(exe)], capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(f'Native paint regression {result.returncode}: {result.stdout[-1200:]} {result.stderr}')
        cls.rows = []
        for line in result.stdout.splitlines():
            values = line.split()
            cls.rows.append(dict(theme=values[0], role=int(values[1]), hover=float(values[2]),
                                 contrast=float(values[3]), topContrast=float(values[4]), edgeContrast=float(values[5]),
                                 face=list(map(float, values[6:10])), edge=list(map(float, values[10:14])),
                                 top=list(map(float, values[14:18])), trim=float(values[18]), inset=int(values[19])))
        OUTPUT.mkdir(parents=True, exist_ok=True)
        (OUTPUT / 'native-controls.json').write_text(json.dumps(dict(
            method='production C++ paint dispatcher, color/finish helpers; recorded GL/texture boundary, no viewer build',
            themes=cls.themes, samples=cls.rows), indent=2) + '\n')

    def test_labels_and_fields_remain_readable_in_all_states(self):
        self.assertEqual(len(self.rows), 23*6*5)
        for row in self.rows:
            with self.subTest(theme=row['theme'], role=row['role'], hover=row['hover']):
                self.assertGreaterEqual(row['contrast'], 4.5)
                self.assertGreaterEqual(row['topContrast'], 4.5)
                self.assertEqual(row['face'][3], 1)

    def test_keyboard_focus_has_a_visible_edge_and_room_for_labels(self):
        focused = [row for row in self.rows if row['role'] in (3, 5)]
        self.assertTrue(all(row['edgeContrast'] >= 3 for row in focused))
        self.assertTrue(all(row['inset'] == 2 for row in focused))
        self.assertTrue(all(row['trim'] == 0 for row in self.rows if row['role'] >= 4))

    def test_hover_is_continuous_across_role_switch(self):
        for theme in self.themes:
            before = next(r for r in self.rows if r['theme']==theme['id'] and r['role']==0 and r['hover']==.16)
            after = next(r for r in self.rows if r['theme']==theme['id'] and r['role']==1 and r['hover']==.16)
            self.assertEqual(before['face'], after['face'])
            self.assertEqual(before['edge'], after['edge'])

    def test_native_widgets_use_the_refined_paths_and_retain_illustrated_hud_keys(self):
        glass = (UI / 'llaurexaglass.h').read_text(encoding='utf-8')
        button = (UI / 'llbutton.cpp').read_text(encoding='utf-8')
        floater = (UI / 'llfloater.cpp').read_text(encoding='utf-8')
        line = (UI / 'lllineeditor.cpp').read_text(encoding='utf-8')
        self.assertIn('kind==PackSurface::Selected?Role::UtilitySelected', glass)
        self.assertIn('bool illustrated = false', glass)
        self.assertIn('shared_pack && !native_theme && AurexaGlass::packSurface', button)
        self.assertIn('native_theme ? AeloAppearance::tokens.ink', button)
        self.assertIn('!modern_ui && !native_theme && !AurexaGlass::artStyle().empty()', button)
        self.assertIn('art_rect.getHeight()>96', button) # Profile group cards retain their full illustrated bounds.
        self.assertIn('nativeTheme?AeloAppearance::tokens.surface:AurexaGlass::packSurfaceColor', floater)
        self.assertIn('Surface::FieldFocused:AeloNativePremium::Surface::Field', line)


if __name__ == '__main__':
    unittest.main()
