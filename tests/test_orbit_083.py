"""Portable Orbit layout and shortcut contracts. No viewer build."""
import json
import re
import unittest
import xml.etree.ElementTree as ET

from test_roleplay_stickers_083 import N, policy


class OrbitTests(unittest.TestCase):
    def test_tool_catalog_routes_and_preserves_existing_commands(self):
        catalog = (N / "llrptoolcatalog.h").read_text(encoding="utf-8")
        commands = {entry.get("name"): entry for entry in ET.parse(N / "app_settings/commands.xml").iter("command")}
        # Spaces and Flow register their windows from their own modules.
        registrations = "\n".join((N / file).read_text(encoding="utf-8") for file in (
            "llviewerfloaterreg.cpp", "llaeloaccountswitch.cpp", "rpspaces/llrpspacesui.cpp", "rpflow/llrpflowui.cpp"))
        registered = set(re.findall(r'LLFloaterReg::add\("([^"]+)"', registrations))
        shortcuts = re.findall(
            r'Tool\{"([^"]+)", "[^"]+", Group::\w+, "[^"]+"'
            r'(?:, (?:"([^"]+)"|nullptr)(?:, "[^"]+")?(?:, "([^"]+)", "([^"]+)"(?:, "([^"]+)")?)?)?\}', catalog)
        menu_items = {item.get("name"): item for item in
                      ET.parse(N / "skins/default/xui/en/menu_viewer.xml").iter("menu_item_call")}
        upload_callbacks = set()
        self.assertGreater(len(shortcuts), 30)
        self.assertEqual(len(shortcuts), len({name for name, *_ in shortcuts}))
        for name, floater, menu_item, action, enabled in shortcuts:
            with self.subTest(name=name):
                if floater:
                    self.assertIn(floater, registered)
                    self.assertNotIn(name, commands)
                elif menu_item:
                    item = menu_items[menu_item]
                    condition = item.find("menu_item_call.on_enable")
                    self.assertEqual(enabled, condition.get("function") if condition is not None else "")
                    self.assertEqual(action, item.find("menu_item_call.on_click").get("function"))
                    upload_callbacks.add(action)
                else:
                    self.assertIn(name, commands)
        self.assertEqual(upload_callbacks, {"File.UploadModel", "File.UploadImage", "File.UploadSound",
                                            "File.UploadAnim", "File.UploadMaterial", "File.UploadBulk"})
        for name in ("rp_setup", "aelo_bulk_mesh", "aelo_watch_together", "aurexa_rp_inventory", "rp_activity"):
            self.assertIn(name, {name for name, *_ in shortcuts})
        orbit = (N / "llrptopbar.cpp").read_text(encoding="utf-8")
        dispatch = orbit.split('void Orbit::runCommand(', 1)[1].split('void Orbit::stopVoice()', 1)[0]
        self.assertIn('CommitCallbackRegistry::getValue(shortcut->menuAction)', dispatch)
        self.assertIn('(*action)(this, LLSD())', dispatch)
        self.assertIn('EnableCallbackRegistry::getValue(shortcut->menuEnable)', orbit)
        self.assertIn('mMenu.push_back({shortcut.title, "Build / Upload", {}, &shortcut})', orbit)

    def test_orbit_owns_hover_and_focus_and_window_motion_uses_native_draw(self):
        hud = (N / "llrptopbar.cpp").read_text(encoding="utf-8")
        control = hud.split("LLButton* Orbit::control(", 1)[1].split("Orbit::Orbit(", 1)[0]
        self.assertIn("p.draw_hover_border(false)", control)
        self.assertIn("p.draw_focus_border(false)", control)
        self.assertIn("mCompassFrame.draw(compass, mCompass,", hud)
        llui = N.parent / "llui"
        floater = (llui / "llfloater.cpp").read_text(encoding="utf-8")
        transition = floater.split("void LLFloaterView::drawWindow(", 1)[1].split("void LLFloaterView::draw()", 1)[0]
        self.assertIn("AeloOriginMotion::configuredSettings(AeloAppearance::tokens.reduceMotion)", transition)
        self.assertIn("gGL.translatef", transition)
        self.assertNotIn("setShape", transition)
        self.assertIn("child->draw()", transition)
        view = (llui / "llview.cpp").read_text(encoding="utf-8")
        self.assertIn("gFloaterView->drawWindow(viewp)", view)

    def test_tool_list_and_native_scroll_list_can_register_at_startup(self):
        source = (N / "llaurexatheme.cpp").read_text(encoding="utf-8")
        start = source.index("class OrbitToolList final : public LLScrollListCtrl")
        declaration = source[start:source.index("    bool handleMouseDown", start)] + "};\n"
        self.assertIn('Register<OrbitToolList> orbitToolListFactory("aurexa_orbit_tool_list")', source)
        layout = ET.parse(N / "skins/default/xui/en/floater_aurexa_toolbar_tools.xml")
        self.assertEqual({item.get("name") for item in layout.iter("aurexa_orbit_tool_list")}, {"available", "chosen"})
        policy(r'''
#include <cassert>
#include <map>
#include <string>
#include <typeindex>
namespace LLInitParam
{
template<class Derived, class Base> struct Block : Base {};
}
struct LLScrollListCtrl
{
    struct Params {};
    explicit LLScrollListCtrl(const Params&) {}
};
''' + declaration + r'''
int main()
{
    // XUI indexes widget names by their parameter-block type.
    for (bool nativeFirst : {false, true})
    {
        std::map<std::type_index, std::string> registry;
        const auto native = [&] { return registry.emplace(typeid(LLScrollListCtrl::Params), "scroll_list").second; };
        const auto orbit = [&] { return registry.emplace(typeid(OrbitToolList::Params), "aurexa_orbit_tool_list").second; };
        assert(nativeFirst ? native() && orbit() : orbit() && native());
        assert(registry.size() == 2);
    }
    OrbitToolList list(OrbitToolList::Params{});
    (void)list;
}
''')

    def test_managed_regions_and_badge(self):
        policy(r'''
#include "llrphudlayout.h"
#include <array>
#include <cassert>
#include <cstdio>
int main()
{
    using namespace RPHudLayout;
    const std::array<std::array<int, 2>, 6> displays{{
        {1920, 1080}, {2560, 1440}, {3840, 2160}, {800, 600}, {640, 480}, {480, 540}
    }};
    for (const auto& display : displays)
    for (const float scale : {.75f, 1.f, 1.25f, 1.5f})
    for (const int rail : {60, 76, 138})
    {
        const int width = int(display[0] / scale);
        const int height = int(display[1] / scale);
        const auto layout = arrange(width, height, 6, rail);
        const std::array<Bounds, 6> widgets{
            layout.actions, layout.walk, layout.tooltip, layout.chiclets, layout.chat, layout.toasts};
        for (std::size_t i = 0; i < widgets.size(); ++i)
        {
            assert(widgets[i].width() >= 0 && widgets[i].height() >= 0);
            assert(layout.screen.contains(widgets[i]));
            for (std::size_t j = i + 1; j < widgets.size(); ++j)
                if (widgets[i].overlaps(widgets[j]))
                {
                    std::fprintf(stderr, "%dx%d rail %d: bounds %zu and %zu overlap\n", width, height, rail, i, j);
                    return 1;
                }
        }
        for (const int size : {28, 36, 64})
        {
            const int right = width - 4;
            const int left = right - size;
            const int center = badgeCenter(left, right, width, 26);
            assert(center - 13 >= left && center + 13 <= right);
        }
    }
}
''')

    def test_answered_teleport_preserves_history_and_other_unread_entries(self):
        source = (N / "llnotificationhandlerutil.cpp").read_text(encoding="utf-8")
        completed = source[source.index("bool LLHandlerUtil::isCompletedTeleportOffer("):
                           source.index("// static\nvoid LLHandlerUtil::logToIM(")]
        decrement = source[source.index("void LLHandlerUtil::decIMMesageCounter("):]
        policy(r'''
#include <algorithm>
#include <cassert>
#include <map>
#include <set>
#include <string>
using LLUUID = int;
constexpr int IM_NOTHING_SPECIAL = 0;
constexpr auto llmax = [](int a, int b) { return std::max(a, b); };
struct LLSD {
    std::map<std::string, int> fields;
    int& operator[](const char* key) { return fields[key]; }
};
struct Form {
    bool enabled = true;
    bool getElementEnabled(const std::string& button) const {
        return enabled && (button == "Teleport" || button == "Cancel");
    }
};
struct Notification {
    int id;
    std::string name = "TeleportOffered";
    Form form;
    const std::string& getName() const { return name; }
    const Form* getForm() const { return &form; }
    std::map<std::string, int> getPayload() const { return {{"from_id", 1}}; }
    int getID() const { return id; }
};
using LLNotificationPtr = Notification*;
struct LLIMMgr { static int computeSessionID(int, int avatar) { return avatar; } };
struct LLIMModel {
    struct LLIMSession {
        std::set<int> mUnreadOfferNotifications{7, 8};
        int mNumUnread = 3;
        int mParticipantUnreadMessageCount = 3;
    } session;
    int updates = 0;
    static LLIMModel* getInstance() { static LLIMModel model; return &model; }
    LLIMSession* findIMSession(int id) { return id == 1 ? &session : nullptr; }
    void mNewMsgSignal(LLSD& data) {
        assert(data["offer_count_changed"]);
        assert(data["num_unread"] == session.mNumUnread);
        ++updates;
    }
};
struct LLHandlerUtil {
    static bool isCompletedTeleportOffer(const LLNotificationPtr& notice);
    static void decIMMesageCounter(const LLNotificationPtr& notice);
};
''' + completed + decrement + r'''
int main() {
    auto& model = *LLIMModel::getInstance();
    Notification first{7, "TeleportOffered", {}};
    Notification second{8, "TeleportOffered", {}};
    assert(!LLHandlerUtil::isCompletedTeleportOffer(&first));
    first.form.enabled = false;
    assert(LLHandlerUtil::isCompletedTeleportOffer(&first));
    assert(!LLHandlerUtil::isCompletedTeleportOffer(&second));

    // The answer is reposted in chat. Any later cleanup may see it again.
    LLHandlerUtil::decIMMesageCounter(&first);
    LLHandlerUtil::decIMMesageCounter(&first);
    assert(model.updates == 1 && model.session.mNumUnread == 2);
    assert(model.session.mParticipantUnreadMessageCount == 2);
    assert(model.session.mUnreadOfferNotifications.count(second.id) == 1);

    // Reading the conversation clears the offer's unread ownership. A new
    // message that arrives before the old offer expires must keep its count.
    model.session.mUnreadOfferNotifications.clear();
    model.session.mNumUnread = model.session.mParticipantUnreadMessageCount = 1;
    LLHandlerUtil::decIMMesageCounter(&second);
    assert(model.updates == 1 && model.session.mNumUnread == 1);
}
''')

    def test_notification_corridor_respects_compass_and_scaled_gauges(self):
        policy(r'''
#include "llrphudlayout.h"
#include <array>
#include <cassert>
int main()
{
    using namespace RPHudLayout;
    constexpr std::array<std::array<int, 2>, 3> displays{{
        {1920, 1080}, {2560, 1440}, {3840, 2160}
    }};
    for (const auto& display : displays)
    for (const int scale : {100, 125, 150, 200})
    for (const int gaugeScale : {75, 100, 145})
    {
        const int width = display[0] * 100 / scale;
        const int height = display[1] * 100 / scale;
        const int gaugeSize = scaledSize(65, gaugeScale);
        const int gaugeX = width - std::max(44, (gaugeSize + 1) / 2 + 8);
        const Bounds gauge{gaugeX - gaugeSize / 2, height - 14 - gaugeSize,
            gaugeX + (gaugeSize + 1) / 2, height - 14};
        const Bounds compass{width / 2 - 175, height - 88, width / 2 + 175, height};
        const auto zone = notificationZone(width, height, compass.right, gauge.left);
        const Bounds screen{0, 0, width, height};
        assert(screen.contains(zone));
        assert(zone.left >= compass.right + 12);
        assert(zone.right <= gauge.left - 14);
        assert(!zone.overlaps(gauge) && !zone.overlaps(compass));
        assert(zone.width() >= 112 && zone.width() <= 364);
        if (zone.width() >= 310)
        {
            // Three ordinary alerts leave room for the overflow control.
            assert(zone.height() >= 3 * 92 + 3 * 8 + 28);
        }
    }
}
''')

    def test_toolbar_routes_and_theme_tokens(self):
        settings = N / "app_settings"
        registered = {entry.attrib["name"] for entry in ET.parse(settings / "commands.xml").findall("command")}
        layouts = list(settings.glob("toolbars*.xml"))
        self.assertGreater(len(layouts), 1)
        for layout in layouts:
            used = {entry.attrib["name"] for entry in ET.parse(layout).iter("command")}
            self.assertFalse(used - registered - {"voice"}, layout.name)
        manifest = json.loads((settings / "aurexa_theme_manifests.json").read_text(encoding="utf-8"))["themes"]
        names = {entry.attrib["name"] for entry in ET.parse(N / "skins/default/colors.xml").findall("color")}
        for token in ("Surface", "Frame", "Text", "Accent"):
            self.assertIn("AurexaOrbit" + token, names)
        for theme in ("modern", "white_matte", "moonveil", "contact_sheet"):
            with self.subTest(theme=theme):
                for token in ("surface", "frame", "text", "accent"):
                    rgba = manifest[theme]["palette"][token]
                    self.assertEqual(len(rgba), 4)
                    self.assertTrue(all(0 <= channel <= 1 for channel in rgba))
        # Themes with authored button artwork (native premium originals and
        # included-art themes) never draw from button_style; the rest must
        # each have their own.
        authored = set(re.findall(r'\{"([a-z_]+)"', (N.parent / "llui" / "llaelonativeoriginals.h").read_text(encoding="utf-8")))
        authored |= {"night_drive", "porcelain"}
        styles = [tuple(entry["button_style"][key] for key in ("family", "shape", "detail"))
                  for theme, entry in manifest.items() if theme not in authored]
        self.assertEqual(len(styles), len(set(styles)))
        self.assertEqual({style[0] for style in styles}, {"arcane", "holo", "soft_orb", "carbon", "paper_ink"})
        self.assertEqual(manifest["contact_sheet"]["button_style"]["shape"], "ticket")

    def test_action_capacity_with_resizing(self):
        policy(r'''
#include "llrphudlayout.h"
#include <cassert>
#include <initializer_list>
int main()
{
    using namespace RPHudLayout;
    for (int width : {320, 480, 640, 960, 1280, 1920, 2560, 3840})
    for (int size : {24, 32, 40, 48, 56, 64})
    {
        const auto slots = actionCapacity(width, size, 10);
        const auto layout = arrange(width, 540, slots + 1, 138, size);
        assert(slots >= 0 && slots <= 10);
        assert(layout.actionSize == size);
        assert(layout.screen.contains(layout.actions));
        assert(!layout.actions.overlaps(layout.walk));
        assert(!layout.actions.overlaps(layout.chiclets));
        assert(!layout.actions.overlaps(layout.chat));
        assert(!layout.actions.overlaps(layout.toasts));
    }
    assert(actionCapacity(320, 64, 10) < actionCapacity(320, 24, 10));
}
''')

    def test_every_theme_has_its_own_compass_silhouette_and_a_clear_label_area(self):
        manifest = json.loads((N / "app_settings/aurexa_theme_manifests.json").read_text(encoding="utf-8"))
        theme_names = ", ".join(json.dumps(name) for name in manifest["themes"])
        policy(r'''
#include "llrpcompassstyle.h"
#include <cassert>
int main()
{
    using namespace RPCompassStyle;
    constexpr std::string_view themes[] = {''' + theme_names + r'''};
    // Aelo Studio presets also carry outlines, so every theme needs one,
    // not every outline a theme.
    assert(std::size(themes) <= designs.size());
    for (const auto theme : themes)
    {
        const auto& design = forTheme(theme);
        assert(design.theme == theme);
        // Illustrated premium compasses run wider than the dome.
        assert(design.widthPercent >= 75 && design.widthPercent <= 130);
        for (std::size_t i = 0; i < stations.size(); ++i)
        {
            assert(design.roof[i] >= 0 && design.floor[i] <= 100);
            assert(design.roof[i] < design.floor[i]);
        }
        for (const auto& other : designs)
            if (theme != other.theme)
                assert(design.roof != other.roof || design.floor != other.floor);
        // The region and parcel labels occupy this band at the shortest open height.
        for (int x = 22; x <= 78; ++x)
        {
            assert(depthAt(design, design.roof, float(x)) <= 36.f);
            assert(depthAt(design, design.floor, float(x)) >= 77.f);
        }
    }
}
''')

    def test_individual_action_buttons_keep_the_overflow_button_and_clear_other_controls(self):
        policy(r'''
#include "llrphudlayout.h"
#include <cassert>
int main()
{
    using namespace RPHudLayout;
    constexpr std::array<int, 6> sizes{24, 64, 28, 56, 34, 60};
    const auto small = fitActions(245, sizes, 6, 31);
    assert(small.visible == 4 && small.span == 219 && small.height == 64);
    const auto wide = fitActions(1000, sizes, 6, 31);
    assert(wide.visible == 6 && wide.span == 321 && wide.height == 64);
    const auto layout = arrangeRow(1000, 600, wide, 138);
    assert(layout.actions.width() == wide.span && layout.actions.height() == 64);
    assert(layout.screen.contains(layout.actions));
    assert(!layout.actions.overlaps(layout.walk));
    assert(!layout.actions.overlaps(layout.chiclets));
}
''')

    def test_object_dialog_moves_to_the_available_side_and_stays_in_view(self):
        policy(r'''
#include "llrphudlayout.h"
#include <cassert>
int main()
{
    using namespace RPHudLayout;
    constexpr Bounds safe{12, 90, 1908, 1064};
    const auto right = placeObjectDialog(safe, 402, 250, 800, 650, true);
    assert(safe.contains(right) && right.left == 824);
    const auto left = placeObjectDialog(safe, 402, 250, 1830, 130, true);
    assert(safe.contains(left) && left.right == 1806 && left.bottom == safe.bottom);
    const auto center = placeObjectDialog(safe, 402, 250, 0, 0, false);
    assert(safe.contains(center) && center.left + center.right == 1920);
    assert(center.bottom + center.top == safe.bottom + safe.top);
}
''')

    def test_geometry_and_shortcuts(self):
        policy(r'''
#include "llrptopbarpolicy.h"
#include <cassert>
#include <initializer_list>
int main()
{
    using namespace RPTopBarPolicy;
    for (int width : {1920, 3840})
    for (float scale : {1.f, 1.25f, 1.5f, 2.f})
    {
        const int w = int(width / scale);
        const int h = int((width == 1920 ? 1080 : 2160) / scale);
        const auto geometry = layout(w, h, false);
        assert(!geometry.compact && !geometry.tiny);
        assert(9 * geometry.slotGap + geometry.slotSize <= w);
        assert(geometry.wheelRadius * 2 < h);
        assert(geometry.domeWidth + 160 < w);
    }
    const auto narrow = layout(320, 360, false);
    assert(narrow.compact && narrow.tiny);
    assert(9 * narrow.slotGap + narrow.slotSize <= 320);
    assert(narrow.wheelRadius * 2 < 320);
    assert(layout(320, 360, true).domeWidth < narrow.domeWidth);
    for (int key = '1'; key <= '9'; ++key)
    {
        assert(travelSlot(true, true, false, key) == key - '1');
        assert(travelSlot(false, true, false, key) == -1);
        assert(travelSlot(true, false, false, key) == -1);
        assert(travelSlot(true, true, true, key) == -1);
    }
    assert(travelSlot(true, true, false, '0') == -1);
    assert(std::abs(easedHeading(179.f, -179.f, .5f)) == 180.f);
    assert(easedHeading(30.f, 100.f, 1.f) == 100.f);
    assert(unreadBadge(0).empty());
    assert(unreadBadge(99) == "99");
    assert(unreadBadge(100) == "99+");
}
''')


if __name__ == "__main__":
    unittest.main()
