"""Catch missing native controls before a floater can assert at runtime."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1] / 'source/indra/newview'
XUI = ROOT / 'skins/default/xui/en'


class NativeCatalogResources(unittest.TestCase):
    def test_link_registration_runs_after_fonts_and_only_once(self):
        source = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        registration = source[source.index('void registerLinks()'):source.index('void open(')]
        policy(r'''
#include <cassert>
bool fontsReady = false;
struct OutfitUrl {};
struct LLUrlRegistry {
    inline static int initialized = 0, registered = 0;
    static LLUrlRegistry& instance() {
        assert(fontsReady);
        ++initialized;
        static LLUrlRegistry registry;
        return registry;
    }
    void registerUrl(OutfitUrl* url, bool front) { assert(front); ++registered; delete url; }
};
''' + registration + r'''
int main() {
    assert(LLUrlRegistry::initialized == 0 && LLUrlRegistry::registered == 0);
    fontsReady = true;
    registerLinks(); registerLinks();
    assert(LLUrlRegistry::initialized == 1 && LLUrlRegistry::registered == 1);
}
''')
        early = (ROOT / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        self.assertNotIn('RPOutfitCatalog::registerLinks();', early)
        window = (ROOT / 'llviewerwindow.cpp').read_text(encoding='utf-8')
        self.assertLess(window.index('LLFontGL::loadCommonFonts();'), window.index('RPOutfitCatalog::registerLinks();'))
        self.assertLess(window.index('RPOutfitCatalog::registerLinks();'), window.index('main_view->buildFromFile("main_view.xml")'))

    def test_outfit_link_policy_is_narrow_and_supports_old_shared_cards(self):
        policy(r'''
#include "rpoutfitcatalog/llrpoutfitcatalogpolicy.h"
#include <cassert>
int main() {
    using namespace RPOutfitCatalog::Policy;
    const std::string code = "23456789ABCD";
    const std::string oldID = "abcdefghijklmnopqrst_-";
    assert(reference(oldID) == oldID);
    assert(reference("23456789abcd") == code);
    assert(RPOutfitCatalog::Policy::code("2345-6789 abcd") == code);
    assert(RPOutfitCatalog::Policy::code(oldID).empty());
    const auto link = viewerLink(code);
    assert(fromLink(link) == code);
    assert(fromLink("HTTPS://AELO-OUTFIT-CATALOG-PRODUCTION.UP.RAILWAY.APP/outfits/" + code + "/?utm=old") == code);
    assert(fromLink("https://decoration-shop-production-94e1.up.railway.app/outfits/" + oldID) == oldID);
    assert(fromLink("https://aelo-outfit-catalog-production.up.railway.app.evil.test/outfits/" + code).empty());
    assert(fromLink("https://aelo-outfit-catalog-production.up.railway.app/outfits/" + code + "/extra").empty());
    assert(fromLink("secondlife:///app/aelo_outfit/../../auth").empty());
    assert(fromLink("secondlife:///app/aelo_outfit/%32" + code).empty());
    assert(viewerLink("not-a-code").empty());
    assert(navigation(code, "clicked", true));
    assert(navigation(code, "external", false));
    assert(!navigation(code, "external", true));
    assert(!navigation(code, "navigated", true));
    assert(!navigation("bad-code", "clicked", false));
}
''', standard='c++20')

    def test_catalog_entry_points_stay_native(self):
        menu = ET.parse(XUI / 'menu_viewer.xml').getroot()
        entry = next(n for n in menu.iter('menu_item_call') if n.get('name') == 'Aelo Outfit Catalog')
        click = entry.find('menu_item_call.on_click')
        self.assertEqual(click.get('function'), 'Floater.ToggleOrBringToFront')
        self.assertEqual(click.get('parameter'), 'aelo_outfit_catalog')
        code = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        self.assertNotIn('loadURLExternal', code)
        self.assertIn('LLFloaterReg::showInstance("appearance")', code)
        self.assertIn('Policy::viewerLink', code)
        editor = (ROOT / 'llaelooutfitcard.h').read_text(encoding='utf-8')
        self.assertIn('RPOutfitCatalog::Policy::viewerLink(code)', editor)
        controls = {n.get('name') for n in ET.parse(XUI / 'floater_aelo_outfit_catalog.xml').getroot().iter()}
        self.assertNotIn('website', controls)
        self.assertTrue({'create', 'home', 'report_reason', 'send_report', 'submit'} <= controls)
        self.assertFalse({'approve', 'reject'} & controls)

    def test_cpp_bound_controls_exist_in_native_layouts(self):
        for code, layout in (
            ('rpoutfitcatalog/llrpoutfitcatalog.cpp', 'floater_aelo_outfit_catalog.xml'),
            ('rpoutfitcards/llrpoutfitcapture.cpp', 'floater_aelo_outfit_capture.xml'),
            ('rprigpreview/llpanelrprigpreview.cpp', 'panel_rprigpreview.xml'),
            ('llaelooutfitcard.h', 'floater_aelo_outfit_card.xml'),
            ('llaurexastickers.cpp', 'floater_aurexa_stickers.xml'),
        ):
            source = (ROOT / code).read_text(encoding='utf-8')
            names = {node.get('name') for node in ET.parse(XUI / layout).getroot().iter()}
            required = set(re.findall(r'getChild<[^>]+>\("([^"]+)"\)', source))
            required.update(re.findall(r'\b(?:bind|click)\("([^"]+)"', source))
            self.assertFalse(required - names, (layout, sorted(required - names)))
        parts = ET.parse(XUI / 'panel_rprigpreview.xml').getroot()
        names = {node.get('name') for node in parts.iter()}
        for region in ('head', 'torso', 'left_hand', 'right_hand', 'left_foot', 'right_foot', 'extremities'):
            self.assertIn('standard_' + region, names)

    def test_new_settings_and_studio_rows_are_valid(self):
        settings = ET.parse(ROOT / 'app_settings/settings.xml').getroot()
        keys = [node.text for node in settings.iter('key')]
        for name in ('AeloLocalBodyMask', 'AeloNativeOutfitCatalog', 'AeloOutfitSpinCards'):
            self.assertEqual(keys.count(name), 1)
        parts = ET.parse(XUI / 'panel_rprigpreview.xml').getroot()
        selected = {'world_body_mask', 'show_wear', 'wear_items', 'standard_left_foot'}
        nodes = {node.get('name'): node for node in parts.iter() if node.get('name') in selected}
        ordered = [nodes[name] for name in ('standard_left_foot', 'world_body_mask', 'show_wear', 'wear_items')]
        for above, below in zip(ordered, ordered[1:]):
            self.assertLessEqual(int(above.get('top')) + int(above.get('height')), int(below.get('top')))


if __name__ == '__main__':
    unittest.main()
