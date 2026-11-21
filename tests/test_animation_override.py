"""Exercise AO timing, retry limits and editor layout without building the viewer."""
import unittest
from xml.etree import ElementTree as ET

from test_contact_ui_083 import NV, compile_run


class AnimationOverride(unittest.TestCase):
    def test_stands_survive_signal_gaps_and_animation_failures(self):
        compile_run(r'''
#include "llaurexaaopolicy.h"
#include <cassert>

int main()
{
    using namespace AurexaAO;
    // A short signal gap at rest preserves the stand, but movement and
    // furniture must take precedence immediately.
    assert(holdStanding(true, false, true, .2));
    assert(!holdStanding(true, false, true, .5));
    assert(!holdStanding(false, false, true, .2));
    assert(!holdStanding(true, true, true, .2));
    assert(!holdStanding(true, false, false, .2));
    assert(chooseState({"Standing", "Walking"}, false, false, false) == "Walking");
    assert(chooseState({"Standing"}, true, false, false).empty());
    assert(chooseState({"Standing"}, false, true, true).empty());
    assert(!repeatable("Landing") && !repeatable("Sitting") && repeatable("Standing"));

    PlaybackRecovery playback;
    playback.start(10.);
    assert(!playback.observe(12.9, false, true, false));
    assert(playback.observe(13., false, true, false));
    assert(!playback.observe(13.9, false, true, false));
    for (double retry : {14., 17., 24., 39., 69., 99.})
        assert(playback.observe(retry, false, true, false));
    assert(!playback.observe(100., false, true, false));
    assert(!playback.observe(140., false, false, false)); // no external restart
    assert(!playback.observe(141., true, true, false));
    assert(!playback.observe(142., true, true, false));   // sustained playback resets backoff
    assert(!playback.observe(142.5, false, true, false));
    assert(playback.observe(142.8, false, true, false));
    assert(playback.failures == 1);

    playback.start(200.);
    assert(!playback.observe(202., true, true, true));
    assert(playback.played);
    assert(playback.observe(202.2, false, true, true));    // short non-looping stand

    assert(firestormState("Standing:CT30") == "Standing");
    assert(randomIndex(0, 2, 0) == 1 && cycleIndex(1, 2, false) == 0);
}
''')

    def test_retry_control_fits_the_set_panel(self):
        floater = ET.parse(NV / 'skins/default/xui/en/floater_aurexa_ao.xml').getroot()
        find = lambda name: floater.find(f"./*[@name='{name}']")
        bottom = lambda item: int(item.attrib['top']) + int(item.attrib['height'])
        retry = find('retry_links')
        self.assertLessEqual(bottom(find('import_firestorm')), int(retry.attrib['top']))
        self.assertLessEqual(bottom(retry), int(find('set_guide').attrib['top']))
        self.assertLessEqual(bottom(find('set_guide')), bottom(find('set_card')))
