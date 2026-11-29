"""Life-sim Roleplay: label guessing, action queue wiring and the label window."""
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from test_roleplay_stickers_083 import N, policy

XUI = N / 'skins/default/xui/en'


class RoleplayLifeSim(unittest.TestCase):
    def test_label_kinds_and_name_guessing(self):
        policy(r'''
#include "llaelorplabels.h"
#include "../llui/llaelospacing.h"
#include <cassert>
#include <string>
int main()
{
    using namespace AeloRPLabels;
    const auto role = [](const char* name) { return std::string(guess(name).role); };
    assert(role("Oak Double Bed (copy)") == "Bed");
    assert(role("[HOME] bedside table") == "Other");
    assert(role("Bedroom lamp") == "Other");
    assert(role("Walk-in Shower v2") == "Shower");
    assert(role("Clawfoot Bathtub") == "Toilet/Bath");
    assert(role("Smart TV 55in") == "TV");
    assert(role("curtvalance") == "Other");
    assert(role("Retro Fridge - Mint") == "Fridge/Kitchen");
    assert(role("Kitchen Stove") == "Fridge/Kitchen");
    assert(role("Vintage Wardrobe") == "Wardrobe");
    assert(role("") == "Other");
    assert(role("Object") == "Other");
    assert(std::string(find("Bed").action) == "Sleep");
    assert(std::string(find("no such role").role) == "Other");
    for (const auto& kind : kinds)
    {
        assert(kind.role[0] && kind.title[0] && kind.unlocks[0] && kind.action[0] && kind.helps[0]);
        assert(kind.actionCount >= 1 && kind.actionCount <= kind.actions.size());
        assert(std::string(kind.actions[0].verb) == kind.action);
        for (size_t i = 0; i < kind.actionCount; ++i)
        {
            const auto& action = kind.actions[i];
            assert(action.id[0] && action.verb[0] && action.doing[0]);
            assert(action.seconds >= 0 && action.seconds <= 300);
            for (const auto amount : action.restores) assert(amount >= 0 && amount <= 100);
        }
    }
    // The twelve tiles from the label mockup, in its order.
    assert(kinds.size() == 12 && std::string(kinds[0].title) == "Bed" && std::string(kinds[11].title) == "Something else");
    const auto key = [](const char* name) { return std::string(guess(name).key); };
    assert(key("Leather Sofa") == "sofa" && key("Kitchen Sink") == "sink" && key("Oak Bookcase") == "bookshelf");
    assert(key("Dining Table") == "table" && key("Kitchen Stove") == "stove" && key("Retro Fridge - Mint") == "fridge");
    assert(key("[HOME] bedside table") == "table" && key("orange crate") == "other");
    // Older entries keep their role; a saved kind wins only when it matches the role.
    assert(std::string(kindOf("", "Fridge/Kitchen").key) == "fridge");
    assert(std::string(kindOf("stove", "Fridge/Kitchen").key) == "stove");
    assert(std::string(kindOf("stove", "Bed").key) == "bed");
    assert(std::string(byKey("fridge").actions[1].verb) == "Cook a meal" && byKey("fridge").actionCount == 3);
    // Needs in words, as in the HUD mockup.
    assert(std::string(word(18)) == "Low" && std::string(word(61)) == "Okay" && std::string(word(74)) == "Good");
    assert(std::string(word(92)) == "Great" && std::string(word(5)) == "Very low");
    std::array<double, NeedCount> values{{92, 18, 55, 80, 61, 74}};
    std::array<bool, NeedCount> all{{true, true, true, true, true, true}};
    assert(mood(values, all) == "Feeling hungry \xC2\xB7 eating will fix it");
    values[Food] = 90;
    assert(mood(values, all) == "Doing fine");
    for (auto& value : values) value = 95;
    assert(mood(values, all) == "Feeling great");
    assert(missing({"fridge", "stove"}) == "Still missing for a full day: a Bed, a Shower or Bath.");
    assert(missing({"bed", "stove", "bath"}) == "This home has everything for a full day.");
    assert(clock(42) == "0:42" && clock(61.2) == "1:02" && clock(-1) == "0:00");
    // What an action or a food gives, in the HUD's order.
    assert(gains(byKey("fridge").actions[0].restores) == "+22 Food, +2 Fun");
    assert(gains(byKey("sofa").actions[0].restores) == "+4 Energy, +22 Fun");
    // Food kinds: guess from the name, read back from what is saved.
    const auto food = [](const char* name) { return std::string(guessFood(name).key); };
    assert(food("Bag of Chips") == "snack" && food("Pepperoni Pizza Slice") == "meal");
    assert(food("Iced Latte") == "coffee" && food("Bottle of Water") == "drink");
    assert(food("Strawberry Cupcake") == "dessert" && food("Red Wine Glass") == "party");
    for (const auto& kind : foods)
    {
        const auto& back = foodKindOf(kind.category, kind.drink, kind.energy);
        assert(&back == &kind);
        assert(!gains(foodGains(kind)).empty() && kind.sentence[0]);
    }
    assert(gains(foodGains(foodByKey("drink"))) == "+30 Drink");
    static_assert(AeloSpacing::md == 12 && AeloSpacing::gutter(400) == 12 && AeloSpacing::gutter(900) == 24);
}
''')

    def test_every_label_kind_is_a_configured_role_with_a_tile(self):
        header = (N / 'llaelorplabels.h').read_text(encoding='utf-8')
        import re
        roles = json.loads((N / 'app_settings/aurexa_roleplay.json').read_text(encoding='utf-8'))['objects']
        window = ET.parse(XUI / 'floater_aelo_rp_label.xml').getroot()
        tiles = [child for child in window if child.get('name', '').startswith('type_')]
        kinds = re.findall(r'^    \{"([a-z]+)", "([^"]+)", "([^"]+)", "', header, re.M)
        self.assertEqual(len(tiles), len(kinds))
        self.assertEqual(len(kinds), 12)
        for _, role, _ in kinds:
            self.assertIn(role, roles)
        # Every older role still has a kind.
        for role in roles:
            self.assertIn('"%s"' % role, header)
        width, height = int(window.get('width')), int(window.get('height'))
        for child in window:
            left, top = int(child.get('left')), int(child.get('top'))
            self.assertGreaterEqual(left, 0)
            self.assertLessEqual(left + int(child.get('width')), width, child.get('name'))
            self.assertLessEqual(top + int(child.get('height')), height, child.get('name'))

    def test_queue_tags_and_label_mode_are_wired(self):
        objects = (N / 'llaurexarpobjects.cpp').read_text(encoding='utf-8')
        floater = (N / 'llfloateraurexarp.cpp').read_text(encoding='utf-8')
        self.assertIn('if(manualAction.isNull()&&!pending.empty())', objects)
        self.assertIn('pending.size() >= 3', objects)
        self.assertIn('AurexaRPObjects::drawTags();', (N / 'llaurexarp.cpp').read_text(encoding='utf-8'))
        self.assertIn('AurexaRPObjects::enqueue(mAssignment, ', floater)
        self.assertIn('LLFloaterAeloRPLabel::beginLabelMode();', floater)
        registry = (N / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        for name in ('"aelo_rp_label"', '"aelo_rp_label_banner"', '"aelo_rp_label_home"'):
            self.assertIn(name, registry)
        hud = ET.parse(XUI / 'floater_aurexa_rp_hud.xml').getroot()
        names = {child.get('name') for child in hud}
        self.assertTrue({'hud_label', 'hud_stop', 'hud_pause', 'hud_dashboard', 'q_next_0', 'q_next_1', 'q_next_2'} <= names)
        for name in names:
            self.assertIn(name, floater)
        # Life-sim actions restore a set amount when they finish, and the queue can be edited.
        for needle in ('timedAction(entry,manualIndex)', 'void dequeue(size_t index)', 'void cancelCurrent()',
                       'pending.push_back({assignment, action});'):
            self.assertIn(needle, objects)
        bar = (N / 'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('control("Label objects"', bar)
        self.assertIn('control("Pause needs"', bar)
        self.assertIn('RPTopBar::roleplayControlsInBar()', floater)

    def test_dashboard_fits_and_resolves(self):
        import re
        code = (N / 'llfloateraelorpdashboard.cpp').read_text(encoding='utf-8')
        root = ET.parse(XUI / 'floater_aelo_rp_dashboard.xml').getroot()
        width, height = int(root.get('width')), int(root.get('height'))
        names = {child.get('name') for child in root}
        pages = {}
        for child in root:
            left, top = int(child.get('left')), int(child.get('top'))
            right, bottom = left + int(child.get('width')), top + int(child.get('height'))
            self.assertGreaterEqual(left, 0)
            self.assertLessEqual(right, width, child.get('name'))
            self.assertLessEqual(bottom, height, child.get('name'))
            name = child.get('name')
            page = ('nav' if name.startswith('nav_') or name == 'rp_power' else
                    'today' if name.startswith(('fix_', 'today_')) else 'home' if name.startswith('home_') else
                    'label' if name.startswith(('worn_', 'food_kind_', 'food_serv_')) or name in ('food_name', 'food_cancel', 'food_save', 'food_save_eat') else
                    'food' if name.startswith('food_') else 'zones' if name.startswith(('z_', 'i_')) else
                    'needs' if name.startswith('n_') else 'speeds' if name.startswith('s_') else 'tools')
            pages.setdefault(page, []).append((name, left, top, right, bottom))
        # Controls on one page never overlap, and nothing overlaps the sidebar.
        for page, boxes in pages.items():
            group = boxes + (pages['nav'] if page != 'nav' else [])
            for i, (name, a, b, c, d) in enumerate(group):
                for other, e, f, g, h in group[i + 1:]:
                    self.assertFalse(min(c, g) > max(a, e) and min(d, h) > max(b, f), (page, name, other))
        for name in re.findall(r'button\(this, "([^"]+)"\)', code) + re.findall(r'getChild<[^>]+>\("([^"]+)"\)', code):
            self.assertIn(name, names)
        registry = (N / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        self.assertIn('"aelo_rp_dashboard"', registry)
        self.assertIn('llfloateraelorpdashboard.cpp', (N / 'CMakeLists.txt').read_text(encoding='utf-8'))
        self.assertIn('parameter="aelo_rp_dashboard"', (XUI / 'menu_viewer.xml').read_text(encoding='utf-8'))
        # Needs rise while an action runs, and the HUD shows it.
        objects = (N / 'llaurexarpobjects.cpp').read_text(encoding='utf-8')
        self.assertIn('AurexaRP::restore(gains,(amount-before)*bonus);', objects)
        hud = (N / 'llfloateraurexarp.cpp').read_text(encoding='utf-8')
        self.assertIn('AurexaRPObjects::rising()', hud)
        self.assertIn('mGain[i]+=raw[i]-mLast[i];', hud)

    def test_label_mode_windows_fit_and_resolve(self):
        import re
        code = (N / 'llfloateraelorplabel.cpp').read_text(encoding='utf-8')
        for file in ('floater_aelo_rp_label.xml', 'floater_aelo_rp_label_banner.xml', 'floater_aelo_rp_label_home.xml',
                     'floater_aelo_rp_home_actions.xml'):
            root = ET.parse(XUI / file).getroot()
            width, height = int(root.get('width')), int(root.get('height'))
            boxes = []
            for child in root:
                left, top = int(child.get('left')), int(child.get('top'))
                right, bottom = left + int(child.get('width')), top + int(child.get('height'))
                self.assertGreaterEqual(left, 0)
                self.assertLessEqual(right, width, (file, child.get('name')))
                self.assertLessEqual(bottom, height, (file, child.get('name')))
                for other, a, b, c, d in boxes:
                    self.assertFalse(min(right, c) > max(left, a) and min(bottom, d) > max(top, b), (file, child.get('name'), other))
                boxes.append((child.get('name'), left, top, right, bottom))
        names = set()
        for file in ('floater_aelo_rp_label.xml', 'floater_aelo_rp_label_banner.xml', 'floater_aelo_rp_label_home.xml'):
            names |= {e.get('name') for e in ET.parse(XUI / file).getroot().iter()}
        for name in re.findall(r'getChild<[^>]+>\("([^"]+)"\)', code):
            self.assertIn(name, names)
        settings = (N / 'app_settings/settings.xml').read_text(encoding='utf-8')
        for name in ('AeloRoleplayObjectTags', 'AeloRoleplayNeedWords', 'AeloDockLabels'):
            self.assertEqual(settings.count('<key>%s</key>' % name), 1)


if __name__ == '__main__':
    unittest.main()
