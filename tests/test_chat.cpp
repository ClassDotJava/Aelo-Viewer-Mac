#include "llaurexachatpolicy.h"
#include <cassert>
#include <iostream>

int main()
{
    using AurexaChat::Presentation;
    using AurexaChat::showPopup;
    // Closing an expanded window leaves its expanded flag set. It must still
    // show new messages on the side because the history is no longer visible.
    Presentation closed;
    assert(showPopup(closed, "toast"));
    Presentation open = closed;
    open.history_in_visible_chain = true;
    assert(!showPopup(open, "toast"));
    auto minimized = open; minimized.minimized = true;
    assert(showPopup(minimized, "toast"));
    auto host_minimized = open; host_minimized.host_minimized = true;
    assert(showPopup(host_minimized, "toast"));
    auto other_tab = open; other_tab.selected = false;
    assert(showPopup(other_tab, "toast"));
    auto collapsed = open; collapsed.expanded = false;
    assert(showPopup(collapsed, "toast"));
    auto covered = open; covered.obscured = true;
    assert(showPopup(covered, "toast"));
    // Collapsing chat previously bypassed notification and DND suppression.
    // Exercise every hidden state with the preference off and channel blocked.
    for (const auto& state : {closed, minimized, host_minimized, other_tab, collapsed, covered})
    {
        for (const auto* preference : {"noaction", "flash", "openconversations"})
            assert(!showPopup(state, preference));
        auto dnd = state; dnd.do_not_disturb = true;
        assert(!AurexaChat::channelAllowsPopups(dnd));
        assert(!showPopup(dnd, "toast"));
        auto disabled = state; disabled.channel_enabled = false;
        assert(!showPopup(disabled, "toast"));
        auto destroyed = state; destroyed.channel_available = false;
        assert(!AurexaChat::channelAllowsPopups(destroyed));
        assert(!showPopup(destroyed, "toast"));
    }
    // Receiving further messages while closed never requires reopening chat.
    assert(showPopup(closed, "toast"));
    assert(showPopup(closed, "toast"));
    std::cout << "PASS closed, minimized, hosted, inactive, collapsed and obscured chat; notification choices, DND and destroyed channels.\n";
}
