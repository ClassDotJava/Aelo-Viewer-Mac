/** Aelo appearance preferences. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexathemepalette.h"
#include "llaelohudpack.h"
#include "llaurexatheme.h"
#include "llaurexaonboarding.h"
#include "llaurexashop.h"
#include "llaurexashopaccount.h"
#include "llpanel.h"
#include "llaurexathemeclicks.h"
#include "llbutton.h"
#include "llclipboard.h"
#include "llinventorymodel.h"
#include "llviewerinventory.h"
#include "lltextbox.h"
#include "lltoolbarview.h"
#include "llfloaterreg.h"
#include "llfocusmgr.h"
#include "llcolorswatch.h"
#include "llcombobox.h"
#include "llscrolllistctrl.h"
#include "llscrollcontainer.h"
#include "llspinctrl.h"
#include "llrptopbar.h"
#include "llrptoolcatalog.h"
#include "lllineeditor.h"
#include "lltrans.h"
#include "lluicolortable.h"
#include "llviewercontrol.h"
#include "llviewerwindow.h"
#include "llviewertexture.h"
#include "llwindow.h"
#include "llaurexaglass.h"
#include "llaeloappearance.h"
#include "llaurexalayout.h"
#include "lliconctrl.h"
#include <cmath>
#include <cctype>
#include <map>
#include <set>
namespace
{
class HudThemeThumbnail final : public LLButton
{
public:
    explicit HudThemeThumbnail(const LLButton::Params& params) : LLButton(params) {}
    void draw() override
    {
        LLButton::draw();
        if (!texture || !art) return;
        LLRect box = getLocalRect();
        box.stretch(-3);
        texture->addTextureStats(F32(box.getWidth() * box.getHeight()));
        if (texture->isMissingAsset() || texture->getDiscardLevel() < 0) return;
        const S32 width = llmax(1, texture->getFullWidth());
        const S32 height = llmax(1, texture->getFullHeight());
        const F32 fit = llmin(F32(box.getWidth()) / F32(width), F32(box.getHeight()) / F32(height));
        const S32 w = ll_round(F32(width) * fit), h = ll_round(F32(height) * fit);
        art->draw(box.getCenterX() - w / 2, box.getCenterY() - h / 2, w, h);
    }
    LLPointer<LLViewerFetchedTexture> texture;
    LLUIImagePtr art;
};

LLColor4 accent()
{
    const std::string premium=AurexaGlass::premiumStyle();
    if(!premium.empty())return AurexaPremium::accent(premium);
    const std::string preset = gSavedSettings.getString("AurexaThemePreset");
    if (const auto style = AeloIncludedThemes::style(preset); style != AeloIncludedThemes::Style::None)
        return AeloIncludedThemes::colors(style).accent;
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
        colors.setColor("AurexaControl", LLColor4(.99f,.88f,.94f,1.f));
        colors.setColor("AurexaSurfaceTint", LLColor4::white);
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
    if (AurexaGlass::cuteCollection())
    {
        const bool puppy = AurexaGlass::pupcore();
        const auto text = AeloAppearance::rgb(puppy ? 0x683049 : 0x503267);
        const auto paper = AeloAppearance::rgb(puppy ? 0xFFF0E5 : 0xFAF3FF);
        const auto trim = AeloAppearance::readable(chosen, paper, 3.f);
        colors.setColor("AurexaText", text);
        colors.setColor("AurexaMuted", AeloAppearance::rgb(puppy ? 0x825067 : 0x765889));
        colors.setColor("AurexaSurfaceTint", LLColor4::white);
        colors.setColor("AurexaControl", paper);
        colors.setColor("AurexaFocus", trim);
        colors.setColor("InventoryMouseOverColor", chosen % .22f);
        colors.setColor("InventoryFocusOutlineColor", trim);
    }
    if (const auto style = AurexaGlass::includedStyle(); style != AeloIncludedThemes::Style::None)
    {
        const auto colorset = AeloIncludedThemes::colors(style);
        colors.setColor("AurexaControl", colorset.surface);
        colors.setColor("AurexaSurfaceTint", LLColor4::white);
        colors.setColor("AurexaText", colorset.ink);
        colors.setColor("AurexaMuted", colorset.muted);
        colors.setColor("AurexaFocus", AeloAppearance::readable(chosen, colorset.surface, 3.f));
        colors.setColor("InventoryMouseOverColor", chosen % .28f);
        colors.setColor("InventoryFocusOutlineColor", AeloAppearance::readable(chosen, colorset.surface, 3.f));
    }
    if(!AurexaGlass::premiumStyle().empty()) {
        colors.setColor("AurexaSurfaceTint",LLColor4::white);
        colors.setColor("AurexaText",AurexaPremium::ink(AurexaGlass::premiumStyle()));
        colors.setColor("AurexaControl",AurexaPremium::surface(AurexaGlass::premiumStyle(),true));
        colors.setColor("AurexaMuted",white?LLColor4(.25f,.28f,.34f,1.f):LLColor4(.78f,.81f,.86f,1.f));
    }
    if (const auto style = AurexaGlass::premiumScene(); style != AeloPremiumScenes::Style::None)
    {
        const auto m = AeloPremiumScenes::materials(style);
        colors.setColor("AurexaMuted", m.muted);
        colors.setColor("AurexaFocus", m.accent);
        colors.setColor("AurexaSelected", m.accent);
        colors.setColor("AurexaSelectedInk", m.surface);
        colors.setColor("InventoryMouseOverColor", m.accent % .23f);
        colors.setColor("InventoryFocusOutlineColor", m.accent);
    }
    if(AurexaGlass::premiumStyle()=="contact_sheet") {
        colors.setColor("AurexaMuted",LLColor4(.34f,.30f,.27f,1.f));
        colors.setColor("AurexaSelected",AeloContactSheet::accent());
        colors.setColor("AurexaSelectedInk",LLColor4::white);
        colors.setColor("AurexaFocus",AeloContactSheet::accent());
        colors.setColor("InventoryMouseOverColor",AeloContactSheet::accent()%.20f);
        colors.setColor("InventoryFocusOutlineColor",AeloContactSheet::accent());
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
        static const std::set<std::string> allowed={"modern","dashboard","white_matte","glass","kitty","kuromi","y2k","chrome_hearts","sims","macos","lofi","windows11","pupcore","cutecore","night_drive","porcelain"};
        if(!allowed.count(mode))return;
        if (AeloHudPack::canRemove()) AeloHudPack::select("");
        const bool new_included = AeloIncludedThemes::style(mode) != AeloIncludedThemes::Style::None;
        const std::string previous_style = AurexaGlass::decorativeStyle();
        gSavedPerAccountSettings.setBOOL("AurexaUsePremiumTheme",false);gSavedSettings.setString("AurexaActivePremiumTheme","");
        gSavedSettings.setString("AurexaDecorativeTheme", mode == "kitty" || mode == "y2k" || mode == "kuromi" || mode == "chrome_hearts" || mode == "sims" || mode == "macos" || mode == "lofi" || mode == "windows11" || mode == "pupcore" || mode == "cutecore" || new_included ? mode : "");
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
        if (new_included) gSavedSettings.setString("AurexaThemePreset", mode);
        switchWorkspacePreferences(previous_style, mode);
        AurexaTheme::apply(); refresh();
        if (gToolBarView && !gToolBarView->switchThemeLayout())
            getChild<LLTextBox>("help")->setText(std::string("Theme applied. Toolbar layout could not be saved; your current buttons were kept."));
}

bool LLFloaterAurexaTheme::postBuild()
{
    const auto choices = [this](const char* name, const char* setting, std::initializer_list<const char*> labels)
    {
        auto* combo = getChild<LLComboBox>(name);
        S32 value = 0;
        for (const auto* label : labels) combo->add(label, LLSD(value++));
        combo->setValue(gSavedSettings.getS32(setting));
        combo->setCommitCallback([setting](LLUICtrl* control, const LLSD&)
        {
            gSavedSettings.setS32(setting, control->getValue().asInteger());
            AurexaThemePalette::refresh();
        });
    };
    choices("cursor_style", "AeloCursorStyle", {"Follow theme", "Viewer default", "Aelo", "Frosted", "Rose"});
    choices("appearance_shape", "AeloAppearanceShape", {"Theme default", "Rounded", "Capsule", "Compact"});
    getChild<LLUICtrl>("reduce_motion")->setCommitCallback([](LLUICtrl*, const LLSD&) { AurexaThemePalette::refresh(); });

    getChild<LLButton>("gallery_standard")->setClickedCallback([this](LLUICtrl*,const LLSD&){mPackGallery=false;mPremiumGallery=false;});
    getChild<LLButton>("gallery_premium")->setClickedCallback([this](LLUICtrl*,const LLSD&){
        mPackGallery=false;mPremiumGallery=true;AurexaShop::syncThemes();AeloHudPack::refreshShop();
    });
    getChild<LLButton>("gallery_packs")->setClickedCallback([this](LLUICtrl*,const LLSD&)
    {
        mPackGallery = true;
        AeloHudPack::scan();
        AeloHudPack::refreshShop();
    });
    auto* packs = getChild<LLComboBox>("hud_pack");
    packs->add("Follow current theme", LLSD(""));
    packs->setCurrentByIndex(0);
    packs->setCommitCallback([](LLUICtrl* control, const LLSD&)
    {
        const auto id = control->getValue().asString();
        if (!id.empty()) gSavedSettings.setBOOL("RPTopBarEnabled", true);
        AeloHudPack::select(id);
    });
    getChild<LLButton>("hud_pack_refresh")->setClickedCallback([](LLUICtrl*, const LLSD&)
    {
        AeloHudPack::scan();
        AurexaShopAccount::refresh();
        AeloHudPack::refreshShop();
    });
    getChild<LLButton>("hud_pack_connect")->setClickedCallback([](LLUICtrl*, const LLSD&)
        { AurexaShopAccount::connect(); });
    for (const auto* name : {"hud_pack_remove", "hud_pack_remove_purchased"})
        getChild<LLButton>(name)->setClickedCallback([this](LLUICtrl*, const LLSD&)
        {
            mDownloadToShow.clear();
            AeloHudPack::select("");
            AurexaThemePalette::refresh();
        });
    getChild<LLButton>("hud_pack_copy_folder")->setClickedCallback([](LLUICtrl*, const LLSD&)
    {
        const auto folder = utf8str_to_wstring(AeloHudPack::folder());
        LLClipboard::instance().copyToClipboard(folder, 0, S32(folder.size()));
    });
    getChild<LLButton>("workspace_wallpaper")->setClickedCallback([](LLUICtrl*, const LLSD&)
        { LLFloaterReg::showInstance("aurexa_login_background"); });
    getChild<LLButton>("premium_shop")->setClickedCallback([](LLUICtrl*,const LLSD&){LLFloaterReg::showInstance("aurexa_shop");});
    for(const std::string style:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil","contact_sheet","glasshouse","deep_current","velvet_hour"})
        getChild<LLButton>("premium_"+style)->setClickedCallback([style](LLUICtrl*,const LLSD&){AurexaShop::applyTheme(style);});
    for (const std::string mode : {"dashboard", "white_matte", "modern", "glass", "y2k", "sims", "macos", "lofi", "windows11", "pupcore", "cutecore", "night_drive", "porcelain"})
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
    preset->add("Instrument amber", LLSD("night_drive"));
    preset->add("Ceramic cobalt", LLSD("porcelain"));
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
        const auto theme = AurexaGlass::decorativeStyle();
        gSavedSettings.setString("AurexaThemePreset",
            AeloIncludedThemes::style(theme) == AeloIncludedThemes::Style::None ? "monochrome" : theme);
        gSavedSettings.setColor4("AurexaCustomAccent",LLColor4(.46f,.30f,.70f,1.f));
        AurexaTheme::apply(); refresh();
    });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*,const LLSD&){closeFloater();});
    getChild<LLButton>("preview_selected")->setToggleState(true);
    auto* family = getChild<LLComboBox>("button_family");
    family->setValue(std::to_string(gSavedSettings.getU32("AurexaButtonFamily")));
    family->setCommitCallback([](LLUICtrl* sender, const LLSD&)
    {
        gSavedSettings.setU32("AurexaButtonFamily", U32(llclamp(sender->getValue().asInteger(), 0, 5)));
    });
    return true;
}
void LLFloaterAurexaTheme::refresh()
{
    const std::string selected = AurexaGlass::decorative() ? AurexaGlass::decorativeStyle() :
        AurexaGlass::whiteMatte() ? "white_matte" : gSavedSettings.getBOOL("AurexaDashboardTheme") ? "dashboard" : gSavedSettings.getBOOL("AurexaGlassTheme") ? "glass" : "modern";
    for (const std::string mode : {"dashboard", "white_matte", "modern", "glass", "y2k", "sims", "macos", "lofi", "windows11", "pupcore", "cutecore", "night_drive", "porcelain"})
    {
        getChild<LLButton>("theme_"+mode)->setToggleState(mode==selected);
        getChild<LLIconCtrl>("preview_"+mode)->setImage(LLUI::getUIImage("AurexaThemeCard_"+mode+(mode==selected ? "_selected" : "")));
        if (mode==selected) getChild<LLTextBox>("selected_theme")->setText("Selected: "+getChild<LLTextBox>("label_"+mode)->getText());
    }
    getChild<LLTextBox>("help")->setText(std::string(selected == "night_drive" ?
        "Night Drive pairs satin graphite panels with amber-lit instrument switches." : selected == "porcelain" ?
        "Porcelain uses ivory enamel, cobalt rims, and softly recessed controls." : AurexaGlass::pupcore() ?
        "Pink Pupcore pairs strawberry satin, stitched docks, and a plush puppy clubhouse." : AurexaGlass::cutecore() ?
        "Cutecore pairs lilac stationery, ribbon seals, and a letter desk." : AurexaGlass::windows11() ?
        "Windows 11 inspired: pale mica surfaces, blue accents and a centered dock. Theme clicks follow your chosen style; custom overrides remain available." : AurexaGlass::lofi() ?
        "Lo-fi Cafe: paper panels, cocoa ink and a journal workspace. This theme remembers its own dock buttons and sizes." : AurexaGlass::sims() ?
        "Life workspace: avatar controls at lower left, actions along the bottom. Customize colors and dock size below." : AurexaGlass::macOS() ?
        "macOS Glass uses a frosted dock, translucent windows and traffic-light controls." :
        "Choose a palette, or click the color swatch for any custom color. Changes apply immediately."));
    auto* emblem = getChild<LLIconCtrl>("theme_emblem");
    emblem->setVisible(AurexaGlass::decorative());
    if (AurexaGlass::decorative()) emblem->setImage(AurexaGlass::themedImage("Emblem"));
    if (AurexaGlass::decorative() && !AurexaGlass::premiumStyle().empty())
    {
        if (const auto* theme = AeloAppearance::findTheme(AeloAppearance::collectionThemes, selected))
            getChild<LLTextBox>("selected_theme")->setText("Selected: " + std::string(theme->name));
    }
    getChild<LLUICtrl>("glass_opacity")->setEnabled(AurexaGlass::macOS() || AurexaGlass::presentation() == "glass");
    auto* controlsLeft = getChild<LLUICtrl>("appearance_left_controls");
    controlsLeft->setValue(AurexaGlass::leftWindowControls());
    controlsLeft->setEnabled(!AurexaGlass::macOS());
    getChild<LLComboBox>("nearby_chat_mode")->setValue(gSavedSettings.getString("NotificationNearbyChatOptions"));
    getChild<LLComboBox>("palette")->setValue(gSavedSettings.getString("AurexaThemePreset"));
    getChild<LLColorSwatchCtrl>("accent")->setOriginal(accent());
}
void LLFloaterAurexaTheme::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key);
    if (gFloaterView)
        reshape(llclamp(gFloaterView->getRect().getWidth() - 24, 500, 1000),
                llclamp(gFloaterView->getRect().getHeight() - 24, 360, 734));
    if(key.asString()=="premium"){mPackGallery=false;mPremiumGallery=true;}
    if (mPackGallery || mPremiumGallery) AeloHudPack::refreshShop();
    AeloHudPack::scan();
    if (gFloaterView) gFloaterView->adjustToFitScreen(this, false);
    refresh();
}

void LLFloaterAurexaTheme::openShopHudPack(const std::string& id)
{
    mPackGallery = true;
    AeloHudPack::refreshShop();
    mDownloadToShow = id;
    AeloHudPack::download(id);
}

void LLFloaterAurexaTheme::activateShopCard(const std::string& id)
{
    for (const auto& item : AeloHudPack::shopCatalog())
    {
        if (item.id != id) continue;
        if (item.price && !item.owned && !AurexaShopAccount::owns(id))
        {
            LLFloaterReg::showInstance("aurexa_shop");
            AurexaShopAccount::buy(id);
        }
        else
        {
            if (mPackGallery) mDownloadToShow = id;
            AeloHudPack::download(id);
        }
        break;
    }
}

void LLFloaterAurexaTheme::refreshShopCards()
{
    AeloHudPack::updateShop();
    const auto& catalog = AeloHudPack::shopCatalog();
    const bool pending = AeloHudPack::downloading();
    std::string signature = std::to_string(AeloHudPack::shopRevision()) + ':' + AeloHudPack::selection();
    for (const auto& item : catalog)
        signature += AurexaShopAccount::owns(item.id) ? '1' : '0';
    auto* browse = getChild<LLPanel>("hud_pack_browse_cards");
    auto* owned = getChild<LLPanel>("hud_pack_purchased_cards");
    browse->setEnabled(!pending);
    owned->setEnabled(!pending);
    auto* browseScroll = getChild<LLScrollContainer>("hud_pack_browse_scroll");
    auto* purchasedScroll = getChild<LLScrollContainer>("premium_gallery_scroll");
    const S32 browseWidth = llmin(536, browseScroll->getRect().getWidth() - 20);
    const S32 purchasedWidth = llmin(536, purchasedScroll->getRect().getWidth() - 20);
    signature += ':' + std::to_string(browseWidth) + ':' + std::to_string(purchasedWidth);
    if (signature == mShopGallerySignature) return;
    mShopGallerySignature = std::move(signature);

    const auto populate = [this, &catalog](LLPanel& cards, bool purchased, S32 available)
    {
        cards.deleteAllChildren();
        cards.reshape(available, 0, true);
        constexpr S32 cardHeight = 140, padding = 18, gap = 12;
        const S32 columns = available >= 470 ? 2 : 1;
        const S32 width = (available - 2 * padding - (columns - 1) * gap) / columns;
        S32 index = 0;
        for (const auto& item : catalog)
        {
            const bool entitled = item.owned || AurexaShopAccount::owns(item.id);
            const bool installed = AeloHudPack::downloaded(item.id);
            const bool applied = AeloHudPack::selection() == "shop:" + item.id && !AeloHudPack::activeName().empty();
            if (purchased && !(item.price ? (entitled || applied) : installed)) continue;
            const bool forSale = item.price && !entitled;
            const std::string action = forSale ? "Buy · L$" + std::to_string(item.price) :
                applied ? "Applied" : installed ? "Apply" : "Download";
            const S32 left = padding + (index % columns) * (width + gap);
            const S32 top = -8 - (index / columns) * cardHeight;
            ++index;

            LLButton::Params buttonParams;
            buttonParams.name(item.id + "_preview");
            buttonParams.rect(LLRect(left, top, left + width, top - 100));
            buttonParams.follows.flags(FOLLOWS_TOP | FOLLOWS_LEFT);
            buttonParams.tool_tip(action + " — " + item.name);
            buttonParams.hover_hand_cursor(true);
            auto* thumb = LLUICtrlFactory::create<HudThemeThumbnail>(buttonParams);
            thumb->setClickedCallback([this, id = item.id](LLUICtrl*, const LLSD&) { activateShopCard(id); });
            const auto url = AeloHudPack::previewURL(item.id);
            if (!url.empty())
            {
                auto* texture = LLViewerTextureManager::getFetchedTextureFromUrl(url, FTT_DEFAULT, false, LLGLTexture::BOOST_UI);
                if (texture)
                {
                    texture->setAddressMode(LLTexUnit::TAM_CLAMP);
                    texture->setFilteringOption(LLTexUnit::TFO_BILINEAR);
                    thumb->texture = texture;
                    thumb->art = new LLUIImage(url, LLPointer<LLTexture>(texture));
                }
            }
            cards.addChild(thumb);

            constexpr S32 actionWidth = 88;
            LLTextBox::Params titleParams;
            titleParams.name(item.id + "_name");
            titleParams.rect(LLRect(left + 2, top - 104, left + width - actionWidth - 6, top - 134));
            titleParams.follows.flags(FOLLOWS_TOP | FOLLOWS_LEFT);
            titleParams.text_color(LLUIColorTable::instance().getColor("AurexaText"));
            titleParams.mouse_opaque(false);
            titleParams.tool_tip(item.name);
            auto* title = LLUICtrlFactory::create<LLTextBox>(titleParams);
            title->setWordWrap(true);
            title->setText(item.name);
            cards.addChild(title);

            LLButton::Params labelParams;
            labelParams.name(item.id + "_action");
            labelParams.rect(LLRect(left + width - actionWidth, top - 103, left + width, top - 132));
            labelParams.follows.flags(FOLLOWS_TOP | FOLLOWS_LEFT);
            labelParams.label(action);
            labelParams.tool_tip(action + " — " + item.name);
            labelParams.hover_hand_cursor(true);
            auto* label = LLUICtrlFactory::create<LLButton>(labelParams);
            label->setClickedCallback([this, id = item.id](LLUICtrl*, const LLSD&) { activateShopCard(id); });
            cards.addChild(label);
        }
        if (!index)
        {
            LLTextBox::Params params;
            params.name("empty");
            params.rect(LLRect(padding, -10, available - padding, -42));
            params.follows.flags(FOLLOWS_TOP | FOLLOWS_LEFT);
            params.text_color(LLUIColorTable::instance().getColor("AurexaMuted"));
            auto* label = LLUICtrlFactory::create<LLTextBox>(params);
            label->setText(LLStringExplicit(purchased ? "Themes you buy or download appear here." :
                "No shop themes to show. Try Refresh."));
            cards.addChild(label);
        }
        const S32 height = llmax(48, ((index + columns - 1) / columns) * cardHeight + 10);
        // Card coordinates are relative to the top of the scrolling content.
        cards.reshape(cards.getRect().getWidth(), height, true);
        cards.setOrigin(0, -height);
        return height;
    };
    const S32 ownedHeight = populate(*owned, true, purchasedWidth);
    populate(*browse, false, browseWidth);
    auto* content = getChild<LLPanel>("premium_content");
    const S32 inset = 45 + ownedHeight;
    for (auto* child : *content->getChildList())
    {
        child->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
        if (!std::string_view(child->getName()).starts_with("hud_pack_"))
            child->translate(0, mPurchasedCardsInset - inset);
    }
    const S32 height = content->getRect().getHeight() + inset - mPurchasedCardsInset;
    mPurchasedCardsInset = inset;
    content->reshape(content->getRect().getWidth(), height, true);
    owned->setOrigin(0, height - 39 - ownedHeight);
}

void LLFloaterAurexaTheme::draw()
{
    if (const unsigned revision = AeloHudPack::catalogRevision(); mHudPackRevision != revision)
    {
        mHudPackRevision = revision;
        auto* packs = getChild<LLComboBox>("hud_pack");
        packs->removeall();
        packs->add("Follow current theme", LLSD(""));
        for (const auto& pack : AeloHudPack::catalog()) packs->add(pack.name, LLSD(pack.id));
        if (!packs->setSelectedByValue(LLSD(AeloHudPack::selection()), true))
            packs->setCurrentByIndex(0);
    }
    const bool loading = AeloHudPack::loading();
    const auto activePack = AeloHudPack::activeName();
    auto* packLabel = getChild<LLTextBox>("hud_pack_active");
    const std::string packName = activePack.empty() ? "Following your current theme" : "Applied: " + activePack;
    if (packLabel->getText() != packName) packLabel->setText(packName);
    getChild<LLButton>("hud_pack_remove")->setEnabled(mPackGallery && AeloHudPack::canRemove());
    getChild<LLButton>("hud_pack_remove_purchased")->setEnabled(mPremiumGallery && AeloHudPack::canRemove());
    if (mPackGallery || mPremiumGallery)
    {
        refreshShopCards();
        if (!mDownloadToShow.empty() && !AeloHudPack::downloading())
        {
            if (mPackGallery && AeloHudPack::selection() == "shop:" + mDownloadToShow &&
                !AeloHudPack::activeName().empty())
            {
                mPackGallery = false;
                mPremiumGallery = true;
                auto* scroll = getChild<LLScrollContainer>("premium_gallery_scroll");
                if (const auto* card = getChild<LLPanel>("hud_pack_purchased_cards")
                        ->findChild<LLButton>(mDownloadToShow + "_preview"))
                {
                    LLRect bounds;
                    card->localRectToOtherView(card->getLocalRect(), &bounds, getChild<LLPanel>("premium_content"));
                    scroll->getVisibleContentRect(); // Refresh document bounds before revealing a new card.
                    scroll->scrollToShowRect(bounds);
                }
            }
            mDownloadToShow.clear();
        }
        getChild<LLButton>("hud_pack_connect")->setVisible(!AurexaShopAccount::linked());
    }
    auto* status = getChild<LLTextBox>("hud_pack_status");
    const std::string note = loading ? "Reading HUD packs…" : AeloHudPack::status();
    if (status->getText() != note) status->setText(note);
    AurexaShop::syncThemes();
    getChild<LLPanel>("premium_gallery")->setVisible(mPremiumGallery && !mPackGallery);
    getChild<LLPanel>("hud_pack_gallery")->setVisible(mPackGallery);
    getChild<LLButton>("gallery_standard")->setToggleState(!mPackGallery && !mPremiumGallery);
    getChild<LLButton>("gallery_premium")->setToggleState(!mPackGallery && mPremiumGallery);
    getChild<LLButton>("gallery_packs")->setToggleState(mPackGallery);
    getChild<LLTextBox>("premium_status")->setText(AurexaShop::themeStatus());
    for(const std::string style:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil","contact_sheet","glasshouse","deep_current","velvet_hour"}) {
        const bool owned=AurexaShop::ownsTheme(style);
        auto* button=getChild<LLButton>("premium_"+style);button->setEnabled(owned);button->setToggleState(style==AurexaGlass::premiumStyle());
        getChild<LLTextBox>("owned_"+style)->setText(std::string(owned?(style==AurexaGlass::premiumStyle()?"Applied":"Owned · click to apply"):"Available in shop"));
    }
    getChild<LLPanel>("standard_gallery")->setVisible(!mPackGallery && !mPremiumGallery);
    LLFloater::draw();
}

bool LLFloaterAurexaDock::postBuild()
{
    getChild<LLButton>("choose_tools")->setClickedCallback([](LLUICtrl*, const LLSD&) { LLFloaterReg::showInstance("aurexa_toolbar_tools"); });
    for (size_t i = 0; i < RPHudLayout::sizeSettings.size(); ++i)
    {
        const auto& spec = RPHudLayout::sizeSettings[i];
        getChild<LLSpinCtrl>("orbit_" + std::string(spec.key) + "_size")->setCommitCallback(
            [i](LLUICtrl* sender, const LLSD&)
            {
                RPTopBar::resizePart(RPHudLayout::Part(i), ll_round(F32(sender->getValue().asReal())));
            });
    }
    getChild<LLComboBox>("orbit_button")->setCommitCallback([this](LLUICtrl*, const LLSD&) { refreshButtonSize(); });
    getChild<LLSpinCtrl>("orbit_button_size")->setCommitCallback([this](LLUICtrl* sender, const LLSD&)
    {
        RPTopBar::resizeButton(getChild<LLComboBox>("orbit_button")->getValue().asString(),
            ll_round(F32(sender->getValue().asReal())));
    });
    getChild<LLButton>("orbit_button_reset")->setClickedCallback([this](LLUICtrl*, const LLSD&)
    {
        RPTopBar::resizeButton(getChild<LLComboBox>("orbit_button")->getValue().asString(), 0);
        refreshOrbitSizes();
    });
    getChild<LLUICtrl>("interface_scale")->setCommitCallback([](LLUICtrl*, const LLSD&) {
        if (gViewerWindow) gViewerWindow->requestResolutionUpdate();
    });
    getChild<LLButton>("reset_sizes")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        if (RPTopBar::enabled())
        {
            RPTopBar::resetDockSizes();
            return;
        }
        gSavedSettings.setF32("UIScaleFactor", 1.f);
        gSavedSettings.setS32("AurexaDockSize", 48);
        gSavedSettings.setF32("AurexaDockIconScale", 1.f);
        if (gViewerWindow) gViewerWindow->requestResolutionUpdate();
    });
    getChild<LLButton>("workspace_layout")->setClickedCallback([](LLUICtrl*, const LLSD&) {
        if (RPTopBar::enabled()) RPTopBar::resetTools(RPTopBar::ToolDock::Action, true);
        else LLToolBarView::loadDefaultToolbars();
    });
    getChild<LLButton>("done")->setClickedCallback([this](LLUICtrl*, const LLSD&) { closeFloater(); });
    refreshMode();
    return true;
}

void LLFloaterAurexaDock::refreshMode()
{
    mOrbit = RPTopBar::enabled();
    for (const char* name : {"toolbar_layout", "interface_scale", "dock_size", "icon_style", "match_hud", "icon_scale",
        "dock_auto_hide", "dock_delay", "dock_magnify", "dock_zoom"})
        getChildView(name)->setVisible(!mOrbit);
    for (const char* name : {"orbit_sizes", "orbit_idle", "orbit_sounds"})
        getChildView(name)->setVisible(mOrbit);
    getChild<LLTextBox>("intro")->setText(std::string(mOrbit ?
        "Resize each part of Orbit below. Sizes save to your current layout profile." :
        "Use a radial wheel or floating edge docks with any theme. Choose tools to add and arrange buttons."));
    getChild<LLButton>("choose_tools")->setLabel(std::string(mOrbit ? "Customize HUD…" : "Choose and arrange tools…"));
    getChild<LLButton>("workspace_layout")->setLabel(std::string(mOrbit ? "Reset current Orbit layout" : "Reset current wheel / dock layout"));
    getChild<LLButton>("reset_sizes")->setLabel(std::string(mOrbit ? "Reset HUD sizes" : "Reset sizes"));
    if (mOrbit) refreshOrbitSizes();
}

void LLFloaterAurexaDock::refreshOrbitSizes()
{
    for (size_t i = 0; i < RPHudLayout::sizeSettings.size(); ++i)
    {
        const auto& spec = RPHudLayout::sizeSettings[i];
        getChild<LLSpinCtrl>("orbit_" + std::string(spec.key) + "_size")->setValue(RPTopBar::partSize(RPHudLayout::Part(i)));
    }
    const LLSD buttons = RPTopBar::sizableButtons();
    auto* chooser = getChild<LLComboBox>("orbit_button");
    bool rebuild = buttons.size() != mSizableButtons.size();
    for (S32 i = 0; !rebuild && i < buttons.size(); ++i)
        rebuild = buttons[i]["id"].asString() != mSizableButtons[i]["id"].asString() ||
            buttons[i]["label"].asString() != mSizableButtons[i]["label"].asString();
    if (rebuild)
    {
        const auto current = chooser->getValue();
        chooser->removeall();
        for (auto it = buttons.beginArray(); it != buttons.endArray(); ++it)
            chooser->add((*it)["label"].asString(), (*it)["id"]);
        if (!chooser->setSelectedByValue(current, true)) chooser->setCurrentByIndex(0);
    }
    mSizableButtons = buttons;
    refreshButtonSize();
    mSizeRevision = RPTopBar::toolRevision();
}

void LLFloaterAurexaDock::refreshButtonSize()
{
    const auto selected = getChild<LLComboBox>("orbit_button")->getValue().asString();
    auto* size = getChild<LLSpinCtrl>("orbit_button_size");
    auto* reset = getChild<LLButton>("orbit_button_reset");
    const LLSD& options = mSizableButtons;
    for (auto it = options.beginArray(); it != options.endArray(); ++it)
        if ((*it)["id"].asString() == selected)
        {
            size->setEnabled(true);
            size->setValue((*it)["size"]);
            reset->setEnabled((*it)["custom"].asBoolean());
            return;
        }
    size->setEnabled(false);
    reset->setEnabled(false);
}

void LLFloaterAurexaDock::draw()
{
    if (mOrbit != RPTopBar::enabled()) refreshMode();
    if (mOrbit && mSizeRevision != RPTopBar::toolRevision()) refreshOrbitSizes();
    LLFloater::draw();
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

namespace
{
using OrbitDock = RPTopBar::ToolDock;
constexpr std::array<OrbitDock, 4> orbitDocks{
    OrbitDock::Left, OrbitDock::Right, OrbitDock::Action, OrbitDock::Overflow};

std::string orbitToolLabel(const std::string& name)
{
    if (const auto* shortcut = RPToolCatalog::find(name)) return shortcut->title;
    if (const auto* command = LLCommandManager::instance().getCommand(name))
        return LLTrans::getString(command->labelRef());
    return name;
}

void addToolRow(LLScrollListCtrl* list, const std::string& name, const std::string& label)
{
    LLSD row;
    row["value"] = name;
    row["columns"][0]["column"] = "name";
    row["columns"][0]["value"] = label;
    list->addElement(row);
}

class OrbitToolList final : public LLScrollListCtrl
{
public:
    // The XUI registry requires a distinct parameter type for each widget tag.
    struct Params : public LLInitParam::Block<Params, LLScrollListCtrl::Params> {};

    explicit OrbitToolList(const Params& params) : LLScrollListCtrl(params) {}

    bool handleMouseDown(S32 x, S32 y, MASK mask) override
    {
        const auto* item = hitItem(x, y);
        const auto name = RPTopBar::presented() && item ? item->getValue().asString() : std::string();
        const bool handled = LLScrollListCtrl::handleMouseDown(x, y, mask);
        if (!name.empty() && !RPTopBar::reservedToolDock(name) && hasMouseCapture())
        {
            mName = name;
            mStartX = x;
            mStartY = y;
        }
        return handled;
    }

    bool handleHover(S32 x, S32 y, MASK mask) override
    {
        if (mName.empty() || !hasMouseCapture() ||
            (!mDragging && llmax(std::abs(x - mStartX), std::abs(y - mStartY)) < 5))
            return LLScrollListCtrl::handleHover(x, y, mask);
        mDragging = true;
        S32 screenX, screenY;
        localPointToScreen(x, y, &screenX, &screenY);
        const bool overEditor = inEditor(screenX, screenY);
        if (overEditor) RPTopBar::clearToolDrop();
        const bool valid = !overEditor && RPTopBar::previewToolDrop(screenX, screenY);
        getWindow()->setCursor(valid ? UI_CURSOR_ARROW : UI_CURSOR_NO);
        return true;
    }

    bool handleMouseUp(S32 x, S32 y, MASK mask) override
    {
        if (!mDragging) return LLScrollListCtrl::handleMouseUp(x, y, mask);
        S32 screenX, screenY;
        localPointToScreen(x, y, &screenX, &screenY);
        const auto name = mName;
        if (RPTopBar::presented() && !inEditor(screenX, screenY))
            if (!RPTopBar::dropTool(name, screenX, screenY) && getName() == "chosen")
                RPTopBar::removeTool(name);
        if (hasMouseCapture()) gFocusMgr.setMouseCapture(nullptr);
        return true;
    }

    void onMouseCaptureLost() override
    {
        mName.clear();
        mDragging = false;
        RPTopBar::clearToolDrop();
        LLScrollListCtrl::onMouseCaptureLost();
    }

private:
    bool inEditor(S32 x, S32 y) const
    {
        const auto* editor = LLFloaterReg::findInstance("aurexa_toolbar_tools");
        if (!editor) return false;
        LLRect screen;
        editor->localRectToScreen(editor->getLocalRect(), &screen);
        return screen.pointInRect(x, y);
    }

    std::string mName;
    S32 mStartX = 0, mStartY = 0;
    bool mDragging = false;
};
LLDefaultChildRegistry::Register<OrbitToolList> orbitToolListFactory("aurexa_orbit_tool_list");
}

void LLFloaterAurexaToolbarTools::configureMode()
{
    mOrbit = RPTopBar::enabled();
    mSignature.clear();
    auto* target = getChild<LLComboBox>("target");
    target->removeall();
    for (const auto dock : orbitDocks)
    {
        const int index = int(dock);
        const auto* caption = mOrbit ? RPTopBar::dockLabel(dock) :
            dock == OrbitDock::Left ? "Left dock" : dock == OrbitDock::Right ? "Right dock" :
            dock == OrbitDock::Action ? "Bottom dock" : "Tools wheel";
        target->add(caption, LLSD(std::to_string(index)));
    }
    target->setValue(!mOrbit && gToolBarView && gToolBarView->useRadial() ? "4" : "3");
    getChild<LLComboBox>("toolbar_layout")->setVisible(!mOrbit);
    getChild<LLTextBox>("layout_label")->setText(std::string(mOrbit ? "ORBIT LAYOUT PROFILE" : "ON SCREEN • ALL THEMES"));
    for (const char* name : {"orbit_profile", "dock_size", "undo_tools", "redo_tools", "reset_dock", "reset_tools"})
        getChildView(name)->setVisible(mOrbit);
    setTitle(mOrbit ? "Customize HUD" : "Aelo / Your tools");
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
    getChild<LLComboBox>("orbit_profile")->setCommitCallback([this](LLUICtrl* sender, const LLSD&)
    {
        RPTopBar::selectToolProfile(sender->getValue().asString());
        refresh();
    });
    getChild<LLSpinCtrl>("dock_size")->setCommitCallback([this](LLUICtrl* sender, const LLSD&)
    {
        RPTopBar::resizeDock(OrbitDock(targetLocation()), ll_round(F32(sender->getValue().asReal())));
        refresh();
    });
    for (const auto redo : {false, true})
        getChild<LLButton>(redo ? "redo_tools" : "undo_tools")->setClickedCallback([this, redo](LLUICtrl*, const LLSD&)
        {
            if (RPTopBar::undoTools(redo)) refresh();
        });
    for (const auto all : {false, true})
        getChild<LLButton>(all ? "reset_tools" : "reset_dock")->setClickedCallback([this, all](LLUICtrl*, const LLSD&)
        {
            RPTopBar::resetTools(OrbitDock(targetLocation()), all);
            refresh();
        });
    return true;
}
void LLFloaterAurexaToolbarTools::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key);
    getChild<LLLineEditor>("search_tools")->setText(std::string());
    configureMode();
    refresh();
}
void LLFloaterAurexaToolbarTools::draw()
{
    if (RPTopBar::enabled() != mOrbit)
    {
        configureMode();
        refresh();
    }
    if (mOrbit)
    {
        if (RPTopBar::toolRevision() != mOrbitRevision ||
            RPTopBar::visibleTools(OrbitDock(targetLocation())) != mOrbitVisible) refreshOrbit();
    }
    else if (signature() != mSignature) refresh();
    LLFloater::draw();
}

bool LLFloaterAurexaToolbarTools::handleKeyHere(KEY key, MASK mask)
{
    if (mOrbit && mask == MASK_CONTROL && (key == 'Z' || key == 'Y') &&
        !getChild<LLLineEditor>("search_tools")->hasFocus() && !getChild<LLSpinCtrl>("dock_size")->hasFocus())
    {
        if (RPTopBar::undoTools(key == 'Y')) refreshOrbit();
        return true;
    }
    return LLFloater::handleKeyHere(key, mask);
}

void LLFloaterAurexaToolbarTools::refreshOrbit()
{
    const auto target = OrbitDock(targetLocation());
    const LLSD layout = RPTopBar::toolLayout();
    std::map<std::string, std::string> placements;
    for (const auto dock : orbitDocks)
    {
        const auto& list = layout[RPTopBar::dockKey(dock)];
        for (auto it = list.beginArray(); it != list.endArray(); ++it)
            placements[it->asString()] = RPTopBar::dockLabel(dock);
    }
    auto* available = getChild<LLScrollListCtrl>("available");
    auto* chosen = getChild<LLScrollListCtrl>("chosen");
    const LLSD selectedAvailable = available->getSelectedValue(), selectedChosen = chosen->getSelectedValue();
    available->deleteAllItems();
    chosen->deleteAllItems();
    std::string query = getChild<LLLineEditor>("search_tools")->getText();
    LLStringUtil::toLower(query);
    std::map<std::string, std::string> sorted;
    const auto add = [&](const std::string& name, const std::string& label)
    {
        std::string searchable = label + " " + name;
        if (const auto* shortcut = RPToolCatalog::find(name)) searchable += std::string(" ") + shortcut->keywords;
        LLStringUtil::toLower(searchable);
        if (searchable.find(query) != std::string::npos) sorted[label + '\n' + name] = name;
    };
    auto& manager = LLCommandManager::instance();
    for (U32 index = 0; index < manager.commandCount(); ++index)
        if (const auto* command = manager.getCommand(index); command && !command->executeFunctionName().empty())
        {
            if (command->executeFunctionName() == "Floater.ToggleOrBringToFront" &&
                !LLFloaterReg::isRegistered(command->executeParameters().asString())) continue;
            add(command->name(), orbitToolLabel(command->name()));
        }
    for (const auto& shortcut : RPToolCatalog::tools)
        if (shortcut.floater && LLFloaterReg::isRegistered(shortcut.floater)) add(shortcut.id, shortcut.title);
    for (const auto& [key, name] : sorted)
    {
        std::string title = key.substr(0, key.find('\n'));
        if (const auto* fixed = RPTopBar::reservedToolDock(name)) title += "  ✓ " + std::string(fixed);
        else if (const auto it = placements.find(name); it != placements.end()) title += "  ✓ " + it->second;
        addToolRow(available, name, title);
    }
    mOrbitVisible = RPTopBar::visibleTools(target);
    const auto& tools = layout[RPTopBar::dockKey(target)];
    for (S32 i = 0; i < tools.size(); ++i)
    {
        const auto name = tools[i].asString();
        addToolRow(chosen, name, std::to_string(i + 1) + ". " + orbitToolLabel(name) +
            (target != OrbitDock::Overflow && i >= mOrbitVisible ? "  · Overflow" : ""));
    }
    getChild<LLComboBox>("orbit_profile")->setValue(RPTopBar::toolProfile());
    getChild<LLSpinCtrl>("dock_size")->setEnabled(target != OrbitDock::Overflow);
    getChild<LLSpinCtrl>("dock_size")->setValue(RPTopBar::dockSize(target));
    getChild<LLTextBox>("tools_status")->setText(target == OrbitDock::Overflow ?
        "Open All tools from the action bar to see these tools." :
        llformat("%d on screen · %d in All tools · Changes save automatically.",
            mOrbitVisible, llmax(0, tools.size() - mOrbitVisible)));
    available->selectByValue(selectedAvailable);
    chosen->selectByValue(selectedChosen);
    mOrbitRevision = RPTopBar::toolRevision();
    updateOrbitActions();
}

void LLFloaterAurexaToolbarTools::updateOrbitActions()
{
    const auto target = OrbitDock(targetLocation());
    const LLSD layout = RPTopBar::toolLayout();
    const auto name = getChild<LLScrollListCtrl>("available")->getSelectedValue().asString();
    const int rank = getChild<LLScrollListCtrl>("chosen")->getFirstSelectedIndex();
    const auto& list = layout[RPTopBar::dockKey(target)];
    bool here = false, elsewhere = false;
    for (const auto dock : orbitDocks)
    {
        const auto& placed = layout[RPTopBar::dockKey(dock)];
        for (auto it = placed.beginArray(); it != placed.endArray(); ++it)
            if (it->asString() == name) (dock == target ? here : elsewhere) = true;
    }
    auto* add = getChild<LLButton>("add_tool");
    add->setLabel(std::string(elsewhere ? "Move here →" : "Add here →"));
    const auto* fixed = RPTopBar::reservedToolDock(name);
    add->setEnabled(!name.empty() && !here && !fixed);
    getChild<LLButton>("remove_tool")->setEnabled(rank >= 0);
    getChild<LLButton>("move_up")->setEnabled(rank > 0);
    getChild<LLButton>("move_down")->setEnabled(rank >= 0 && rank + 1 < list.size());
    const auto* command = LLCommandManager::instance().getCommand(name);
    getChild<LLTextBox>("tool_details")->setText(fixed ? "This navigation shortcut stays on the left rail." :
        command ? LLTrans::getString(command->tooltipRef()) : "Select a tool and choose where to put it.");
}
void LLFloaterAurexaToolbarTools::refresh()
{
    if (mOrbit) { refreshOrbit(); return; }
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
    if (mOrbit) { updateOrbitActions(); return; }
    if (!gToolBarView) return;
    auto* toolbar = gToolBarView->getToolbar(LLToolBarEnums::EToolBarLocation(targetLocation()));
    if (!toolbar) return;
    const std::string name = getChild<LLScrollListCtrl>("available")->getSelectedValue().asString();
    const std::string selected = getChild<LLScrollListCtrl>("chosen")->getSelectedValue().asString();
    const int rank = toolbar->getRankFromPosition(LLCommandId(selected));
    auto* command = LLCommandManager::instance().getCommand(LLCommandId(name));
    getChild<LLButton>("add_tool")->setEnabled(command && !toolbar->hasCommand(command->id()));
    getChild<LLButton>("add_tool")->setLabel(std::string("Add selected tool →"));
    getChild<LLButton>("remove_tool")->setEnabled(rank >= 0);
    getChild<LLButton>("move_up")->setEnabled(rank > 0);
    getChild<LLButton>("move_down")->setEnabled(rank >= 0 && rank + 1 < int(toolbar->getCommandsList().size()));
    getChild<LLTextBox>("tool_details")->setText(command ? LLTrans::getString(command->tooltipRef()) : "Select a tool, then choose Add. Your wheel and docks keep separate tool lists.");
}
void LLFloaterAurexaToolbarTools::change(int action)
{
    if (mOrbit)
    {
        const auto target = OrbitDock(targetLocation());
        auto* chosen = getChild<LLScrollListCtrl>("chosen");
        const auto name = (action == 0 ? getChild<LLScrollListCtrl>("available") : chosen)->getSelectedValue().asString();
        if (name.empty()) return;
        if (action == 1) RPTopBar::removeTool(name);
        else
        {
            const S32 rank = chosen->getFirstSelectedIndex();
            RPTopBar::placeTool(name, target, action == 0 ? -1 : llmax(0, rank + (action == -1 ? -1 : 1)));
        }
        refreshOrbit();
        if (action != 1) chosen->selectByValue(LLSD(name));
        updateOrbitActions();
        return;
    }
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
