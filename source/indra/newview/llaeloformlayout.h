#ifndef LL_AELO_FORM_LAYOUT_H
#define LL_AELO_FORM_LAYOUT_H

#include "llpanel.h"
#include "llscrollcontainer.h"
#include "lluictrlfactory.h"

namespace AeloFormLayout
{
inline constexpr S32 scrollbar_width = 16;

inline LLScrollContainer* makeScrollable(LLPanel& panel, const char* name, S32 bottom_padding)
{
    const auto children = *panel.getChildList();
    if (children.empty()) return nullptr;

    LLRect content_rect = panel.getLocalRect();
    for (const LLView* child : children) content_rect.unionWith(child->getRect());
    content_rect.mBottom -= bottom_padding;

    LLPanel::Params content_params;
    content_params.name(std::string(name) + "_content");
    content_params.rect(LLRect(0, content_rect.getHeight(), content_rect.getWidth(), 0));
    auto* content = LLUICtrlFactory::create<LLPanel>(content_params);
    content->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
    content->setDefaultTabGroup(panel.getDefaultTabGroup());
    const auto tab_order = panel.getTabOrder();
    for (auto child = children.rbegin(); child != children.rend(); ++child)
    {
        (*child)->translate(-content_rect.mLeft, -content_rect.mBottom);
        const auto tab = tab_order.find(*child);
        content->addChild(*child, tab == tab_order.end() ? 0 : tab->second);
    }

    LLScrollContainer::Params scroll_params;
    scroll_params.name(std::string(name) + "_scroll");
    scroll_params.rect(panel.getLocalRect());
    scroll_params.border_visible(false);
    scroll_params.keep_scroll_pos(true);
    scroll_params.size(scrollbar_width);
    auto* scroll = LLUICtrlFactory::create<LLScrollContainer>(scroll_params);
    scroll->setFollows(FOLLOWS_ALL);
    scroll->addChild(content);
    panel.addChild(scroll);
    return scroll;
}

inline LLScrollContainer* makeScrollable(LLPanel& panel, const char* name)
{
    return makeScrollable(panel, name, 0);
}
}

#endif
