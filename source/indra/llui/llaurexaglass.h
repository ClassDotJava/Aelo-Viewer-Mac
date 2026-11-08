/** Shared Aelo glass rendering, without changing widget parameter layouts.
 * SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_GLASS_H
#define LL_AUREXA_GLASS_H
#include "llui.h"
#include "llaurexapremium.h"
#include "llview.h"
#include "llframetimer.h"
#include <cmath>
namespace AurexaGlass
{
inline std::string premiumStyle(){
 static LLUICachedControl<bool> roleplay("AurexaRoleplayActive",false);if(roleplay)return "roleplay_survival";
 static LLUICachedControl<std::string> value("AurexaActivePremiumTheme", "");const std::string key=value;
 for(const auto* name:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil"}) { if(key==name)return key; }
 return "";
}
inline bool dashboard()
{
    static LLUICachedControl<bool> value("AurexaDashboardTheme", true);
    return premiumStyle().empty() && value;
}
inline std::string decorativeStyle()
{
    const auto premium=premiumStyle();if(!premium.empty())return premium;
    static LLUICachedControl<std::string> value("AurexaDecorativeTheme", "");
    const std::string style = value;
    return style == "kitty" || style == "y2k" || style == "kuromi" || style == "chrome_hearts" || style == "sims" || style == "macos" || style == "lofi" || style == "windows11" || style == "pupcore" || style == "cutecore" ? style : "";
}
inline std::string artStyle() {const auto s=decorativeStyle();return AurexaAtelier::supported(s)?s:"";}
inline bool whiteMatte()
{
    static LLUICachedControl<bool> value("AurexaWhiteMatte", false);
    return dashboard() && decorativeStyle().empty() && value;
}
inline bool modern()
{
    static LLUICachedControl<bool> glass("AurexaGlassTheme", false);
    return !dashboard() && decorativeStyle().empty() && !glass;
}
inline bool outlineDock()
{
    return (dashboard() && decorativeStyle().empty()) || whiteMatte();
}
inline bool solidStyle() { return dashboard() || !decorativeStyle().empty() || modern(); }
inline bool sims() { return decorativeStyle() == "sims"; }
inline bool macOS() { return decorativeStyle() == "macos"; }
inline bool lofi() { return decorativeStyle() == "lofi"; }
inline bool windows11() { return decorativeStyle() == "windows11"; }
inline bool pupcore() { return decorativeStyle() == "pupcore"; }
inline bool cutecore() { return decorativeStyle() == "cutecore"; }
inline bool desktopStyle() { return sims() || macOS() || windows11(); }
inline bool lightSurface() { if(!premiumStyle().empty())return AurexaPremium::light(premiumStyle());return whiteMatte() || desktopStyle() || lofi() || pupcore() || cutecore(); }
inline bool loginStyle() { return true; }
inline bool chromeHearts() { return decorativeStyle() == "chrome_hearts"; }
inline bool kuromi() { return decorativeStyle() == "kuromi"; }
inline bool kitty() { return decorativeStyle() == "kitty"; }
inline bool decorative() { return !decorativeStyle().empty(); }
inline LLUIImagePtr themedImage(const std::string& part)
{
    const std::string style = decorativeStyle();
    if(!premiumStyle().empty()){
        std::string suffix=part;
        if(part=="Backdrop" || part=="Emblem"){
            static LLUICachedControl<bool> reduced("AurexaReducedMotion",false);
            static LLUICachedControl<bool> motion("AurexaPremiumMotion",true);
            suffix+="_"+std::to_string(reduced||!motion?0:int(std::fmod(LLFrameTimer::getElapsedSeconds()*3.,12.)));
        }
        return LLUI::getUIImage("AurexaPremium_"+style+"_"+suffix);
    }
    // Resource IDs are stable across the Aelo rebrand; only display labels change.
    return LLUI::getUIImage(std::string("Aurexa") +
        (style == "kitty" ? "Kitty" : style == "y2k" ? "Y2K" : style == "kuromi" ? "Kuromi" : style == "chrome_hearts" ? "ChromeHearts" : style == "sims" ? "Sims" : style == "macos" ? "MacOS" : style == "lofi" ? "Lofi" : style == "windows11" ? "Windows11" : style == "pupcore" ? "Pupcore" : style == "cutecore" ? "Cutecore" : whiteMatte() ? "WhiteMatte" : modern() ? "Modern" : "Dashboard") + part);
}
// One complete presentation key: also distinguishes the non-decorative themes.
inline std::string presentation()
{
    if (decorative()) return decorativeStyle();
    if (whiteMatte()) return "white_matte";
    if (dashboard()) return "dashboard";
    static LLUICachedControl<bool> glass("AurexaGlassTheme", false);
    return glass ? "glass" : "modern";
}
inline bool loginView(const LLView* view)
{
    for (auto* p=view; p; p=p->getParent()) if (p->getName()=="panel_login") return true;
    return false;
}
inline LLUIImagePtr loginImage(const std::string& part)
{
    const std::string style=presentation();
    if(part=="Surface" || part=="Card")return LLUI::getUIImage("AurexaLogin70_"+style+"_"+part);
    if(!premiumStyle().empty() && part=="Backdrop")return LLUI::getUIImage("AurexaLogin70_"+style+"_Backdrop");
    if(!premiumStyle().empty())return themedImage(part);
    if (part=="Backdrop") return LLUI::getUIImage("AurexaLogin_"+style+"_Backdrop");
    if (style=="modern" || style=="glass") return LLUI::getUIImage("AurexaLogin_"+style+"_"+part);
    return themedImage(part);
}
inline bool enabled(const LLView* view = nullptr)
{
    // Keep product specimens independent of the surrounding viewer theme.
    for (auto* parent = view; parent; parent = parent->getParent())
        if (parent->getName().find("aurexa_art_preview_") == 0) return false;
    // These styles also skin the native login controls.
    for (auto* parent = view; parent; parent = parent->getParent())
        if (parent->getName() == "panel_login") return loginStyle();
    return true; // Every Aelo presentation now covers native widgets too.
}
inline void draw(const LLRect& rect, F32 alpha, F32 layer = 1.f)
{
    if (!artStyle().empty()) { AurexaPremium::panel(artStyle(),rect,alpha,layer<1.f); return; }
    if (solidStyle())
    {
        LLUIImagePtr image = themedImage(layer < 1.f ? "Card" : "Surface");
        if (image) image->draw(rect, LLColor4::white % alpha);
        if(!premiumStyle().empty() && layer>=1.f && rect.getWidth()>300 && rect.getHeight()>160)AurexaPremium::illustration(premiumStyle(),rect,alpha*.35f);
        return;
    }
    static LLUICachedControl<F32> opacity("AurexaGlassOpacity", 0.86f);
    static LLUIImagePtr surface = LLUI::getUIImage("AurexaGlassSurface");
    static LLUIColor tint = LLUIColorTable::instance().getColor("AurexaGlassTint");
    if (surface) surface->draw(rect, tint.get() % (alpha * llclamp(F32(opacity), .70f, .96f) * layer));
}
// Adapt only dark neutral UI ink on the new dark glass. Preserve authored
// semantic colors (warnings, links, chat colors) and alpha/disabled states.
inline LLColor4 ink(LLColor4 color, const LLView* view = nullptr)
{
    if (enabled(view) && lightSurface())
    {
        const F32 high = llmax(color.mV[0], llmax(color.mV[1], color.mV[2]));
        const F32 low = llmin(color.mV[0], llmin(color.mV[1], color.mV[2]));
        if (high - low < .20f && high > .45f)
        {
            color.mV[0] = lofi() ? .27f : .12f; color.mV[1] = lofi() ? .17f : .15f; color.mV[2] = lofi() ? .12f : .19f;
        }
        else if (high > .39f)
            for (S32 i = 0; i < 3; ++i) color.mV[i] *= .39f / high;
        return color;
    }
    if (enabled(view) && kitty())
    {
        // Light candy surfaces need dark ink. Keep the hue of semantic colors,
        // but cap luminance; native selection renderers supply their own ink.
        const F32 high = llmax(color.mV[0], llmax(color.mV[1], color.mV[2]));
        const F32 low = llmin(color.mV[0], llmin(color.mV[1], color.mV[2]));
        if (high - low < .20f && high > .45f)
        {
            color.mV[0] = .30f; color.mV[1] = .08f; color.mV[2] = .22f;
        }
        else if (high > .60f)
            for (S32 i = 0; i < 3; ++i) color.mV[i] *= .55f / high;
        return color;
    }
    if (enabled(view) && llmax(color.mV[0], llmax(color.mV[1], color.mV[2])) < .55f &&
        llmax(color.mV[0], llmax(color.mV[1], color.mV[2])) - llmin(color.mV[0], llmin(color.mV[1], color.mV[2])) < .15f)
    {
        const F32 light = 1.f - .55f * llmax(color.mV[0], llmax(color.mV[1], color.mV[2]));
        color.mV[0] = light * .96f; color.mV[1] = light * .98f; color.mV[2] = light;
    }
    return color;
}
inline bool buttonSurface(const std::string& name)
{
    return ((loginStyle() && (name.find("LoginAction") == 0 || name.find("LoginField") == 0)) || name.find("Aurexa") == 0 || name.find("PushButton") == 0 ||
            name.find("TabTop") == 0 || name.find("TabBottom") == 0 || name.find("TabLeft") == 0 || name.find("Toolbar_") == 0 || name.find("Combo") == 0) && name != "AurexaTransparent" && name.find("AurexaThemeCard_") != 0 &&
           name.find("Outline") == std::string::npos && name.find("SlotSelected") == std::string::npos && name.find("SlotHover") == std::string::npos;
}
}
#endif
