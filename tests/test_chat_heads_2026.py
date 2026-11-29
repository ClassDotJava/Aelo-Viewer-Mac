"""Chat bubble rules and wiring. Never builds a viewer."""
import pathlib
import unittest
from test_contact_ui_083 import compile_run

NV = pathlib.Path(__file__).resolve().parents[1] / 'source' / 'indra' / 'newview'


class ChatHeads(unittest.TestCase):
    def test_order_counts_and_preview(self):
        compile_run(r'''
#include "llaelochatheadspolicy.h"
#include <cassert>
#include <string>
using namespace AeloChatHeads;
using H = Head<int>;
H msg(int session, int unread = 0) { H h; h.session = session; h.unread = unread; return h; }
int main(){
 std::vector<H> heads;
 arrive(heads, msg(1));
 arrive(heads, msg(2));
 assert(heads.size() == 2 && heads[0].session == 2 && heads[1].session == 1);
 // A new message from an older conversation moves it to the top and counts up.
 arrive(heads, msg(1));
 assert(heads[0].session == 1 && heads[0].unread == 2 && heads.size() == 2);
 // The model's own unread count wins when it is higher.
 arrive(heads, msg(2, 7));
 assert(heads[0].session == 2 && heads[0].unread == 7);
 remove(heads, 2);
 assert(heads.size() == 1 && heads[0].session == 1);
 for (int i = 10; i < 50; ++i) arrive(heads, msg(i), 24);
 assert(heads.size() == 24);
 // Six spots: five bubbles and a "+N" once there are more than six.
 assert(shownCount(3) == 3 && hiddenCount(3) == 0);
 assert(shownCount(6) == 6 && hiddenCount(6) == 0);
 assert(shownCount(9) == 5 && hiddenCount(9) == 4);
 // Preview: one line, folded spaces, cut on a character boundary.
 assert(previewLine("  hi\n\nthere  ") == "hi there");
 const std::string longText(200, 'a');
 const std::string cut = previewLine(longText, 10);
 assert(cut.size() == 13 && cut.substr(0, 10) == std::string(10, 'a'));
 assert(previewLine("\xC3\xA9\xC3\xA9\xC3\xA9", 3) == "\xC3\xA9\xE2\x80\xA6");
}
''')

    def test_bubbles_spring_with_a_bounce_and_settle(self):
        compile_run(r'''
#include "llaelochatheadspolicy.h"
#include <cassert>
#include <cmath>
using namespace AeloChatHeads;
int main(){
 // The bouncy scale spring: from a small pop it overshoots past full size, then settles.
 Spring s; s.snap(.35f);
 float peak = 0.f;
 for (int i = 0; i < 120; ++i) { s.step(1.f, 1.f / 60.f, 420.f, 15.f); peak = std::max(peak, s.value); }
 assert(peak > 1.04f && peak < 1.35f);
 assert(std::abs(s.value - 1.f) < .01f);
 // The same motion at 30 and 144 frames a second ends in the same place.
 Spring a, b; a.snap(0.f); b.snap(0.f);
 for (int i = 0; i < 30; ++i) a.step(1.f, 1.f / 30.f);
 for (int i = 0; i < 144; ++i) b.step(1.f, 1.f / 144.f);
 assert(std::abs(a.value - b.value) < .02f);
 // A long hitch cannot fling it.
 Spring c; c.snap(0.f); c.step(1.f, 5.f);
 assert(std::abs(c.value) < 2.f);
 assert((Spring{1.f, 0.f}.settled(1.f)));
}
''')

    def test_wired_into_the_viewer(self):
        window = (NV / 'llviewerwindow.cpp').read_text(encoding='utf-8')
        self.assertIn('AeloChatHeads::update();', window)
        cmake = (NV / 'CMakeLists.txt').read_text(encoding='utf-8')
        self.assertIn('llaelochatheads.cpp', cmake)
        settings = (NV / 'app_settings' / 'settings.xml').read_text(encoding='utf-8')
        for key in ('AeloChatHeads', 'AeloChatHeadsSide', 'AeloChatHeadsY'):
            self.assertIn('<key>%s</key>' % key, settings)
        source = (NV / 'llaelochatheads.cpp').read_text(encoding='utf-8')
        self.assertIn('addNewMsgCallback', source)
        self.assertIn('addNoUnreadMsgsCallback', source)
        self.assertIn('showConversation', source)
        # The upper-right pop-up steps aside while the bubbles show the message.
        im = (NV / 'llimview.cpp').read_text(encoding='utf-8')
        self.assertIn('!AeloChatHeads::replacesToasts()', im)
        self.assertIn('AeloChatHeadsHideToasts', source)
        self.assertIn('<key>AeloChatHeadsHideToasts</key>', settings)

    def test_chat_media_plays_smoothly(self):
        history = (NV / 'llchathistory.cpp').read_text(encoding='utf-8')
        card = history.split('class AeloChatMediaCard', 1)[1].split('class AurexaHistoryBubble', 1)[0]
        # Frames switch textures instead of re-uploading; the picture glides to its shape.
        self.assertIn('mGif->textures[frame]', card)
        self.assertIn('LLRect pictureRect() const', card)
        self.assertNotIn('gifRect(mGif ? mGif->aspect : 4.f / 3.f)', card)
        # Web players are covered until they have loaded, and are not stopped the
        # first frame they leave view.
        self.assertIn('drawBrowserCover', card)
        self.assertIn('mOutSince', card)

    def test_chat_list_rail_and_switcher_are_wired(self):
        container = (NV / 'llfloaterimcontainer.cpp').read_text(encoding='utf-8')
        self.assertIn('LLPanelAeloConversations::create(true)', container)
        self.assertIn('collapse = !aeloRail();', container)
        people = (NV / 'llfloateraelopeople.cpp').read_text(encoding='utf-8')
        self.assertIn('"PINNED"', people)
        self.assertIn('AeloPinnedChats', people)
        self.assertIn('aelo_chat_switcher', people)
        registry = (NV / 'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        self.assertIn('"aelo_chat_switcher"', registry)
        menu = (NV / 'skins' / 'default' / 'xui' / 'en' / 'menu_viewer.xml').read_text(encoding='utf-8')
        self.assertIn('parameter="aelo_chat_switcher"', menu)
        self.assertEqual(menu.count('shortcut="control|J"'), 1)
        for key in ('AeloChatRail',):
            self.assertIn('<key>%s</key>' % key, (NV / 'app_settings' / 'settings.xml').read_text(encoding='utf-8'))
        self.assertIn('<key>AeloPinnedChats</key>', (NV / 'app_settings' / 'settings_per_account.xml').read_text(encoding='utf-8'))

    def test_edit_studio_never_parks_controls_off_screen(self):
        build = (NV / 'llaelobuildtools.h').read_text(encoding='utf-8')
        self.assertNotIn('-1000, -1000', build)
        self.assertNotIn('place(mRadioGroupEdit, -300', build)
        self.assertIn('parkStrays();', build)


if __name__ == '__main__':
    unittest.main()
