"""Docks: more tools fit, rails work under the top bar, theme icons fall back. Never builds a viewer."""
import pathlib
import unittest
from test_contact_ui_083 import compile_run

NV = pathlib.Path(__file__).resolve().parents[1] / 'source' / 'indra' / 'newview'


class Docks(unittest.TestCase):
    def test_full_docks_shrink_a_little_to_fit_more(self):
        compile_run(r'''
#include "llrphudlayout.h"
#include <cassert>
#include <cmath>
using namespace RPHudLayout;
int main(){
 // Room for everything: no change.
 assert(shrinkToFit(600, 500, 10, 4, .75f) == 1.f);
 // A little too full: shrinks just enough.
 const float s = shrinkToFit(400, 440, 10, 4, .75f);
 assert(s < 1.f && s > .75f);
 assert(std::abs((440 - 36) * s + 36 - 400) < 1.f);
 // Far too full: stops at three quarters; the rest go to All tools.
 assert(shrinkToFit(200, 800, 14, 4, .75f) == .75f);
 assert(shrinkToFit(0, 100, 3, 4, .75f) == 1.f);
}
''')

    def test_rails_show_under_the_top_bar_and_hold_more(self):
        bar = (NV / 'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('constexpr S32 TOOL_SLOTS = 14;', bar)
        self.assertNotIn('!mBar && placed', bar)
        self.assertIn('RPHudLayout::shrinkToFit', bar)
        self.assertIn('<key>AeloDockAutoFit</key>', (NV / 'app_settings' / 'settings.xml').read_text(encoding='utf-8'))

    def test_theme_glyphs_only_where_the_theme_has_them(self):
        bar = (NV / 'llrptopbar.cpp').read_text(encoding='utf-8')
        listed = bar.split('static const std::set<std::string_view> cuteGlyphs{', 1)[1].split('};', 1)[0]
        names = {n.strip().strip('"') for n in listed.replace('\n', ' ').split(',') if n.strip()}
        textures = (NV / 'skins' / 'default' / 'textures' / 'textures.xml').read_text(encoding='utf-8')
        for theme in ('Pupcore', 'Cutecore'):
            for name in names:
                self.assertIn('name="Aurexa%sGlyph_%s"' % (theme, name), textures)
        self.assertIn('cuteGlyphs.count(name) ? AurexaGlass::themedImage', bar)


if __name__ == '__main__':
    unittest.main()
