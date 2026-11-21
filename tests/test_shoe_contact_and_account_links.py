"""Regressions for the Orbit entry point and Chrome's scoped account handoff."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'source/indra/newview'
XUI = SOURCE / 'skins/default/xui/en'


class ShoeContactAndAccountLinks(unittest.TestCase):
    def test_shoe_settings_have_one_visible_owner(self):
        keys = {'AurexaFootwearDetection', 'AurexaAutoShoeHeight', 'AurexaShoeBias',
                'AurexaShoeMaxOffset', 'AurexaShoeSmoothing'}
        found = {key: [] for key in keys}
        for resource in XUI.glob('*.xml'):
            for node in ET.parse(resource).getroot().iter():
                if node.get('control_name') in keys:
                    found[node.get('control_name')].append(resource.name)
        for key, owners in found.items():
            self.assertEqual(owners, ['floater_aelo_shoe_contact.xml'], key)
        for name in ('floater_aurexa_tools.xml', 'floater_aurexa_avatar_tools.xml',
                     'floater_aurexa_decorate.xml', 'floater_aurexa_experience.xml'):
            nodes = ET.parse(XUI / name).getroot().iter()
            self.assertFalse(any(node.get('name') in ('auto_shoes', 'shoe_status', 'snap_ground', 'footwear_details')
                                 for node in nodes), name)
        orbit = (SOURCE / 'llrptopbar.cpp').read_text(encoding='utf8')
        menu = orbit[orbit.index('case Page::Menu:'):orbit.index('case Page::Classic:')]
        self.assertIn('floater("Shoe Contact","aelo_shoe_contact")', menu)
        tools = (SOURCE / 'llrptoolcatalog.h').read_text(encoding='utf8')
        self.assertIn('Tool{"aelo_shoe_contact", "Shoe Contact"', tools)

    def test_external_account_commands_are_narrowly_scoped(self):
        policy(r'''
#include "llaeloaccountlinkpolicy.h"
#include <cassert>
using namespace AeloAccountLinkPolicy;
int main() {
    assert(externalAction("proof","external",false,3,true,false,true,"ABCD234567"));
    assert(externalAction("connect","external",false,3,true,true,true,"abcd234567890123456789"));
    assert(!externalAction("proof","navigated",false,3,true,false,true,"ABCD234567"));
    assert(!externalAction("proof","external",true,3,true,false,true,"ABCD234567"));
    assert(!externalAction("proof","external",false,2,true,false,true,"ABCD234567"));
    assert(!externalAction("proof","external",false,3,false,false,true,"ABCD234567"));
    assert(!externalAction("proof","external",false,3,true,false,false,"ABCD234567"));
    assert(!externalAction("proof","external",false,3,true,false,true,"ABCD0/4567"));
    assert(!externalAction("connect","external",false,3,true,false,true,"abcd234567890123456789"));
    assert(!externalAction("connect","external",false,3,true,true,true,"short"));
    assert(!externalAction("buy","external",false,3,true,true,true,"abcd234567890123456789"));
    assert(!externalAction("equip","external",false,3,true,true,true,"abcd234567890123456789"));
    assert(!externalAction("logout","external",false,3,true,true,true,"abcd234567890123456789"));
}
''')
