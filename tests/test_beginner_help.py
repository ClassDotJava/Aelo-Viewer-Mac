"""Compile production hint/navigation policies and verify native UI bindings.

Usage: python tests/test_beginner_help.py /path/to/viewer
Requires a C++17 compiler (CXX, default g++); no viewer runtime required.
"""
from pathlib import Path
import os, re, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/'source'
sys.argv = sys.argv[:1]
NV = REPO/'indra/newview'
XUI = NV/'skins/default/xui/en'

class BeginnerHelpTests(unittest.TestCase):
    def test_production_policies(self):
        code = r'''
#include "llaurexahelptext.h"
#include "llaurexaguidepolicy.h"
#include <cassert>
#include <climits>
int main() {
 using namespace AurexaHelpText;
 const std::string original="Open folder: Shoes";
 assert(append(original,"extra",false)==original);
 assert(append(original,"",true)==original);
 assert(append(original,"extra",true)==original+"\n\nBeginner tip: extra");
 assert(append("","extra",true)=="Beginner tip: extra");
 assert(!scope("unrelated_floater"));
 assert(std::string(hint("unrelated_floater","search")).empty());
 assert(std::string(hint("aurexa_inventory","unrelated_control")).empty());
 for (const auto* dock : {"toolbar_left","toolbar_right","toolbar_bottom"}) {
   assert(scope(dock));
   assert(std::string(hint(dock,"inventory"))==hint("dock","inventory"));
   assert(!std::string(hint(dock,"inventory")).empty());
 }
 using namespace AurexaGuide;
 assert(count==16);
 assert(clampStep(INT_MIN)==0 && clampStep(INT_MAX)==count-1);
 assert(advance(INT_MIN,INT_MIN)==0);
 assert(advance(INT_MAX,INT_MAX)==count-1);
 for(int i=0;i<count;++i) {
   assert(advance(i,0)==i);
   assert(advance(i,-1)==(i?i-1:0));
   assert(advance(i,1)==(i==count-1?i:i+1));
   assert(lessons[i].title[0] && lessons[i].body[0] && lessons[i].action[0] && lessons[i].floater[0]);
 }
}
'''
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'policy.cpp';source.write_text(code)
            exe=Path(td)/'policy'
            subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Werror',
                            '-I'+str(REPO/'indra/llui'),'-I'+str(NV),str(source),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

    def test_context_controls_exist(self):
        hints=(REPO/'indra/llui/llaurexahelptext.h').read_text()
        commands={e.get('name') for e in ET.parse(NV/'app_settings/commands.xml').getroot()}
        for scope,name in re.findall(r'\{"([^"]+)", "([^"]+)",',hints):
            if scope=='dock': self.assertIn(name,commands)
            else:
                names={e.get('name') for e in ET.parse(XUI/('floater_'+scope+'.xml')).iter()}
                self.assertIn(name,names,(scope,name))

    def test_guide_callbacks_and_targets(self):
        names={e.get('name') for path in ('floater_aurexa_help.xml','floater_aurexa_stores.xml') for e in ET.parse(XUI/path).iter()}
        cpp=(NV/'llaurexahelp.cpp').read_text()
        for name in re.findall(r'getChild<[^>]+>\("([^"]+)"\)',cpp): self.assertIn(name,names)
        registered=set(re.findall(r'LLFloaterReg::add\("([^"]+)"',(NV/'llviewerfloaterreg.cpp').read_text()))
        for target in re.findall(r'"([^"]+)"\},',(NV/'llaurexaguidepolicy.h').read_text()):
            self.assertIn(target,registered)
        self.assertIn('aurexa_help',registered)
        self.assertIn('llaurexahelp.cpp',(NV/'CMakeLists.txt').read_text())
        menu=ET.parse(XUI/'menu_viewer.xml')
        self.assertTrue(any(e.get('parameter')=='aurexa_help' for e in menu.iter()))
        # Beginner mode is opt-in and persisted, separately from normal tooltips.
        settings=ET.parse(NV/'app_settings/settings.xml').getroot().find('map')
        entries=list(settings)
        setting=entries[next(i for i,e in enumerate(entries) if e.tag=='key' and e.text=='AurexaBeginnerHelp')+1]
        values=list(setting)
        pairs={values[i].text:values[i+1].text for i in range(0,len(values),2)}
        self.assertEqual(pairs['Value'],'0');self.assertEqual(pairs['Persist'],'1')

    def test_popup_palette(self):
        tip=ET.parse(XUI/'widgets/tool_tip.xml').getroot()
        self.assertEqual(tip.get('text_color'),'AurexaText')
        self.assertEqual(tip.get('bg_opaque_image_overlay'),'AurexaSurfaceTint')
        self.assertEqual(tip.get('wrap'),'true')
        for name in ('panel_toast.xml','panel_notification.xml'):
            root=ET.parse(XUI/name).getroot()
            self.assertTrue(any(e.get('bg_opaque_image_overlay')=='AurexaSurfaceTint' for e in root.iter()))

if __name__=='__main__': unittest.main()
