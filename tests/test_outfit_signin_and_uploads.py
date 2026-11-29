"""Native upload/sign-in resource contracts. Does not invoke a C++ compiler or viewer build."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / 'source/indra/newview'
XUI = ROOT / 'skins/default/xui/en'


class OutfitSignInAndUploads(unittest.TestCase):
    def test_auth_status_and_upload_destination_have_native_controls(self):
        for filename, layout in (('rpoutfitcatalog/llrpoutfitcatalog.cpp', 'floater_aelo_outfit_catalog.xml'),
                                 ('llaelooutfitcard.h', 'floater_aelo_outfit_card.xml')):
            source = (ROOT / filename).read_text(encoding='utf-8')
            nodes = {node.get('name') for node in ET.parse(XUI / layout).getroot().iter()}
            required = set(re.findall(r'getChild<[^>]+>\("([^"]+)"\)', source))
            required.update(re.findall(r'\bbind\("([^"]+)"', source))
            self.assertFalse(required - nodes, (layout, required - nodes))
        catalog = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        self.assertIn('page["account_avatar"].asString()!=gAgent.getID().asString()', catalog)
        self.assertIn('if(Policy::signingIn(mSignIn)||mSignIn==Policy::SignIn::SignedIn)return;', catalog)
        self.assertIn('if(mSignIn!=Policy::SignIn::Waiting)return;', catalog)
        self.assertIn('mAuth!=auth', catalog)
        self.assertIn('requestToken != self->mToken', catalog)
        self.assertIn('state=="authorization_pending"||state=="slow_down"', catalog)
        editor = (ROOT / 'llaelooutfitcard.h').read_text(encoding='utf-8')
        self.assertIn('RPOutfitCatalog::openMyUploads(mHostedCode)', editor)
        self.assertIn('Upload succeeded · Code ', editor)

    def test_public_submission_is_explicit_and_private_remains_the_default(self):
        source = (ROOT / 'llaelooutfitcard.h').read_text(encoding='utf-8')
        self.assertIn('mAudience = "private";', source)
        self.assertIn('getChild<LLCheckBoxCtrl>("outfit_consent")->setValue(false)', source)
        notifications = ET.parse(XUI / 'notifications.xml').getroot()
        dialog = notifications.find('.//*[@name="AeloOutfitSubmitCatalog"]')
        self.assertIsNotNone(dialog)
        buttons = {node.get('name'): node for node in dialog.iter('button')}
        self.assertEqual(buttons['Cancel'].get('default'), 'true')
        self.assertIn('After approval', ''.join(dialog.itertext()))
        proof = (ROOT / 'llaurexashopaccount.cpp').read_text(encoding='utf-8')
        callback = proof[proof.index('void AurexaShopAccount::sendProof('):]
        self.assertIn('outcome["status"]="cancelled"', callback)
        self.assertIn('outcome["status"]="confirmation_required"', callback)
        self.assertIn('outcome["status"]="sent"', callback)
        refresh = proof[proof.index('void AurexaShopAccount::refresh()'):proof.index('void AurexaShopAccount::update()')]
        self.assertLess(refresh.index('if(sessionToken!=requestedToken)'), refresh.index('if(value.has("error"))'))

    def test_catalog_columns_have_room_at_minimum_size(self):
        root = ET.parse(XUI / 'floater_aelo_outfit_catalog.xml').getroot()
        width = int(root.get('min_width'))
        # Collections 206 + gutter 18, the look's panel 380 + gutter 18: two tiles of 200 must fit.
        self.assertGreaterEqual(width - 224 - 398, 400)
        card = ET.parse(XUI / 'floater_aelo_outfit_card.xml').getroot()
        # Pieces list runs from below the header to y=380: at least three rows of 50.
        self.assertGreaterEqual(int(card.get('min_height')) - 124 - 380, 150)
        source = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        self.assertIn('void Catalog::place()', source)
        self.assertIn('if (visible.mBottom <= 260) { mBack.push_back(mCursor); mCursor = mNextCursor; browse(false, true); }', source)

    def test_publish_and_owner_actions_stay_out_of_overlays(self):
        root = ET.parse(XUI / 'floater_aelo_outfit_catalog.xml').getroot()
        self.assertIsNotNone(root.find('./button[@name="submit"]'))
        for overlay in ('filters_panel', 'report_panel'):
            panel = root.find('./panel[@name="%s"]' % overlay)
            self.assertIsNotNone(panel)
            for name in ('submit', 'delete', 'unpublish', 'create'):
                self.assertIsNone(panel.find('.//*[@name="%s"]' % name))
        source = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        self.assertNotIn('Approve & publish', source)
        self.assertNotIn('category->add("Review queue"', source)
        self.assertIn('Awaiting website review', source)
        self.assertIn('Click Delete again to permanently remove', source)

    def test_photos_fit_inside_current_control_bounds_without_moving_controls(self):
        source = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        poster = source[source.index('class Poster :'):source.index('bool localBlocked(')]
        self.assertIn('const auto box=getLocalRect()', poster)
        self.assertIn('image->draw(LLRect(', poster)
        self.assertIn('preview.follows.flags=FOLLOWS_LEFT|FOLLOWS_TOP', source)
        image = source[source.index('void Catalog::image('):source.index('void Catalog::images()')]
        self.assertNotIn('setShape', image)
        self.assertNotIn('mPreviewBox', source)
        self.assertNotIn('mImageBoxes', source)


if __name__ == '__main__':
    unittest.main()
