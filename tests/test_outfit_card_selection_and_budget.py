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
    assert(reserve(item, perItem, {500000, 1500000, 3}));
    assert(!reserve(item, perItem, {150000, 450000, 2}));
    assert(item.vertices == 500000 && item.surfaces == 3);
    Counts scene{10000, 30000, 3};
    Counts body{};
    const auto allowance = remaining(perOutfit, scene);
    assert(reserve(body, allowance, {990000, 2970000, 8}));
    assert(reserve(scene, perOutfit, body));
    assert(reserve(scene, perOutfit, {600000, 1800000, 10}));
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

    def test_pieces_are_found_automatically_with_their_source(self):
        source = (ROOT / 'llaelooutfitcard.h').read_text(encoding='utf-8')
        # Body parts start switched off; only switched-on pieces are published.
        self.assertIn('piece.included = type != LLAssetType::AT_BODYPART;', source)
        self.assertIn('if (piece == mPieces.end() || !piece->second.included) continue;', source)
        # Store found from a Marketplace link or the landmark that came with it;
        # never from the contents of system folders like Clothing.
        self.assertIn('marketplaceIn(item->getDescription())', source)
        self.assertIn('sibling->getType() == LLAssetType::AT_LANDMARK', source)
        self.assertIn('parent->getPreferredType() != LLFolderType::FT_NONE', source)
        self.assertIn('if (found->second.link.empty() && storeLink(slurl))', source)
        # Without a store, the creator's name is published so people can find it.
        self.assertIn('row["creator"] = utf8str_truncate(piece.creatorName, 80);', source)
        self.assertIn('"Made by " + creator', source)
        # Folder links in the current outfit are not pieces.
        self.assertIn('link->getActualType() == LLAssetType::AT_LINK_FOLDER', source)

    def test_visible_faces_are_checked_before_reserving_and_fallback_is_native(self):
        source = (ROOT / 'rprigpreview/llrprigavatarsnapshot.cpp').read_text(encoding='utf-8')
        self.assertLess(source.index('SnapshotPolicy::hiddenLegacyFace'), source.index('SnapshotPolicy::reserve'))
        capture = (ROOT / 'rpoutfitcards/llrpoutfitcapture.cpp').read_text(encoding='utf-8')
        self.assertIn('SnapshotPolicy::remaining(SnapshotPolicy::perOutfit, used)', capture)
        self.assertIn('LLFloaterReg::showInstance("aelo_photo_studio")', capture)
        xui = ROOT / 'skins/default/xui/en'
        nodes = {n.get('name'): n for n in ET.parse(xui / 'floater_aelo_outfit_card.xml').getroot().iter()}
        for name in ('outfit_capture', 'outfit_photo', 'outfit_load', 'outfit_title', 'aud_private', 'aud_friends',
                     'aud_public', 'outfit_consent', 'outfit_publish', 'outfit_secondary', 'metadata_panel'):
            self.assertIn(name, nodes)


if __name__ == '__main__':
    unittest.main()
