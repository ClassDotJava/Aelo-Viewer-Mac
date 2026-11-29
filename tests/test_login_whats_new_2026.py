"""What's new on the login screen, and the smoother wave and flight. Never builds a viewer."""
import pathlib
import unittest
from test_contact_ui_083 import compile_run

NV = pathlib.Path(__file__).resolve().parents[1] / 'source' / 'indra' / 'newview'


class WhatsNew(unittest.TestCase):
    def test_releases_are_built_in(self):
        compile_run(r'''
#include "llaelowhatsnew.h"
#include <cassert>
int main(){
 const auto& list = AeloWhatsNew::releases();
 assert(list.size() >= 2);
 for (const auto& r : list) { assert(!r.date.empty() && !r.title.empty() && !r.items.empty()); for (const auto& i : r.items) assert(i.size() < 140); }
}
''')

    def test_page_opens_here_and_always_has_a_way_back(self):
        home = (NV / 'llaelologinhome.cpp').read_text(encoding='utf-8')
        self.assertIn('else if (kind == 2) show(Screen::News);', home)
        self.assertNotIn('LLPanelLogin::aeloOpenNews()', home)
        self.assertIn('case Screen::News: drawNews(alpha); break;', home)
        self.assertIn('button("Back"', home)
        self.assertIn('key == KEY_ESCAPE', home)
        self.assertIn('LLPanelLogin::aeloCloseNews();', home)
        self.assertIn('void LLPanelLogin::aeloCloseNews()', (NV / 'llpanellogin.cpp').read_text(encoding='utf-8'))

    def test_wave_and_flight_are_calm(self):
        rig = (NV / 'rprigpreview' / 'llrprigmodel.cpp').read_text(encoding='utf-8')
        # Two waves, not three and a half; no face-down swimming lean.
        self.assertNotIn('std::sin(cycle * 3.5f)', rig)
        self.assertNotIn('turn(68.f', rig)
        self.assertNotIn('-150.f', rig)
        # Old sheets are re-recorded with the new motions.
        portrait = (NV / 'llaelologinportrait.cpp').read_text(encoding='utf-8')
        self.assertIn('.motion2.png', portrait)


if __name__ == '__main__':
    unittest.main()
