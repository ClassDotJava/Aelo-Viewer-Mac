"""Beginner tour script checks. Never builds a viewer."""
from pathlib import Path
import re, unittest
from test_contact_ui_083 import compile_run

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'source/indra/newview'


class Tour(unittest.TestCase):
    def test_lessons_are_well_formed(self):
        compile_run(r'''
#include "llaelotourscript.h"
#include <cassert>
#include <cstring>
#include <string>
using namespace AeloTourScript;
int main(){
 assert(count>=30);
 for(const auto* s:sections)assert(sectionStart(s)>=0);
 for(int i=0;i<count;++i){const auto& l=lessons[i];
  bool known=false;for(const auto* s:sections)known=known||std::strcmp(s,l.section)==0;assert(known);
  assert(std::strlen(l.title)>0&&std::strlen(l.title)<=34);
  assert(std::strlen(l.body)>40&&std::strlen(l.body)<=420);
  const std::string t=l.target;
  assert(t.empty()||t.rfind("rail:",0)==0||t.rfind("bar:",0)==0||t.rfind("tool:",0)==0||t.rfind("floater:",0)==0);
  // A lesson that points at a window opens it first.
  if(t.rfind("floater:",0)==0)assert(t.substr(8,t.find('/')==std::string::npos?std::string::npos:t.find('/')-8)==std::string(l.open));
  assert((std::strlen(l.action)==0)==(std::strlen(l.actionWindow)==0));
 }
 // Sections run in order, each in one block.
 for(int i=1;i<count;++i)if(std::strcmp(lessons[i].section,lessons[i-1].section)!=0)assert(sectionStart(lessons[i].section)==i);
}
''')

    def test_windows_and_rail_names_exist(self):
        script = (NV / 'llaelotourscript.h').read_text(encoding='utf-8')
        registry = (NV / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        floaters = set(re.findall(r'LLFloaterReg::add\("([a-z_]+)"', registry))
        for name in re.findall(r'"floater:([a-z_]+)', script) + re.findall(r'"(aurexa_[a-z_]+|aelo_[a-z_]+|appearance|im_container|world_map)"', script):
            if name != 'inventory':
                self.assertIn(name, floaters, name)
        bar = (NV / 'llrptopbar.cpp').read_text(encoding='utf-8')
        rail = re.search(r'railNames\{([^}]*)\}', bar).group(1).lower()
        for name in re.findall(r'"rail:([a-z]+)"', script):
            self.assertIn('"' + name + '"', rail)
        for part in re.findall(r'"bar:([a-z]+)"', script):
            self.assertIn('"bar:' + part + '"', bar)


if __name__ == '__main__':
    unittest.main()
