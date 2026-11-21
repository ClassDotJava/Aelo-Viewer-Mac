"""Check the native order commit with stale, duplicate and restricted links."""
from pathlib import Path
import unittest

from test_roleplay_stickers_083 import policy


class OutfitReorder(unittest.TestCase):
    def test_validation_precedes_the_first_native_mutation(self):
        source = Path(__file__).resolve().parents[1] / 'source/indra/newview/llappearancemgr.cpp'
        text = source.read_text(encoding='utf-8')
        start = text.index('bool LLAppearanceMgr::reorderWearableGroup(')
        group = text[start:text.index('void LLAppearanceMgr::persistWearableOrder(', start)]
        policy(r'''
#include <algorithm>
#include <cassert>
#include <string>
#include <vector>
using S32 = int;
using U32 = unsigned;
using LLUUID = int;
using uuid_vec_t = std::vector<LLUUID>;
namespace LLWearableType { enum EType { Tattoo, Jacket }; }
namespace LLAssetType { enum EType { AT_CLOTHING }; }
struct LLViewerInventoryItem {
    int id;
    int wearable;
    LLWearableType::EType type;
    bool isLink = true;
    bool inCof = true;
    bool getIsLinkType() const { return isLink; }
    LLAssetType::EType getType() const { return LLAssetType::AT_CLOTHING; }
    LLWearableType::EType getWearableType() const { return type; }
};
struct Inventory {
    std::vector<LLViewerInventoryItem> links;
    LLViewerInventoryItem* getItem(int id) {
        for (auto& link : links) if (link.id == id) return &link;
        return nullptr;
    }
    bool isObjectDescendentOf(int id, int parent) { return parent == 7 && getItem(id)->inCof; }
} gInventory;
struct Wearables {
    std::vector<LLUUID> ids;
    int moves = 0;
    U32 getWearableCount(LLWearableType::EType) const { return U32(ids.size()); }
    S32 getWearableIdxFromItem(LLViewerInventoryItem* item) const {
        auto pos = std::find(ids.begin(), ids.end(), item->wearable);
        return pos == ids.end() ? -1 : S32(pos - ids.begin());
    }
    bool moveWearableToIndex(LLViewerInventoryItem* item, U32 index) {
        const auto pos = getWearableIdxFromItem(item);
        if (pos < 0) return false;
        ids.erase(ids.begin() + pos);
        ids.insert(ids.begin() + index, item->wearable);
        ++moves;
        return true;
    }
} gAgentWearables;
namespace AurexaRPWardrobe {
    bool unlocked = false;
    bool allowAll() { return unlocked; }
}
struct LLAppearanceMgr {
    int changes = 0;
    LLUUID getCOF() const { return 7; }
    void persistWearableOrder(LLWearableType::EType) { ++changes; }
    bool reorderWearableGroup(LLWearableType::EType, const uuid_vec_t&);
};
''' + group + r'''
int main() {
    using enum LLWearableType::EType;
    gInventory.links = {{1,101,Tattoo},{2,102,Tattoo},{3,103,Tattoo},{4,102,Tattoo},
                        {5,102,Jacket},{6,102,Tattoo,true,false},{7,102,Tattoo,false,true},
                        {8,104,Tattoo}};
    gAgentWearables.ids = {101,102,103};
    LLAppearanceMgr appearance;
    assert(!appearance.reorderWearableGroup(Tattoo,{1,2,3}));
    AurexaRPWardrobe::unlocked = true;
    for (int replacement : {1,4,5,6,7,8,9}) {
        const uuid_vec_t order{replacement == 4 ? 2 : 1, replacement, 3};
        assert(!appearance.reorderWearableGroup(Tattoo,order));
    }
    assert(gAgentWearables.moves == 0);
    assert(appearance.changes == 0);
    assert(appearance.reorderWearableGroup(Tattoo,{1,2,3}));
    assert((gAgentWearables.ids == std::vector<LLUUID>{103,102,101}));
    assert(appearance.changes == 1);
}
''', standard='c++20')
