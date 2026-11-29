"""Check the new XUI resources and destination coordinate validation."""

import unittest
import xml.etree.ElementTree as ET

from test_contact_ui_083 import NV, compile_run


XUI = NV / "skins/default/xui/en"


def xui(name):
    return ET.parse(XUI / name).getroot()


class ViewerWorkstreams(unittest.TestCase):
    def test_preferences_keep_native_panels_and_inventory_bindings(self):
        classic = xui("floater_preferences.xml").find("tab_container")
        current = xui("floater_aelo_preferences.xml").find("tab_container")
        # Every classic tab stays, in order; Aelo adds its own tabs between them.
        aelo_only = {"aelo_avatar_loading", "aelo_poses", "aelo_chat_media", "aelo_rlv"}
        self.assertEqual([p.attrib["name"] for p in classic],
                         [p.attrib["name"] for p in current if p.attrib["name"] not in aelo_only])
        original = xui("panel_preferences_aurexa_inventory.xml")
        current = xui("panel_aelo_preferences_inventory.xml")
        bindings = lambda panel: {
            (node.attrib["name"], node.attrib["control_name"])
            for node in panel.iter() if "control_name" in node.attrib
        }
        self.assertEqual(bindings(original), bindings(current))
        self.assertEqual(len(bindings(current)), 16)
        self.assertIsNotNone(current.find("./scroll_container/panel"))
        self.assertIsNotNone(xui("floater_aelo_preferences.xml").find("./button[@name='reset_current_defaults']"))

    def test_landmark_and_rlv_views_have_review_controls(self):
        go = xui("floater_aelo_go_to.xml")
        self.assertIsNotNone(go.find("./line_editor[@name='landmark_search']"))
        self.assertIsNotNone(go.find("./scroll_list[@name='landmark_results']"))
        self.assertEqual(go.find("./button[@name='preview_landmark']").attrib["enabled"], "false")
        preferences = xui("panel_aelo_preferences_rlv.xml")
        self.assertIsNotNone(preferences.find("./button[@name='rlv_open_controls']"))
        notifications = xui("notifications.xml")
        for name, default in (("AeloRLVEnable", "cancel"), ("AeloRLVObjectApproval", "block")):
            self.assertEqual(notifications.find(f"./notification[@name='{name}']/form/button[@default='true']").attrib["name"], default)

    def test_destination_and_purchase_start_disabled(self):
        cases = {
            "floater_aelo_go_to.xml": ("travel", "destination_map", "save_destination"),
            "floater_aelo_land_estate.xml": ("buy_land", "buy_for_group"),
        }
        for filename, buttons in cases.items():
            with self.subTest(filename=filename):
                root = xui(filename)
                for name in buttons:
                    self.assertEqual(root.find(f"./button[@name='{name}']").attrib["enabled"], "false")
                self.assertEqual(root.attrib["can_resize"], "true")

    def test_strict_coordinate_parsing(self):
        source = (NV / "llaelogoto.h").read_text(encoding="utf-8")
        start = source.index("    static bool parseCoordinate(")
        end = source.index("    void resolve()", start)
        compile_run("""
#include <cassert>
#include <cctype>
#include <cmath>
#include <locale>
#include <sstream>
#include <string>
using F32 = float;
""" + source[start:end] + """
int main()
{
    float position = -1.f;
    assert(parseCoordinate("0", position) && position == 0.f);
    assert(parseCoordinate("255.5", position) && position == 255.5f);
    assert(parseCoordinate("4096", position) && position == 4096.f);
    for (const char* invalid : {"", "nan", "inf", "-1", "+1", "1e2", "1.2.3",
                                " 12", "12 ", "10000000000000000", "128oops"})
        assert(!parseCoordinate(invalid, position));
    assert(validEscapes("Fixture%20Region/%38"));
    assert(!validEscapes("Fixture%2"));
    assert(!validEscapes("Fixture%qq"));
    assert(!validEscapes("Fixture%"));
}
""")

    def test_land_sale_match_rejects_stale_review(self):
        source = (NV / "llaelolandestate.h").read_text(encoding="utf-8")
        start = source.index("    bool matchesSale(")
        end = source.index("    void finishSelection", start)
        compile_run("""
#include <cassert>
#include <initializer_list>
struct LLParcel
{
    bool sale = true;
    int id = 12, owner = 21, price = 42, area = 512, buyer = 7;
    bool getForSale() const { return sale; }
    int getLocalID() const { return id; }
    int getOwnerID() const { return owner; }
    int getSalePrice() const { return price; }
    int getArea() const { return area; }
    int getAuthorizedBuyerID() const { return buyer; }
};
struct Review
{
    int mParcel = 12, mOwner = 21, mPrice = 42, mArea = 512, mAuthorized = 7;
""" + source[start:end] + """
};
int main()
{
    const Review review;
    LLParcel parcel;
    assert(review.matchesSale(&parcel));
    assert(!review.matchesSale(nullptr));
    parcel.sale = false;
    assert(!review.matchesSale(&parcel));
    for (int LLParcel::* member : {&LLParcel::id, &LLParcel::owner, &LLParcel::price,
                                  &LLParcel::area, &LLParcel::buyer})
    {
        parcel = {};
        ++(parcel.*member);
        assert(!review.matchesSale(&parcel));
    }
}
""")


if __name__ == "__main__":
    unittest.main()
