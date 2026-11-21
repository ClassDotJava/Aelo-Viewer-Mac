"""Outfit inclusion semantics and bounded snapshots, compiled independently of GL."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1] / 'source/indra/newview'


class OutfitSelectionAndBudget(unittest.TestCase):
    def test_complete_outfits_share_one_bound_instead_of_the_per_item_limit(self):
        policy(r'''
#include "rprigpreview/llrprigsnapshotpolicy.h"
#include <cassert>
#include <limits>
using namespace RPRigPreview::SnapshotPolicy;
int main() {
    Counts item{};
    assert(reserve(item, perItem, {120000, 360000, 3}));
    assert(!reserve(item, perItem, {60000, 180000, 2}));
    assert(item.vertices == 120000 && item.surfaces == 3);
    Counts scene{10000, 30000, 3};
    Counts body{};
    const auto allowance = remaining(perOutfit, scene);
    assert(reserve(body, allowance, {240000, 720000, 8}));
    assert(reserve(scene, perOutfit, body));
    assert(reserve(scene, perOutfit, {150000, 450000, 10}));
    assert(scene.vertices == perOutfit.vertices);
    assert(!reserve(scene, perOutfit, {1, 3, 1}));
    Counts indices{}, faces{};
    assert(!reserve(indices, perOutfit, {1, perOutfit.indices + 1, 1}));
    assert(!reserve(faces, perOutfit, {1, 3, perOutfit.surfaces + 1}));
    const auto maximum = std::numeric_limits<std::size_t>::max();
    Counts hostile{maximum, maximum, maximum};
    assert(!reserve(hostile, perOutfit, {1, 1, 1}));
    const auto exhausted = remaining(perOutfit, hostile);
    assert(exhausted.vertices == 0 && exhausted.indices == 0 && exhausted.surfaces == 0);
    assert(hiddenLegacyFace(0.f, false));
    assert(hiddenLegacyFace(.01f, false));
    assert(!hiddenLegacyFace(1.f, false));
    assert(!hiddenLegacyFace(0.f, true)); // Do not infer PBR visibility from legacy alpha.
}
''')

    def test_select_all_checks_every_piece_without_changing_the_focused_row(self):
        source = (ROOT / 'llaelooutfitcard.h').read_text(encoding='utf-8')
        method = source[source.index('    void setAllIncluded('):source.index('    void refreshCaption()')]
        policy(r'''
#include <cassert>
#include <vector>
struct LLSD { bool value; explicit LLSD(bool v) : value(v) {} };
struct Cell { bool included = false; void setValue(const LLSD& value) { included = value.value; } };
struct Row { Cell cell; int identity = 0; Cell* getColumn(int column) { assert(column == 0); return &cell; } };
struct LLScrollListCtrl { std::vector<Row*> rows; int focused = 2; auto getAllData() { return rows; } };
struct Floater {
    bool mIncludeNew = false;
    int summaries = 0;
    LLScrollListCtrl list;
    template<class T> T* getChild(const char*) { return &list; }
    void refreshCaption() { ++summaries; }
''' + method + r'''
};
int main() {
    Floater card;
    card.setAllIncluded(true); // The user can choose All while inventory is still loading.
    assert(card.mIncludeNew && card.summaries == 1);
    std::vector<Row> rows(100);
    for (int i = 0; i < 100; ++i) { rows[i].identity = i; card.list.rows.push_back(&rows[i]); }
    card.setAllIncluded(true);
    for (int i = 0; i < 100; ++i) assert(rows[i].cell.included && rows[i].identity == i);
    assert(card.list.focused == 2 && card.summaries == 2);
    card.setAllIncluded(false);
    for (const auto& row : rows) assert(!row.cell.included);
    assert(!card.mIncludeNew && card.list.focused == 2 && card.summaries == 3);
}
''')
        self.assertIn('row["columns"][0]["value"] = mIncludeNew;', source)

    def test_visible_faces_are_checked_before_reserving_and_fallback_is_native(self):
        source = (ROOT / 'rprigpreview/llrprigavatarsnapshot.cpp').read_text(encoding='utf-8')
        self.assertLess(source.index('SnapshotPolicy::hiddenLegacyFace'), source.index('SnapshotPolicy::reserve'))
        capture = (ROOT / 'rpoutfitcards/llrpoutfitcapture.cpp').read_text(encoding='utf-8')
        self.assertIn('SnapshotPolicy::remaining(SnapshotPolicy::perOutfit, used)', capture)
        self.assertIn('LLFloaterReg::showInstance("aelo_photo_studio")', capture)
        xui = ROOT / 'skins/default/xui/en'
        nodes = {n.get('name'): n for n in ET.parse(xui / 'floater_aelo_outfit_card.xml').getroot().iter()}
        previous_end = 360
        minimum = 769
        for name in ('outfit_include', 'outfit_select_all', 'outfit_clear_all', 'outfit_load'):
            node = nodes[name]
            width = int(node.get('width'))
            left = int(node.get('left')) if node.get('left') else minimum + int(node.get('right')) - width
            self.assertGreaterEqual(left, previous_end)
            previous_end = left + width


if __name__ == '__main__':
    unittest.main()
