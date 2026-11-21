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
        self.assertIn('getChild<LLComboBox>("outfit_audience")->setValue("private")', source)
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

    def test_account_header_and_drawer_rows_have_spacing_at_minimum_width(self):
        root = ET.parse(XUI / 'floater_aelo_outfit_catalog.xml').getroot()
        nodes = {node.get('name'): node for node in root.iter()}
        width = int(root.get('min_width'))
        def horizontal(node):
            size = int(node.get('width'))
            left = int(node.get('left')) if node.get('left') else width + int(node.get('right')) - size
            return left, left + size
        self.assertLessEqual(horizontal(nodes['my_uploads'])[1], horizontal(nodes['sign_in'])[0])
        self.assertLessEqual(int(nodes['auth_state'].get('top')) + int(nodes['auth_state'].get('height')), int(nodes['query'].get('top')))
        for above, below in (('detail_credit', 'card_state'), ('card_state', 'preview'), ('preview', 'left'), ('pieces', 'buy')):
            self.assertLessEqual(int(nodes[above].get('top')) + int(nodes[above].get('height')), int(nodes[below].get('top')))

    def test_publish_action_stays_outside_the_scrolling_drawer(self):
        root = ET.parse(XUI / 'floater_aelo_outfit_catalog.xml').getroot()
        publish = root.find('./button[@name="submit"]')
        self.assertIsNotNone(publish)
        drawer = root.find('./scroll_container[@name="drawer"]')
        self.assertIsNone(drawer.find('.//*[@name="submit"]'))
        publish_bottom = -int(publish.get('bottom'))
        publish_top = publish_bottom + int(publish.get('height'))
        self.assertGreaterEqual(-int(drawer.get('bottom')), publish_top + 8)
        create = root.find('./button[@name="create"]')
        self.assertGreaterEqual(publish_bottom, -int(create.get('bottom')) + int(create.get('height')) + 8)
        detail = drawer.find('./panel[@name="detail"]')
        for node in detail:
            if node.get('top') and node.get('height'):
                self.assertLessEqual(int(node.get('top')) + int(node.get('height')), int(detail.get('height')), node.get('name'))
        source = (ROOT / 'rpoutfitcatalog/llrpoutfitcatalog.cpp').read_text(encoding='utf-8')
        self.assertNotIn('Approve & publish', source)
        self.assertNotIn('category->add("Review queue"', source)
        self.assertIn('Awaiting website review', source)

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
