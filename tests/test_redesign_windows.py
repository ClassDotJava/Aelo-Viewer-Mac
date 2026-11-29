"""Redesign windows (Inventory, People, Profile) and redesign buttons: layout and wiring."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
N = ROOT / 'source/indra/newview'
L = ROOT / 'source/indra/llui'
XUI = N / 'skins/default/xui/en'


def boxes(root):
    out = []
    for child in root:
        if not all(child.get(k) for k in ('left', 'top', 'width', 'height')):
            continue
        left, top = int(child.get('left')), int(child.get('top'))
        out.append((child.get('name'), left, top, left + int(child.get('width')), top + int(child.get('height'))))
    return out


class RedesignWindows(unittest.TestCase):
    def check_window(self, xml, code_file, extra=()):
        root = ET.parse(XUI / xml).getroot()
        width, height = int(root.get('width')), int(root.get('height'))
        names = {e.get('name') for e in root.iter()} | set(extra)
        for name, left, top, right, bottom in boxes(root):
            self.assertGreaterEqual(left, 0, (xml, name))
            self.assertLessEqual(right, width, (xml, name))
            self.assertLessEqual(bottom, height, (xml, name))
        code = (N / code_file).read_text(encoding='utf-8')
        for name in re.findall(r'getChild(?:<[^>]+>)?\("([^"]+)"\)', code) + re.findall(r'getChildView\("([^"]+)"\)', code):
            self.assertIn(name, names, (xml, name))
        return root, code

    def test_people(self):
        window = ET.parse(XUI / 'floater_aelo_people.xml').getroot()
        self.assertEqual(window.get('header_height'), '52')
        root, code = self.check_window('panel_aelo_people.xml', 'llfloateraelopeople.cpp',
                                       extra=('conv_filter',))
        self.assertIn('conv_filter', (XUI / 'panel_aelo_conversations.xml').read_text(encoding='utf-8'))
        # People opens inside nearby chat. The old side list is replaced by the
        # Aelo chat list on the left (AeloChatRail), or stays closed without it.
        container = (N / 'llfloaterimcontainer.cpp').read_text(encoding='utf-8')
        self.assertIn('LLPanelAeloPeople::create(true)', container)
        self.assertIn('if (gSavedSettings.getBOOL("AeloConversationLayout")) collapse = !aeloRail();', container)
        tab = (N / 'llfloaterimsessiontab.cpp').read_text(encoding='utf-8')
        self.assertIn('host->showAeloOverlay(host->aeloOverlay() == "people"', tab)
        for tab in ('nearby', 'friends', 'groups', 'recent', 'blocked'):
            self.assertIn('seg_' + tab, {e.get('name') for e in root})
        self.assertIn('"aelo_people"', (N / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8'))
        self.assertIn('execute_parameters="aelo_people"', (N / 'app_settings/commands.xml').read_text(encoding='utf-8'))
        self.assertIn('"llfloater_close_btn"', code)

    def test_profile(self):
        root, code = self.check_window('floater_aelo_profile.xml', 'llfloateraeloprofile.cpp')
        registry = (N / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        self.assertIn('LLFloaterReg::add("profile", "floater_aelo_profile.xml"', registry)
        self.assertIn('LLFloaterReg::add("profile_full", "floater_profile.xml"', registry)
        for tab in ('about', 'picks', 'groups', 'classifieds', 'notes'):
            self.assertIn('tab_' + tab, {e.get('name') for e in root})

    def test_profile_keeps_decorations_and_stickers(self):
        code = (N / 'llfloateraeloprofile.cpp').read_text(encoding='utf-8')
        for needle in ('AurexaShop::drawEquippedCardBackground(mAvatar', 'AurexaShop::drawProfile(mAvatar, this, getChildView("deco_banner")',
                       'AurexaShop::drawProfilePortrait(mAvatar', 'AurexaShop::nameEffect(mAvatar', 'RPSocial::drawNameBadge(',
                       'AurexaShop::drawCardFrame(mAvatar, this)', 'AurexaStickers::draw(mAvatar, this', 'AurexaStickers::mouseDown(mAvatar, this',
                       'LLFloaterReg::showInstance("aelo_profile_edit", LLSD("look"))'):
            self.assertIn(needle, code)

    def test_edit_profile_window(self):
        code = (N / 'llfloateraeloprofileedit.cpp').read_text(encoding='utf-8')
        root = ET.parse(XUI / 'floater_aelo_profile_edit.xml').getroot()
        names = {e.get('name') for e in root}
        width, height = int(root.get('width')), int(root.get('height'))
        for e in root:
            left, top = int(e.get('left')), int(e.get('top'))
            self.assertLessEqual(left + int(e.get('width')), width, e.get('name'))
            self.assertLessEqual(top + int(e.get('height')), height, e.get('name'))
        import re
        for name in re.findall(r'button\(this, "([^"]+)"\)', code) + re.findall(r'getChild<[^>]+>\("([^"]+)"\)', code) +                 re.findall(r'getChildView\("([^"]+)"\)', code):
            self.assertIn(name, names)
        for needle in ('AurexaShop::loadWardrobe(', 'AurexaShop::equipItem(', 'AurexaShop::setTryOn(', 'AurexaShop::clearTryOn()',
                       'AurexaStickers::mouseDown(gAgentID', 'AurexaStickers::save()', '"sl_about_text"', '"sl_image_id"'):
            self.assertIn(needle, code)
        registry = (N / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        self.assertIn('"aelo_profile_edit", "floater_aelo_profile_edit.xml"', registry)
        self.assertIn('llfloateraeloprofileedit.cpp', (N / 'CMakeLists.txt').read_text(encoding='utf-8'))

    def test_sitting_starts_labelled_actions(self):
        objects = (N / 'llaurexarpobjects.cpp').read_text(encoding='utf-8')
        self.assertIn('gAgentAvatarp->isSitting()&&!AurexaRP::paused()', objects)
        self.assertIn('activate(e["id"].asUUID(),0)', objects)

    def test_inventory(self):
        root, code = self.check_window('floater_aurexa_inventory.xml', 'llfloateraurexa.cpp',
                                       extra=('inventory search editor', 'inventory filter tabs'))
        self.assertIn('main->showAddMenu(control)', code)
        self.assertIn('void LLPanelMainInventory::showAddMenu(LLView* anchor)',
                      (N / 'llpanelmaininventory.cpp').read_text(encoding='utf-8'))
        named = {e.get('name') for e in root}
        for name in ('view_all', 'view_recent', 'view_wearing', 'view_favorites', 'view_received', 'folder_outfits',
                     'chip_all', 'chip_sort', 'inv_search', 'inv_new', 'act_primary', 'main_panel', 'load_status'):
            self.assertIn(name, named)

    def test_inventory_rows(self):
        item = (L / 'llfolderviewitem.cpp').read_text(encoding='utf-8')
        self.assertIn('if (aeloColumns(getRoot()))', item)
        self.assertIn('model->getAeloTypeLabel()', item)
        self.assertIn('model->getAeloItemCount()', item)
        self.assertIn('model->isAeloWorn()', item)
        bridge = (N / 'llinventorybridge.cpp').read_text(encoding='utf-8')
        for needle in ('std::string LLInvFVBridge::getAeloTypeLabel() const', 'bool LLInvFVBridge::isAeloWorn() const',
                       'S32 LLFolderBridge::getAeloItemCount() const'):
            self.assertIn(needle, bridge)
        self.assertIn('LLFolderViewItem::setAeloColumns(panel->getRootFolder(), true);',
                      (N / 'llfloateraurexa.cpp').read_text(encoding='utf-8'))
        panel = ET.parse(XUI / 'panel_main_inventory.xml').getroot()
        heights = [e.get('item_height') for e in panel.iter() if e.tag in ('folder', 'item') and e.get('item_height')]
        self.assertTrue(heights and set(heights) == {'34'})

    def test_cmake_and_payload(self):
        cmake = (N / 'CMakeLists.txt').read_text(encoding='utf-8')
        payload = (ROOT / 'design/hud-overhaul-2026/register-payload.py').read_text(encoding='utf-8')
        for file in ('llfloateraelopeople.cpp', 'llfloateraeloprofile.cpp', 'llfloateraelorpdashboard.cpp'):
            self.assertIn(file, cmake)
            self.assertIn('indra/newview/' + file, payload)

    def test_redesign_buttons_skip_premium(self):
        glass = (L / 'llaurexaglass.h').read_text(encoding='utf-8')
        button = (L / 'llbutton.cpp').read_text(encoding='utf-8')
        self.assertIn('return premiumStyle().empty() && !drawPackSurface;', glass)
        self.assertIn('inline void redesignButton(', glass)
        self.assertIn('AurexaGlass::redesignControls() && !AurexaGlass::loginView(this);', button)
        self.assertIn('else if (!packed && !traffic && !AurexaGlass::windows11() && AurexaGlass::redesignControls() && AurexaGlass::enabled(this))', button)
        # The macOS theme keeps its own traffic-light close and minimize.
        # Premium (native) themes keep their own chrome.
        self.assertIn('!native_theme && !pack_chrome &&', button)


if __name__ == '__main__':
    unittest.main()
