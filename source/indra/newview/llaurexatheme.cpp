/** Aelo appearance preferences. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexathemepalette.h"
#include "llaurexatheme.h"
#include "llaurexaonboarding.h"
#include "llaurexashop.h"
#include "llpanel.h"
#include "llaurexathemeclicks.h"
#include "llbutton.h"
#include "llinventorymodel.h"
#include "llviewerinventory.h"
#include "lltextbox.h"
#include "lltoolbarview.h"
#include "llfloaterreg.h"
#include "llcolorswatch.h"
#include "llcombobox.h"
#include "llscrolllistctrl.h"
#include "lllineeditor.h"
#include "lltrans.h"
#include "lluicolortable.h"
#include "llviewercontrol.h"
#include "llviewerwindow.h"
#include "llaurexaglass.h"
#include "llaurexalayout.h"
#include "lliconctrl.h"
#include <cmath>
#include <map>
#include <set>
namespace
{
LLColor4 accent()
{
    const std::string premium=AurexaGlass::premiumStyle();
    if(!premium.empty())return AurexaPremium::accent(premium);
    const std::string preset = gSavedSettings.getString("AurexaThemePreset");
    if (preset == "fluent_blue") return LLColor4(.0f,.36f,.72f,1.f);
    if (preset == "puppy_rose") return LLColor4(.64f,.26f,.39f,1.f);
    if (preset == "sugar_lilac") return LLColor4(.47f,.32f,.51f,1.f);
    if (preset == "coffee") return LLColor4(.79f,.65f,.47f,1.f);
    if (preset == "life_green") return LLColor4(.36f,.72f,.15f,1.f);
    if (preset == "desktop_blue") return LLColor4(.06f,.43f,.88f,1.f);
    if (preset == "chrome") return LLColor4(.86f,.89f,.94f,1.f);
    if (preset == "candy") return LLColor4(1.f,.45f,.70f,1.f);
    if (preset == "kuromi") return LLColor4(.74f,.55f,.97f,1.f);
    if (preset == "cyber") return LLColor4(.32f,.89f,1.f,1.f);
    if (preset == "mint") return LLColor4(.27f,.83f,.69f,1.f);
    if (preset == "violet") return LLColor4(0.46f,0.30f,0.70f,1.f);
    if (preset == "ocean") return LLColor4(0.08f,0.44f,0.62f,1.f);
    if (preset == "rose") return LLColor4(0.68f,0.25f,0.41f,1.f);
    if (preset == "forest") return LLColor4(0.16f,0.46f,0.33f,1.f);
    if (preset == "custom")
    {
        LLColor4 c = gSavedSettings.getColor4("AurexaCustomAccent");
        for (S32 n=0;n<3;++n) c.mV[n] = std::isfinite(c.mV[n]) ? llclamp(c.mV[n],0.f,1.f) : 0.f;
        c.mV[3] = 1.f;
        return c;
    }
    return LLColor4(0.08f,0.08f,0.09f,1.f);
}
// Save the current dock tuning on departure; restore it on return. The normal
// themes continue sharing their existing arrangement and preferences.
void switchWorkspacePreferences(const std::string& previous, const std::string& next)
{
    const std::string old_key = AurexaLayout::toolbarFile(previous);
    const std::string new_key = AurexaLayout::toolbarFile(next);
    if (old_key == new_key) return;
    LLSD profiles = gSavedSettings.getLLSD("AurexaWorkspaceDockPreferences");
    LLSD current = LLSD::emptyMap();
    for (const char* name : {"AurexaDockSize", "AurexaDockIconScale", "AurexaDockAutoHide",
                            "AurexaDockMagnify", "AurexaDockZoom", "AurexaDockHideDelay"})
        if (auto control = gSavedSettings.getControl(name)) current[name] = control->getValue();
    profiles[old_key] = current;
    if (!profiles.has(new_key))
    {
        profiles[new_key] = current;
        if (AurexaLayout::independent(next))
        {
            profiles[new_key]["AurexaDockSize"] = next == "sims" ? 44 : (next == "lofi" || next == "windows11") ? 48 : 52;
            profiles[new_key]["AurexaDockAutoHide"] = next == "macos";
            profiles[new_key]["AurexaDockMagnify"] = next == "macos";
        }
    }
    for (LLSD::map_const_iterator it = current.beginMap(); it != current.endMap(); ++it)
        if (profiles[new_key].has(it->first))
            if (auto control = gSavedSettings.getControl(it->first)) control->setValue(profiles[new_key][it->first]);
    gSavedSettings.setLLSD("AurexaWorkspaceDockPreferences", profiles);
}
F32 luminance(const LLColor4& c)
{
    auto linear=[](F32 v){return v<=0.04045f ? v/12.92f : std::pow((v+0.055f)/1.055f,2.4f);};
    return .2126f*linear(c.mV[0])+.7152f*linear(c.mV[1])+.0722f*linear(c.mV[2]);
}
}
void AurexaTheme::initializeChatPreferences()
{
    if (!gSavedSettings.getBOOL("AurexaDashboardDefaultsApplied"))
    {
        gSavedSettings.setBOOL("AurexaDashboardTheme", true);
        // Keep deliberate custom colors; migrate only the old neutral default.
        if (gSavedSettings.getString("AurexaThemePreset") == "monochrome")
            gSavedSettings.setString("AurexaThemePreset", "mint");
        gSavedSettings.setBOOL("AurexaDashboardDefaultsApplied", true);
    }
    // Enable the requested presentation once for existing Aelo installs too.
    // Later choices in either this panel or native Preferences survive restart.
    if (!gSavedSettings.getBOOL("AurexaChatDefaultsApplied"))
    {
        gSavedSettings.setString("NotificationNearbyChatOptions", "toast");
        gSavedSettings.setBOOL("UseChatBubbles", true);
        gSavedSettings.setBOOL("AurexaChatDefaultsApplied", true);
    }
}

void AurexaTheme::apply()
{
    const bool white = AurexaGlass::lightSurface();
    const bool glass = true; // Modern now uses the complete dark native presentation too.
    LLColor4 chosen=accent();
    gSavedSettings.setColor4("AurexaStartupAccent",chosen);
    LLColor4 dark(.04f+.12f*chosen.mV[0],.04f+.12f*chosen.mV[1],.04f+.12f*chosen.mV[2],1.f);
    LLColor4 surface(.97f+.03f*chosen.mV[0],.97f+.03f*chosen.mV[1],.97f+.03f*chosen.mV[2],1.f);
    LLColor4 ink = luminance(chosen) > .179f ? LLColor4::black : LLColor4::white;
    LLColor4 focus=chosen;
    while (luminance(focus) > .18f) { for(S32 n=0;n<3;++n) focus.mV[n]*=.9f; }
    auto& colors=LLUIColorTable::instance();
    colors.setColor("InventoryMouseOverColor", glass ? LLColor4(.20f,.30f,.28f,.85f) : LLColor4(.72f,.82f,1.f,.85f));
    colors.setColor("InventoryFocusOutlineColor", LLColor4(.72f,.82f,1.f,1.f));
    colors.setColor("AurexaControl",dark);
    colors.setColor("AurexaSelected",chosen);
    colors.setColor("AurexaSelectedInk",ink);
    colors.setColor("AurexaSurfaceTint",surface);
    colors.setColor("AurexaFocus",focus);
    colors.setColor("AurexaGlassTint", LLColor4(.72f+.28f*chosen.mV[0], .72f+.28f*chosen.mV[1], .72f+.28f*chosen.mV[2], 1.f));
    colors.setColor("AurexaText", glass ? LLColor4(.94f,.96f,1.f,1.f) : LLColor4(.08f,.10f,.14f,1.f));
    colors.setColor("AurexaMuted", glass ? LLColor4(.74f,.79f,.86f,1.f) : LLColor4(.32f,.35f,.40f,1.f));
    if (glass) colors.setColor("AurexaFocus", LLColor4(.55f+.45f*chosen.mV[0], .55f+.45f*chosen.mV[1], .55f+.45f*chosen.mV[2], 1.f));
    if (AurexaGlass::kitty())
    {
        colors.setColor("AurexaText", LLColor4(.30f,.08f,.22f,1.f));
        colors.setColor("AurexaMuted", LLColor4(.43f,.20f,.34f,1.f));
        colors.setColor("AurexaFocus", focus);
        colors.setColor("InventoryMouseOverColor", LLColor4(.93f,.57f,.75f,.5f));
        colors.setColor("InventoryFocusOutlineColor", focus);
    }
    if (AurexaGlass::chromeHearts())
    {
        colors.setColor("AurexaMuted", LLColor4(.73f,.76f,.82f,1.f));
        colors.setColor("AurexaFocus", LLColor4(.9f,.94f,1.f,1.f));
        colors.setColor("InventoryMouseOverColor", LLColor4(.28f,.30f,.35f,.85f));
        colors.setColor("InventoryFocusOutlineColor", chosen);
    }
    if (white)
    {
        colors.setColor("AurexaText", LLColor4(.12f,.15f,.19f,1.f));
        colors.setColor("AurexaMuted", LLColor4(.34f,.38f,.43f,1.f));
        colors.setColor("AurexaControl", LLColor4(.91f,.93f,.95f,1.f));
        colors.setColor("AurexaFocus", focus);
        colors.setColor("InventoryMouseOverColor", LLColor4(.76f,.83f,.87f,.55f));
        colors.setColor("InventoryFocusOutlineColor", focus);
    }
    if (AurexaGlass::lofi())
    {
        colors.setColor("AurexaText", LLColor4(.27f,.17f,.12f,1.f));
        colors.setColor("AurexaMuted", LLColor4(.36f,.26f,.19f,1.f));
        colors.setColor("AurexaControl", LLColor4(.91f,.85f,.74f,1.f));
        colors.setColor("AurexaSurfaceTint", LLColor4::white);
        colors.setColor("AurexaFocus", LLColor4(.43f,.28f,.18f,1.f));
        colors.setColor("InventoryMouseOverColor", LLColor4(.76f,.62f,.44f,.32f));
        colors.setColor("InventoryFocusOutlineColor", LLColor4(.43f,.28f,.18f,1.f));
    }
    if (AurexaGlass::pupcore() || AurexaGlass::cutecore())
    {
        colors.setColor("AurexaText", LLColor4(.25f,.14f,.25f,1.f));
        colors.setColor("AurexaMuted", LLColor4(.39f,.27f,.40f,1.f));
        colors.setColor("AurexaSurfaceTint", LLColor4::white);
        colors.setColor("AurexaControl", LLColor4(.98f,.88f,.93f,1.f));
        colors.setColor("InventoryMouseOverColor", chosen % .22f);
        colors.setColor("InventoryFocusOutlineColor", focus);
    }
    if(!AurexaGlass::premiumStyle().empty()) {
        colors.setColor("AurexaSurfaceTint",LLColor4::white);
        colors.setColor("AurexaText",AurexaPremium::ink(AurexaGlass::premiumStyle()));
        colors.setColor("AurexaControl",AurexaPremium::surface(AurexaGlass::premiumStyle(),true));
        colors.setColor("AurexaMuted",white?LLColor4(.25f,.28f,.34f,1.f):LLColor4(.78f,.81f,.86f,1.f));
    }
    if(AurexaGlass::premiumStyle()=="moonveil") {
        colors.setColor("AurexaMuted",LLColor4(.68f,.68f,.68f,1.f));
        colors.setColor("AurexaSelected",LLColor4(.26f,.26f,.26f,1.f));
        colors.setColor("AurexaSelectedInk",LLColor4(.98f,.98f,.98f,1.f));
        colors.setColor("AurexaFocus",LLColor4(.80f,.80f,.80f,1.f));
        colors.setColor("InventoryMouseOverColor",LLColor4(.30f,.30f,.30f,.85f));
        colors.setColor("InventoryFocusOutlineColor",LLColor4(.80f,.80f,.80f,1.f));
    }
    if(AurexaGlass::premiumStyle()=="roleplay_survival") {
        colors.setColor("AurexaMuted",AurexaRPStyle::mutedColor);
        colors.setColor("AurexaSelected",AurexaRPStyle::raisedColor);
        colors.setColor("AurexaSelectedInk",AurexaRPStyle::inkColor);
    }
    // Remember authored values so switching back restores the existing theme.
    static std::map<std::string, LLColor4> originals;
    for (const char* name : {"ScrollBGStripeColor", "ScrollBgWriteableColor", "ScrollBgReadOnlyColor"})
    {
        if (!originals.count(name)) originals[name] = colors.getColor(name).get();
        colors.setColor(name, AurexaGlass::lofi() ? LLColor4(.58f,.41f,.26f,.12f) : white ? LLColor4(.79f,.83f,.87f,.20f) : AurexaGlass::kitty() ? LLColor4(.92f,.62f,.78f,.18f) : glass ? LLColor4(.12f,.15f,.21f,.12f) : originals[name]);
    }
    // Premium activation/revocation also switches the separately saved dock file.
    if (gToolBarView) gToolBarView->switchThemeLayout();
    AurexaThemePalette::refresh();
}

void LLFloaterAurexaTheme::selectTheme(const std::string& mode)
{
        static const std::set<std::string> allowed={"modern","dashboard","white_matte","glass","kitty","kuromi","y2k","chrome_hearts","sims","macos","lofi","windows11","pupcore","cutecore"};
        if(!allowed.count(mode))return;
        const std::string previous_style = AurexaGlass::decorativeStyle();
        gSavedPerAccountSettings.setBOOL("AurexaUsePremiumTheme",false);gSavedSettings.setString("AurexaActivePremiumTheme","");
        gSavedSettings.setString("AurexaDecorativeTheme", mode == "kitty" || mode == "y2k" || mode == "kuromi" || mode == "chrome_hearts" || mode == "sims" || mode == "macos" || mode == "lofi" || mode == "windows11" || mode == "pupcore" || mode == "cutecore" ? mode : "");
        if (mode == "kitty" || mode == "y2k" || mode == "kuromi" || mode == "chrome_hearts")
            gSavedSettings.setString("AurexaThemePreset", mode == "kitty" ? "candy" : mode == "kuromi" ? "kuromi" : mode == "chrome_hearts" ? "chrome" : "cyber");
        gSavedSettings.setBOOL("AurexaDashboardTheme", mode == "dashboard" || mode == "white_matte");
        gSavedSettings.setBOOL("AurexaWhiteMatte", mode == "white_matte");
        gSavedSettings.setBOOL("AurexaGlassTheme", mode == "glass");
        if (mode == "sims" || mode == "macos")
        {
            gSavedSettings.setString("AurexaThemePreset", mode == "sims" ? "life_green" : "desktop_blue");
        }
        if (mode == "windows11") gSavedSettings.setString("AurexaThemePreset", "fluent_blue");
        if (mode == "pupcore") gSavedSettings.setString("AurexaThemePreset", "puppy_rose");
        if (mode == "cutecore") gSavedSettings.setString("AurexaThemePreset", "sugar_lilac");
        if (mode == "lofi") gSavedSettings.setString("AurexaThemePreset", "coffee");
        switchWorkspacePreferences(previous_style, mode);
        AurexaTheme::apply(); refresh();
        if (gToolBarView && !gToolBarView->switchThemeLayout())
            getChild<LLTextBox>("help")->setText(std::string("Theme applied. Toolbar layout could not be saved; your current buttons were kept."));
}

bool LLFloaterAurexaTheme::postBuild()
{
    getChild<LLButton>("gallery_standard")->setClickedCallback([this](LLUICtrl*,const LLSD&){mPremiumGallery=false;});
    getChild<LLButton>("gallery_premium")->setClickedCallback([this](LLUICtrl*,const LLSD&){mPremiumGallery=true;AurexaShop::syncThemes();});
    getChild<LLButton>("premium_shop")->setClickedCallback([](LLUICtrl*,const LLSD&){LLFloaterReg::showInstance("aurexa_shop");});
    for(const std::string style:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil"})
        getChild<LLButton>("premium_"+style)->setClickedCallback([style](LLUICtrl*,const LLSD&){AurexaShop::applyTheme(style);});
    for (const std::string mode : {"dashboard", "white_matte", "modern", "glass", "kitty", "kuromi", "y2k", "chrome_hearts", "sims", "macos", "lofi", "windows11", "pupcore", "cutecore"})
        getChild<LLButton>("theme_"+mode)->setClickedCallback([this,mode](LLUICtrl*, const LLSD&) { selectTheme(mode); });
    auto* chat_mode = getChild<LLComboBox>("nearby_chat_mode");
    chat_mode->add("Side popups when chat is hidden", LLSD("toast"));
    chat_mode->add("Flash toolbar", LLSD("flash"));
    chat_mode->add("Open conversations", LLSD("openconversations"));
    chat_mode->add("No notification", LLSD("noaction"));
    chat_mode->setCommitCallback([](LLUICtrl* control, const LLSD&) {
        gSavedSettings.setString("NotificationNearbyChatOptions", control->getValue().asString());
    });
    auto* preset=getChild<LLComboBox>("palette");
    preset->add("Fluent blue / Windows 11 inspired", LLSD("fluent_blue"));
    preset->add("Puppy rose", LLSD("puppy_rose"));
    preset->add("Sugar lilac", LLSD("sugar_lilac"));
    preset->add("Coffee / warm caramel", LLSD("coffee"));
    preset->add("Life green / Sims-inspired", LLSD("life_green"));
    preset->add("Desktop blue / macOS-inspired", LLSD("desktop_blue"));
    preset->add("Candy pink / Hello Kitty", LLSD("candy"));
    preset->add("Lavender / Kuromi", LLSD("kuromi"));
    preset->add("Cyber cyan / Y2K", LLSD("cyber"));
    preset->add("Polished silver / Chrome Hearts", LLSD("chrome"));
    preset->add("Mint / Dashboard", LLSD("mint"));
    preset->add("Monochrome",LLSD("monochrome"));
    preset->add("Violet",LLSD("violet"));
    preset->add("Ocean",LLSD("ocean"));
    preset->add("Rose",LLSD("rose"));
    preset->add("Forest",LLSD("forest"));
    preset->add("Custom color",LLSD("custom"));
    preset->setCommitCallback([this](LLUICtrl* control,const LLSD&){
        gSavedSettings.setString("AurexaThemePreset",control->getValue().asString());
        AurexaTheme::apply(); refresh();
    });
    auto* swatch=getChild<LLColorSwatchCtrl>("accent");
    swatch->setCanApplyImmediately(false);
    swatch->setOnSelectCallback([this](LLUICtrl* control,const LLSD&){
        LLColor4 color(control->getValue()); color.mV[3]=1.f;
        gSavedSettings.setColor4("AurexaCustomAccent",color);
        gSavedSettings.setString("AurexaThemePreset","custom");
        AurexaTheme::apply(); refresh();
    });
    getChild<LLButton>("overhead_settings")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        LLFloaterReg::showInstance("aurexa_overhead");
    });
    getChild<LLButton>("sound_settings")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        LLFloaterReg::showInstance("aurexa_sounds");
    });
    getChild<LLButton>("beginner_guide")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        AurexaOnboarding::open(true);
    });
    getChild<LLButton>("dock_settings")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        LLFloaterReg::showInstance("aurexa_dock");
    });
    getChild<LLButton>("reset")->setClickedCallback([this](LLUICtrl*,const LLSD&){
        gSavedSettings.setString("AurexaThemePreset","monochrome");
        gSavedSettings.setColor4("AurexaCustomAccent",LLColor4(.46f,.30f,.70f,1.f));
        AurexaTheme::apply(); refresh();
    });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*,const LLSD&){closeFloater();});
    getChild<LLButton>("preview_selected")->setToggleState(true);
    return true;
}
void LLFloaterAurexaTheme::refresh()
{
    const std::string selected = AurexaGlass::decorative() ? AurexaGlass::decorativeStyle() :
        AurexaGlass::whiteMatte() ? "white_matte" : gSavedSettings.getBOOL("AurexaDashboardTheme") ? "dashboard" : gSavedSettings.getBOOL("AurexaGlassTheme") ? "glass" : "modern";
    for (const std::string mode : {"dashboard", "white_matte", "modern", "glass", "kitty", "kuromi", "y2k", "chrome_hearts", "sims", "macos", "lofi", "windows11", "pupcore", "cutecore"})
    {
        getChild<LLButton>("theme_"+mode)->setToggleState(mode==selected);
        getChild<LLIconCtrl>("preview_"+mode)->setImage(LLUI::getUIImage("AurexaThemeCard_"+mode+(mode==selected ? "_selected" : "")));
        if (mode==selected) getChild<LLTextBox>("selected_theme")->setText("Selected: "+getChild<LLTextBox>("label_"+mode)->getText());
    }
    getChild<LLTextBox>("help")->setText(std::string(AurexaGlass::pupcore() ?
        "Pink Pupcore: stitched satin panels, silver charm docks and a plush puppy clubhouse. Your HUD color tints the new icons." : AurexaGlass::cutecore() ?
        "Cutecore: pearl-edged stationery, ribbon details and a keepsake desk. Original semantic icons stay readable as the dock grows." : AurexaGlass::windows11() ?
        "Windows 11 inspired: pale mica surfaces, blue accents and a centered dock. Theme clicks follow your chosen style; custom overrides remain available." : AurexaGlass::lofi() ?
        "Lo-fi Cafe: paper panels, cocoa ink and a journal workspace. This theme remembers its own dock buttons and sizes." : AurexaGlass::sims() ?
        "Life workspace: avatar controls at lower left, actions along the bottom. Customize colors and dock size below." : AurexaGlass::macOS() ?
        "Desktop workspace: centered app dock, hover zoom and edge reveal. Each workspace remembers its own buttons." :
        "Choose a palette, or click the color swatch for any custom color. Changes apply immediately."));
    auto* emblem = getChild<LLIconCtrl>("theme_emblem");
    emblem->setVisible(AurexaGlass::decorative());
    if (AurexaGlass::decorative()) emblem->setImage(AurexaGlass::themedImage("Emblem"));
    getChild<LLUICtrl>("glass_opacity")->setEnabled(gSavedSettings.getBOOL("AurexaGlassTheme") && !gSavedSettings.getBOOL("AurexaDashboardTheme"));
    getChild<LLComboBox>("nearby_chat_mode")->setValue(gSavedSettings.getString("NotificationNearbyChatOptions"));
    getChild<LLComboBox>("palette")->setValue(gSavedSettings.getString("AurexaThemePreset"));
    getChild<LLColorSwatchCtrl>("accent")->setOriginal(accent());
}
void LLFloaterAurexaTheme::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key); reshape(1000, 710);
    if(key.asString()=="premium")mPremiumGallery=true;
    if (gFloaterView) gFloaterView->adjustToFitScreen(this, false);
    refresh();
}

void LLFloaterAurexaTheme::draw()
{
    AurexaShop::syncThemes();
    getChild<LLPanel>("standard_gallery")->setVisible(!mPremiumGallery);
    getChild<LLPanel>("premium_gallery")->setVisible(mPremiumGallery);
    getChild<LLButton>("gallery_standard")->setToggleState(!mPremiumGallery);
    getChild<LLButton>("gallery_premium")->setToggleState(mPremiumGallery);
    getChild<LLTextBox>("premium_status")->setText(AurexaShop::themeStatus());
    for(const std::string style:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil"}) {
        const bool owned=AurexaShop::ownsTheme(style);
        auto* button=getChild<LLButton>("premium_"+style);button->setEnabled(owned);button->setToggleState(style==AurexaGlass::premiumStyle());
        getChild<LLTextBox>("owned_"+style)->setText(std::string(owned?(style==AurexaGlass::premiumStyle()?"Applied":"Owned · click to apply"):"Available in shop"));
    }
    LLFloater::draw();
}

bool LLFloaterAurexaDock::postBuild()
{
    getChild<LLButton>("choose_tools")->setClickedCallback([](LLUICtrl*, const LLSD&) { LLFloaterReg::showInstance("aurexa_toolbar_tools"); });
    getChild<LLUICtrl>("interface_scale")->setCommitCallback([](LLUICtrl*, const LLSD&) {
        if (gViewerWindow) gViewerWindow->requestResolutionUpdate();
    });
    getChild<LLButton>("reset_sizes")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        gSavedSettings.setF32("UIScaleFactor", 1.f);
        gSavedSettings.setS32("AurexaDockSize", 48);
        gSavedSettings.setF32("AurexaDockIconScale", 1.f);
        if (gViewerWindow) gViewerWindow->requestResolutionUpdate();
    });
    getChild<LLButton>("workspace_layout")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        LLToolBarView::loadDefaultToolbars();
    });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*, const LLSD&) { closeFloater(); });
    return true;
}


bool LLFloaterAurexaSounds::postBuild()
{
    auto* event = getChild<LLComboBox>("event");
    for (const auto& row : std::map<std::string, std::string>{
        {"All GUI clicks", "AurexaSoundButtons"}, {"Inventory dock button", "AurexaSoundInventory"},
        {"Animation override dock button", "AurexaSoundAO"}, {"Chat and people", "AurexaSoundChat"},
        {"Travel and places", "AurexaSoundTravel"}, {"Avatar and appearance", "AurexaSoundAppearance"}})
        event->add(row.first, LLSD(row.second));
    event->setValue("AurexaSoundButtons");
    event->setCommitCallback([this](LLUICtrl*, const LLSD&) { refreshSound(); });
    getChild<LLButton>("refresh_sounds")->setClickedCallback([this](LLUICtrl*, const LLSD&) { loadSounds(); });
    getChild<LLButton>("apply_sound")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        const std::string event = getChild<LLComboBox>("event")->getValue().asString();
        gSavedSettings.setString(event, getChild<LLComboBox>("sound")->getValue().asString());
        if (event == "AurexaSoundButtons")
        {
            for (const char* group : {"AurexaSoundInventory", "AurexaSoundAO", "AurexaSoundChat",
                                     "AurexaSoundTravel", "AurexaSoundAppearance"})
                gSavedSettings.setString(group, "");
        }
        getChild<LLTextBox>("sound_status")->setText(std::string(event == "AurexaSoundButtons" ?
            "Applied to all GUI clicks. Group overrides cleared. Interface volume and mute still apply." :
            "Saved for this group. Interface volume and mute still apply."));
    });
    getChild<LLButton>("preview_sound")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        const std::string value = getChild<LLComboBox>("sound")->getValue().asString();
        if (value.empty()) make_ui_sound("UISndClick");
        else
        {
            // Use the same native UI audio path, including mute and volume.
            const std::string previous = gSavedSettings.getString("AurexaSoundPreview");
            gSavedSettings.setString("AurexaSoundPreview", value);
            make_ui_sound("AurexaSoundPreview");
            gSavedSettings.setString("AurexaSoundPreview", previous);
        }
    });
    getChild<LLButton>("use_theme_sounds")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        for (const char* name : {"AurexaSoundButtons", "AurexaSoundInventory", "AurexaSoundAO",
                                "AurexaSoundChat", "AurexaSoundTravel", "AurexaSoundAppearance"})
            gSavedSettings.setString(name, "");
        gSavedSettings.setBOOL("AurexaThemeClicks", true);
        refreshSound();
        getChild<LLTextBox>("sound_status")->setText(std::string("Theme sounds enabled everywhere. Switching themes changes the default click; interface mute and volume still apply."));
    });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*, const LLSD&) { closeFloater(); });
    return true;
}
void LLFloaterAurexaSounds::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key); loadSounds();
}
void LLFloaterAurexaSounds::loadSounds()
{
    auto* sounds = getChild<LLComboBox>("sound");
    sounds->removeall();
    sounds->add("Default / inherit all GUI clicks", LLSD(""));
    sounds->add("Aelo / soft pop (bundled)", LLSD("e7219c1a-2abb-4c4b-b9ed-11e1f125d19c"));
    for (const auto& sound : AurexaThemeClicks::sounds)
        sounds->add(std::string(sound.label)+" / bundled click", LLSD(sound.uuid));
    sounds->add("Silent", LLSD(LLUUID::null.asString()));
    LLInventoryModel::cat_array_t folders;
    LLInventoryModel::item_array_t items;
    gInventory.collectDescendents(gInventory.getRootFolderID(), folders, items, LLInventoryModel::EXCLUDE_TRASH);
    std::map<std::string, std::string> choices;
    for (const auto& item : items)
        if (item && item->getType() == LLAssetType::AT_SOUND && item->getAssetUUID().notNull())
            choices[item->getName() + "  [" + item->getAssetUUID().asString().substr(0,8) + "]"] = item->getAssetUUID().asString();
    for (const auto& choice : choices) sounds->add(choice.first, LLSD(choice.second));
    refreshSound();
    getChild<LLTextBox>("sound_status")->setText(std::to_string(choices.size()) + " inventory sounds available. Refresh after inventory finishes loading.");
}
void LLFloaterAurexaSounds::refreshSound()
{
    getChild<LLButton>("apply_sound")->setLabel(getChild<LLComboBox>("event")->getValue().asString() ==
        "AurexaSoundButtons" ? "Apply everywhere" : "Apply to group");
    auto* sounds = getChild<LLComboBox>("sound");
    const std::string value = gSavedSettings.getString(getChild<LLComboBox>("event")->getValue().asString());
    if (!sounds->setSelectedByValue(LLSD(value), true))
    {
        sounds->add("Saved sound (not in this inventory list)", LLSD(value));
        sounds->setValue(value);
    }
}


int LLFloaterAurexaToolbarTools::targetLocation() const
{
    return llclamp(getChild<LLComboBox>("target")->getValue().asInteger(),
        int(LLToolBarEnums::TOOLBAR_FIRST), int(LLToolBarEnums::TOOLBAR_LAST));
}
std::string LLFloaterAurexaToolbarTools::signature() const
{
    if (!gToolBarView) return "";
    auto* toolbar = gToolBarView->getToolbar(LLToolBarEnums::EToolBarLocation(targetLocation()));
    if (!toolbar) return "";
    std::string result = std::to_string(targetLocation()) + ":" + std::to_string(LLCommandManager::instance().commandCount());
    for (const auto& id : toolbar->getCommandsList())
        result += id.uuid().asString();
    return result;
}
bool LLFloaterAurexaToolbarTools::postBuild()
{
    getChild<LLComboBox>("target")->setCommitCallback([this](LLUICtrl*, const LLSD&) { refresh(); });
    getChild<LLLineEditor>("search_tools")->setKeystrokeCallback([this](LLLineEditor*, void*) { refresh(); }, nullptr);
    for (const char* name : {"available", "chosen"})
    {
        auto* list = getChild<LLScrollListCtrl>(name);
        list->setCommitOnSelectionChange(true);
        list->setCommitCallback([this](LLUICtrl*, const LLSD&) { updateActions(); });
    }
    getChild<LLButton>("add_tool")->setClickedCallback([this](LLUICtrl*, const LLSD&) { change(0); });
    getChild<LLButton>("remove_tool")->setClickedCallback([this](LLUICtrl*, const LLSD&) { change(1); });
    getChild<LLButton>("move_up")->setClickedCallback([this](LLUICtrl*, const LLSD&) { change(-1); });
    getChild<LLButton>("move_down")->setClickedCallback([this](LLUICtrl*, const LLSD&) { change(2); });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*, const LLSD&) { closeFloater(); });
    return true;
}
void LLFloaterAurexaToolbarTools::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key);
    getChild<LLLineEditor>("search_tools")->setText(std::string());
    getChild<LLComboBox>("target")->setValue(gToolBarView && gToolBarView->useRadial() ?
        "4" : "3");
    refresh();
}
void LLFloaterAurexaToolbarTools::draw()
{
    if (signature() != mSignature) refresh();
    LLFloater::draw();
}
void LLFloaterAurexaToolbarTools::refresh()
{
    if (!gToolBarView) return;
    auto* toolbar = gToolBarView->getToolbar(LLToolBarEnums::EToolBarLocation(targetLocation()));
    if (!toolbar) return;
    auto* available = getChild<LLScrollListCtrl>("available");
    auto* chosen = getChild<LLScrollListCtrl>("chosen");
    const LLSD selected_available = available->getSelectedValue(), selected_chosen = chosen->getSelectedValue();
    available->deleteAllItems(); chosen->deleteAllItems();
    std::string filter = getChild<LLLineEditor>("search_tools")->getText(); LLStringUtil::toLower(filter);
    std::map<std::string, LLCommand*> sorted;
    auto& manager = LLCommandManager::instance();
    for (U32 index = 0; index < manager.commandCount(); ++index)
    {
        auto* command = manager.getCommand(index);
        if (!command || command->executeFunctionName().empty()) continue;
        if (command->executeFunctionName() == "Floater.ToggleOrBringToFront" &&
            !LLFloaterReg::isRegistered(command->executeParameters().asString())) continue;
        const std::string label = LLTrans::getString(command->labelRef());
        std::string searchable = label + " " + command->name(); LLStringUtil::toLower(searchable);
        if (filter.empty() || searchable.find(filter) != std::string::npos) sorted[label + command->name()] = command;
    }
    for (const auto& entry : sorted)
    {
        auto* command = entry.second;
        LLSD row; row["value"] = command->name();
        row["columns"][0]["column"] = "name";
        row["columns"][0]["value"] = LLTrans::getString(command->labelRef()) + (toolbar->hasCommand(command->id()) ? "  (added)" : "");
        available->addElement(row);
    }
    S32 index = 0;
    for (const auto& id : toolbar->getCommandsList())
        if (auto* command = manager.getCommand(id))
        {
            LLSD row; row["value"] = command->name();
            row["columns"][0]["column"] = "name";
        row["columns"][0]["value"] = std::to_string(++index) + ". " + LLTrans::getString(command->labelRef());
            chosen->addElement(row);
        }
    available->selectByValue(selected_available); chosen->selectByValue(selected_chosen);
    getChild<LLTextBox>("tools_status")->setText(toolbar->isRadial() ?
        llformat("%d tools • %d wheel pages. Changes save automatically.", index, toolbar->getRadialPages()) :
        "Changes save automatically. Adding a tool moves it to this dock.");
    mSignature = signature();
    updateActions();
}
void LLFloaterAurexaToolbarTools::updateActions()
{
    if (!gToolBarView) return;
    auto* toolbar = gToolBarView->getToolbar(LLToolBarEnums::EToolBarLocation(targetLocation()));
    if (!toolbar) return;
    const std::string name = getChild<LLScrollListCtrl>("available")->getSelectedValue().asString();
    const std::string selected = getChild<LLScrollListCtrl>("chosen")->getSelectedValue().asString();
    const int rank = toolbar->getRankFromPosition(LLCommandId(selected));
    auto* command = LLCommandManager::instance().getCommand(LLCommandId(name));
    getChild<LLButton>("add_tool")->setEnabled(command && !toolbar->hasCommand(command->id()));
    getChild<LLButton>("remove_tool")->setEnabled(rank >= 0);
    getChild<LLButton>("move_up")->setEnabled(rank > 0);
    getChild<LLButton>("move_down")->setEnabled(rank >= 0 && rank + 1 < int(toolbar->getCommandsList().size()));
    getChild<LLTextBox>("tool_details")->setText(command ? LLTrans::getString(command->tooltipRef()) : "Select a tool, then choose Add. Your wheel and docks keep separate tool lists.");
}
void LLFloaterAurexaToolbarTools::change(int action)
{
    if (!gToolBarView) return;
    const auto location = LLToolBarEnums::EToolBarLocation(targetLocation());
    auto* toolbar = gToolBarView->getToolbar(location);
    if (!toolbar) return;
    const std::string name = getChild<LLScrollListCtrl>(action == 0 ? "available" : "chosen")->getSelectedValue().asString();
    const LLCommandId id(name);
    if (!LLCommandManager::instance().getCommand(id)) return;
    if (action == 0)
    {
        if (!toolbar->hasCommand(id)) gToolBarView->addCommand(id, location);
        if (toolbar->isRadial()) toolbar->setRadialPage(toolbar->getRadialPages() - 1);
    }
    else
    {
        const int rank = toolbar->getRankFromPosition(id);
        if (rank < 0) return;
        if (action == 1) toolbar->removeCommand(id);
        else
        {
            const int next = llclamp(rank + (action == -1 ? -1 : 1), 0, int(toolbar->getCommandsList().size()) - 1);
            toolbar->removeCommand(id); toolbar->addCommand(id, next);
            if (toolbar->isRadial()) toolbar->setRadialPage(next / 8);
        }
    }
    gToolBarView->saveToolbars();
    refresh();
    if (action != 1) getChild<LLScrollListCtrl>("chosen")->selectByValue(LLSD(name));
    updateActions();
}
