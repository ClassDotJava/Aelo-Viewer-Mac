/** Local, data-only Orbit HUD packs. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once

#include "llaurexacomponents.h"
#include "llrpcompassstyle.h"

#include <string>
#include <vector>

namespace AeloHudPack
{
enum class Art { Dock, Button, Hover, Selected, Compass, Drawer, Status, Window, Wallpaper, Count };
enum class Motion { None, Glint, Embers, Ripple };
struct Listing { std::string id, name; };
struct ShopListing
{
    std::string id, name;
    int price = 0;
    bool owned = false;
};
struct Design
{
    RPCompassStyle::Design compass = RPCompassStyle::designs.front();
    LLColor4 surface, raised, edge, text, accent;
    AurexaProfileDraw::Shape button = AurexaProfileDraw::Shape::Round;
    AurexaProfileDraw::Shape dock = AurexaProfileDraw::Shape::Round;
    // -1, 0, 1 align to the safe area's left, center, or right.
    int align = 0, compassAlign = 0, gap = 4, arc = 0, split = 0, inset = 8, radius = 9;
    Motion motion = Motion::None;
    int period = 5;
};

std::string folder();
void scan();
bool loading();
unsigned catalogRevision();
const std::vector<Listing>& catalog();
const std::vector<ShopListing>& shopCatalog();
unsigned shopRevision();
void refreshShop();
void download(const std::string& id);
void updateShop();
bool downloading();
bool canRemove();
bool downloaded(const std::string& id);
std::string previewURL(const std::string& id);
const std::string& selection();
std::string activeName();
std::string status();
void select(const std::string& id);
unsigned revision();
const Design* active();
bool arcadeCursor();
bool wallpaper(const LLRect& box, F32 alpha = 1.f);
bool draw(Art role, const LLRect& box, F32 alpha = 1.f, bool vertical = false);
bool reduceDockMotion();
F32 motionPhase();
void drawMotion(Art role, const LLRect& box, F32 phase, F32 alpha = 1.f,
    bool vertical = false, bool lightweight = false);
}
