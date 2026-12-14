/** Original Aelo cursor selection. LGPL-2.1-only. */
#pragma once

#include "llwindow.h"
#include <array>
#include <string>
#include <string_view>
#include <vector>
#include <cstdint>
#include <utility>
#include <algorithm>
#include <cmath>

namespace AeloCursors
{
enum class Style { Viewer, Aelo, Frosted, Rose, PixelBlush=4096, InkMischief, KoiGarden, Meridian, Sidekick, Trace, Rift, WildCard };
struct Design
{
    ECursorType type;
    const char* name;
    const wchar_t* resource;
    int x, y;
};

inline constexpr std::array designs{
    Design{UI_CURSOR_ARROW, "pointer", L"AELO_POINTER", 5, 3},
    Design{UI_CURSOR_HAND, "hand", L"AELO_HAND", 14, 4},
    Design{UI_CURSOR_TOOLPAN, "grab", L"AELO_GRAB", 16, 15},
    Design{UI_CURSOR_TOOLGRAB, "grabbing", L"AELO_GRABBING", 16, 15},
    Design{UI_CURSOR_IBEAM, "text", L"AELO_TEXT", 16, 16},
    Design{UI_CURSOR_SIZEWE, "sizewe", L"AELO_SIZEWE", 16, 16},
    Design{UI_CURSOR_SIZENS, "sizens", L"AELO_SIZENS", 16, 16},
    Design{UI_CURSOR_SIZENWSE, "sizenwse", L"AELO_SIZENWSE", 16, 16},
    Design{UI_CURSOR_SIZENESW, "sizenesw", L"AELO_SIZENESW", 16, 16},
    Design{UI_CURSOR_ARROW, "frost_pointer", L"AELO_FROST_POINTER", 5, 3},
    Design{UI_CURSOR_HAND, "frost_hand", L"AELO_FROST_HAND", 14, 4},
    Design{UI_CURSOR_ARROW, "rose_pointer", L"AELO_ROSE_POINTER", 5, 3},
    Design{UI_CURSOR_HAND, "rose_hand", L"AELO_ROSE_HAND", 14, 4},
};

inline Style style = Style::Viewer;
// Pointer size people choose: 1 is normal. Newview sets it from AeloCursorScale.
inline float scale = 1.f;
inline float clampScale(float value) { return std::clamp(value, .75f, 3.f); }
inline bool scaled() { return std::abs(clampScale(scale) - 1.f) > .01f; }
// Pixel side for a pointer at this screen dpi and the chosen size.
inline int sideFor(unsigned dpi)
{
    // Whole steps of 4 pixels keep the number of cached pointers small.
    const int side = int(std::lround(32.f * float(dpi) / 96.f * clampScale(scale) / 4.f)) * 4;
    return std::clamp(side, 16, 128);
}
inline constexpr std::array<int, 3> sizes{32, 64, 128};
inline constexpr std::size_t themedDesigns = 9;
inline constexpr std::array<std::string_view, 36> themePacks{
    "dashboard", "white_matte", "modern", "glass", "y2k",
    "sims", "macos", "lofi", "windows11", "pupcore", "cutecore",
    "night_drive", "porcelain", "crimson_court", "gothic_eclipse", "lofi_afterhours",
    "sakura_daydream", "velvet_senpai", "static_hearts", "seaside_reverie", "mecha_pulse",
    "cozy_breeze", "dreem", "moonveil", "contact_sheet", "glasshouse", "deep_current", "velvet_hour", "arcade_cabinet",
    "paper_district", "sample_room", "night_service", "kitty_hotline",
    "chromaforge", "lumen_grove", "sunstone_relay",
};
inline constexpr std::size_t designCount = designs.size() + themePacks.size() * themedDesigns;
inline constexpr std::size_t firstThemeStyle = std::size_t(Style::Rose) + 1;
// Generated-only native themes reserve a cache slot without claiming bundled files.
inline constexpr std::array<std::string_view,8> generatedThemes{
    "pixel_blush", "ink_mischief", "koi_garden", "meridian", "sidekick", "trace", "rift", "wildcard"};
inline constexpr std::size_t firstGeneratedStyle = std::size_t(Style::PixelBlush);
// The OS cursor caches have a separate slot for each wing position, including
// resized pointers on Windows. Animation never replaces handles in use.
inline constexpr std::size_t dragonflyPoses = 3;
inline constexpr std::size_t firstPose = themePacks.size()+generatedThemes.size();
inline constexpr std::size_t generatedStyleCount = firstPose+dragonflyPoses;
inline std::size_t wingFrame=0;
static_assert(std::size_t(Style::WildCard) == firstGeneratedStyle + generatedThemes.size() - 1);
inline std::size_t generatedIndex(Style selected)
{
    if(selected==Style::KoiGarden && wingFrame) return firstPose+wingFrame-1;
    const auto chosen = std::size_t(selected);
    return chosen >= firstGeneratedStyle ? themePacks.size() + chosen - firstGeneratedStyle : chosen - firstThemeStyle;
}

inline Style select(int preference, std::string_view theme)
{
    if (preference >= 1 && preference <= 4) return Style(preference - 1);
    if (theme == "isoline") theme = "white_matte";
    if (theme == "isoline_dark") theme = "dashboard";
    for (std::size_t i = 0; i < generatedThemes.size(); ++i)
        if (generatedThemes[i] == theme) return Style(firstGeneratedStyle + i);
    for (std::size_t i = 0; i < themePacks.size(); ++i)
        if (themePacks[i] == theme) return Style(firstThemeStyle + i);
    return Style::Aelo;
}

struct PixelCursor
{
    int side=0,hotX=0,hotY=0;
    // Premultiplied RGBA, top row first, suitable for native alpha cursors.
    std::vector<unsigned char> rgba;
    std::uint64_t fingerprint=0;
};
using CursorSizes = std::array<PixelCursor,sizes.size()>;
struct CursorPose
{
    CursorSizes pointer,link;
};
struct GeneratedArtwork
{
    std::string theme;
    CursorSizes pointer,link;
    std::vector<CursorPose> poses;
};
inline GeneratedArtwork generatedArtwork;
inline std::string pendingGeneratedTheme;
inline std::uint64_t generatedRevision=0;
inline void clearGenerated()
{
    if(generatedArtwork.theme.empty()&&pendingGeneratedTheme.empty())return;
    generatedArtwork={};pendingGeneratedTheme.clear();wingFrame=0;++generatedRevision;
}
inline void beginGenerated(const std::string& theme)
{
    generatedArtwork={};pendingGeneratedTheme=theme;wingFrame=0;++generatedRevision;
}
inline bool waitingForGenerated(Style selected)
{
    return !pendingGeneratedTheme.empty()&&selected==select(0,pendingGeneratedTheme);
}
inline void publishGenerated(GeneratedArtwork value)
{
    generatedArtwork=std::move(value);pendingGeneratedTheme.clear();wingFrame=0;++generatedRevision;
}
inline void updateDragonfly(double seconds,bool motion)
{
    if(style!=Style::KoiGarden || generatedArtwork.poses.size()!=dragonflyPoses) return;
    // Two short wingbeats, then a rest. Reduced motion uses the spread wings.
    constexpr std::array<std::size_t,18> poses{0,1,2,3,2,1,0,1,2,3,2,1,0,0,0,0,0,0};
    const auto index=std::size_t(std::max(0.,seconds)*12.)%poses.size();
    const auto next=motion?poses[index]:0;
    if(next!=wingFrame){wingFrame=next;++generatedRevision;}
}
inline const PixelCursor* generatedFor(ECursorType cursor,Style selected,size_t size)
{
    if(generatedArtwork.theme.empty()||selected!=select(0,generatedArtwork.theme)||size>=sizes.size())return nullptr;
    const auto* pose=wingFrame && wingFrame<=generatedArtwork.poses.size()?&generatedArtwork.poses[wingFrame-1]:nullptr;
    const auto* frame=cursor==UI_CURSOR_HAND?&(pose?pose->link:generatedArtwork.link)[size]:
        cursor==UI_CURSOR_ARROW||cursor==UI_CURSOR_WORKING?&(pose?pose->pointer:generatedArtwork.pointer)[size]:nullptr;
    return frame&&!frame->rgba.empty()?frame:nullptr;
}

// Shrinks premultiplied pixel art to a smaller side by averaging the source
// pixels each output pixel covers. The hotspot moves with the art.
inline PixelCursor resized(const PixelCursor& source, int side)
{
    PixelCursor out;
    const int from = source.side;
    if (from <= 0 || side <= 0 || source.rgba.size() != size_t(from) * size_t(from) * 4) return out;
    if (side == from) return source;
    out.side = side;
    out.hotX = std::clamp(int(std::lround(float(source.hotX) * side / from)), 0, side - 1);
    out.hotY = std::clamp(int(std::lround(float(source.hotY) * side / from)), 0, side - 1);
    out.fingerprint = source.fingerprint ^ (std::uint64_t(side) << 56);
    out.rgba.assign(size_t(side) * size_t(side) * 4, 0);
    const float step = float(from) / float(side);
    for (int y = 0; y < side; ++y)
        for (int x = 0; x < side; ++x)
        {
            // Area covered in the source, at least one pixel wide when growing.
            const float x0 = x * step, x1 = std::max(x0 + 1.f, (x + 1) * step);
            const float y0 = y * step, y1 = std::max(y0 + 1.f, (y + 1) * step);
            float sum[4] = {0, 0, 0, 0}, weight = 0;
            for (int sy = int(y0); sy < int(std::ceil(y1)) && sy < from; ++sy)
            {
                const float wy = std::min(y1, sy + 1.f) - std::max(y0, float(sy));
                for (int sx = int(x0); sx < int(std::ceil(x1)) && sx < from; ++sx)
                {
                    const float w = wy * (std::min(x1, sx + 1.f) - std::max(x0, float(sx)));
                    if (w <= 0.f) continue;
                    const auto* p = &source.rgba[(size_t(sy) * from + sx) * 4];
                    for (int c = 0; c < 4; ++c) sum[c] += p[c] * w;
                    weight += w;
                }
            }
            auto* o = &out.rgba[(size_t(y) * side + x) * 4];
            for (int c = 0; c < 4; ++c)
                o[c] = (unsigned char)std::clamp(int(std::lround(weight > 0.f ? sum[c] / weight : 0.f)), 0, 255);
        }
    return out;
}

// An enamel compass needle with a jewel at the pivot. Its tip stays fixed
// when a link opens the brass sight. Rasterize once per style, never per tick.
inline GeneratedArtwork meridianNeedle()
{
    GeneratedArtwork art;
    art.theme="meridian";
    for (bool link : {false,true})
    {
        PixelCursor src;
        src.side=128;
        src.hotX=12;
        src.hotY=8;
        src.fingerprint=link?0x4d4552494449414eULL:0x4d4552494449414fULL;
        src.rgba.resize(128*128*4);
        constexpr unsigned ink=0x0c1b35u, sea=0x14575du, gilt=0xe3aa58u, ivory=0xfff9deu;
        for (int j=0;j<128;++j)
        for (int i=0;i<128;++i)
        {
            const float x=(i+.5f)/4.f-3.f, y=(j+.5f)/4.f-2.f;
            const float along=x*.55f+y*.835f, across=std::abs(x*.835f-y*.55f);
            const float r=std::hypot(x-10.f,y-15.f);
            unsigned paint=0;
            if (link && r<10.7f && r>7.4f) paint=r<9.9f && r>8.2f?gilt:ink;
            const float edge=std::min(along*.36f,(27.f-along)*.62f)-across;
            if (edge>-.75f && x>-.8f && y>-.8f)
                paint=edge<.35f?ink:edge<1.2f?ivory:x*.835f>y*.55f?sea:ink;
            if (r<5.f) paint=r>4.f?ink:r>3.f?gilt:sea;
            if (std::abs(x-10.f)*1.3f+std::abs(y-15.f)<3.2f) paint=ivory;
            if (!paint) continue;
            auto* pixel=&src.rgba[(j*128+i)*4];
            pixel[0]=(paint>>16)&255u;
            pixel[1]=(paint>>8)&255u;
            pixel[2]=paint&255u;
            pixel[3]=255;
        }
        auto& frames=link?art.link:art.pointer;
        for(size_t i=0;i<sizes.size();++i) frames[i]=resized(src,sizes[i]);
    }
    return art;
}

// A pearl pointer with the companion's cobalt casing and projector lens.
// The hotspot stays on the nose when the link indicator lights up.
inline GeneratedArtwork sidekickPointer()
{
    GeneratedArtwork art;
    art.theme = "sidekick";
    constexpr unsigned shell = 0xfffaf5u, edge = 0x11263du, cobalt = 0x184ca9u;
    for (bool link : {false, true})
    {
        PixelCursor src;
        src.side = 128;
        src.hotX = 12;
        src.hotY = 8;
        src.fingerprint = link ? 0x534944454B49434BULL : 0x534944454B49434CULL;
        src.rgba.resize(128 * 128 * 4);
        for (int j = 0; j < 128; ++j)
        for (int i = 0; i < 128; ++i)
        {
            const float x = (i + .5f) / 4.f - 3.f, y = (j + .5f) / 4.f - 2.f;
            const float along = x * .6f + y * .8f, across = x * .8f - y * .6f;
            const float bevel = std::min(.39f * along - std::abs(across), 16.f + .68f * std::abs(across) - along);
            const float lens = std::hypot(x - 11.f, y - 15.f);
            unsigned color = 0;
            if (bevel > -.8f && along > -.65f)
                color = bevel < .35f ? edge : bevel < 1.45f && across < 0.f ? cobalt : shell;
            if (lens < 5.2f)
                color = lens > 4.3f ? edge : lens > 3.3f ? shell : lens > 2.2f ? cobalt : link ? 0xff8525u : 0x50f6ffu;
            if (link && lens > 6.6f && lens < 8.2f && along > 18.f)
                color = lens > 7.8f ? edge : 0xff8525u;
            if (!color) continue;
            auto* pixel = &src.rgba[(j * 128 + i) * 4];
            pixel[0] = (color >> 16) & 255u;
            pixel[1] = (color >> 8) & 255u;
            pixel[2] = color & 255u;
            pixel[3] = 255;
        }
        auto& frames = link ? art.link : art.pointer;
        for (size_t i = 0; i < sizes.size(); ++i) frames[i] = resized(src, sizes[i]);
    }
    return art;
}

// TRACE keeps the tip intact while a few scan lines split off the tail.
inline GeneratedArtwork tracePointer()
{
    GeneratedArtwork art;
    art.theme = "trace";
    constexpr unsigned dark = 0x020905u, jade = 0x69ffaeu, pearl = 0xeafff5u, cyan = 0x89e7ffu;
    for (bool link : {false, true})
    {
        PixelCursor src;
        src.side = 128;
        src.hotX = 12;
        src.hotY = 8;
        src.fingerprint = link ? 0x54524143454C4E4BULL : 0x5452414345415257ULL;
        src.rgba.resize(128 * 128 * 4);
        for (int j = 0; j < 128; ++j)
        for (int i = 0; i < 128; ++i)
        {
            const float y = (j + .5f) / 4.f - 2.f;
            const float x = (i + .5f) / 4.f - 3.f;
            const float shift = y > 14.f && y < 15.5f ? 2.4f : y > 18.f && y < 19.f ? -1.4f : 0.f;
            const float along = (x - shift) * .6f + y * .8f;
            const float across = (x - shift) * .8f - y * .6f;
            const float edge = std::min(.41f * along - std::abs(across), 15.f + .77f * std::abs(across) - along);
            unsigned color = 0;
            if (along > -.55f && edge > -.95f)
                color = edge < .15f ? dark : edge < 1.65f ? pearl : across < -.5f ? jade : dark;
            if (x > 14.f && x < 23.f && y > 17.f && y < 18.5f) color = cyan;
            if (x > 16.f && x < 19.f && y > 21.f && y < 23.f) color = jade;
            if (link)
            {
                const float r = std::abs(x - 19.f) + std::abs(y - 20.f);
                if (r < 7.f) color = r > 5.5f ? dark : r > 3.f ? jade : pearl;
            }
            if (!color) continue;
            auto* pixel = &src.rgba[(j * 128 + i) * 4];
            pixel[0] = (color >> 16) & 255u;
            pixel[1] = (color >> 8) & 255u;
            pixel[2] = color & 255u;
            pixel[3] = 255;
        }
        auto& frames = link ? art.link : art.pointer;
        for (size_t i = 0; i < sizes.size(); ++i) frames[i] = resized(src, sizes[i]);
    }
    return art;
}

// Paint in 32-point coordinates relative to the same fixed nib for links and
// arrows. Generate all three density variants only when a theme is selected.
template<class Paint>
inline GeneratedArtwork signaturePointer(const char* theme, std::uint64_t key, Paint paint)
{
    GeneratedArtwork art;
    art.theme = theme;
    for (bool link : {false,true})
    {
        PixelCursor src;
        src.side = 128;
        src.hotX = 12;
        src.hotY = 8;
        src.fingerprint = key + (link ? 1u : 0u);
        src.rgba.resize(128 * 128 * 4);
        for (int j = 0; j < 128; ++j)
        for (int i = 0; i < 128; ++i)
        {
            const unsigned color = paint((i + .5f) * .25f - 3.f, (j + .5f) * .25f - 2.f, link);
            if (!color) continue;
            auto* pixel = &src.rgba[(j * 128 + i) * 4];
            pixel[0] = (color >> 16) & 255u;
            pixel[1] = (color >> 8) & 255u;
            pixel[2] = color & 255u;
            pixel[3] = 255;
        }
        auto& frames = link ? art.link : art.pointer;
        for (size_t i = 0; i < sizes.size(); ++i) frames[i] = resized(src, sizes[i]);
    }
    return art;
}

inline GeneratedArtwork riftPointer()
{
    return signaturePointer("rift", 0x5249465447454d00ULL, [](float x, float y, bool link)
    {
        constexpr unsigned edge=0x120f2au, light=0xf6f4ffu, amethyst=0x8561e8u, blue=0x89e8ffu;
        const float t=x*.6f+y*.8f, s=x*.8f-y*.6f;
        const float cut=std::min(.39f*t, (22.f-t)*.92f)-std::abs(s);
        unsigned color=0;
        if (t>-.6f && cut>-.95f)
        {
            if (cut<.18f) color=edge;
            else if (cut<1.22f || std::abs(s)<.43f) color=light;
            else if (t<14.8f+.22f*s) color=s<0.f?0xcfb9ffu:amethyst;
            else color=s<0.f?0x563cafu:blue;
        }
        // Two splinters separate above a link. The diamond's facets brighten
        // without moving the active tip or changing the pointer's silhouette.
        const float dx=x-15.f, dy=y-20.f;
        const float gem=std::abs(dx)*1.32f+std::abs(dy);
        if (gem<6.7f)
            color=gem>5.25f?edge:gem>4.1f?light:dy<0.f?(dx<0.f?light:amethyst):
                dx<0.f?0x5345b1u:link?blue:0xbda7ffu;
        if (link)
        {
            const float wing=std::abs(std::abs(dx)-7.7f)*1.65f+std::abs(dy+2.f);
            if (wing<4.f) color=wing>2.45f?edge:blue;
        }
        return color;
    });
}

inline GeneratedArtwork wildCardPointer()
{
    return signaturePointer("wildcard", 0x57494c4441434500ULL, [](float x, float y, bool link)
    {
        constexpr unsigned ink=0x231519u, ivory=0xfff4d6u, gold=0xe8b161u, red=0xb5192au;
        const float t=x*.6f+y*.8f, s=x*.8f-y*.6f;
        const float trim=std::min(.41f*t-std::abs(s),15.f+.72f*std::abs(s)-t);
        unsigned color=0;
        if (t>-.6f && trim>-.95f)
            color=trim<.16f?ink:trim<1.12f?gold:s>1.2f && trim<2.4f?red:ivory;

        // A garnet heart becomes the central pip of a tilted card over links.
        const float u=x-14.6f, v=y-19.3f;
        const float a=u*.96f-v*.28f, b=u*.28f+v*.96f;
        if (link)
        {
            const float paper=std::max(std::abs(a)-6.7f,std::abs(b)-8.3f);
            if (paper<0.f) color=paper>-1.f?ink:paper>-1.9f?gold:ivory;
        }
        const float dx=std::abs(a), dy=b+.1f;
        const float pip=dy<0.f?std::hypot(dx-2.f,dy+1.1f)-2.44f:dx+.92f*dy-4.2f;
        if (!link && pip<1.72f) color=pip>.76f?ink:ivory;
        if (pip<0.f) color=dy>1.2f?0x8b1727u:red;
        return color;
    });
}

// The drawn size closest above the wanted side, so art is only shrunk.
inline size_t sizeAtLeast(int side)
{
    for (size_t i = 0; i < sizes.size(); ++i)
        if (sizes[i] >= side) return i;
    return sizes.size() - 1;
}

inline size_t designFor(ECursorType cursor, Style selected)
{
    if (selected == Style::Viewer) return designCount;
    // Inventory/media work often keeps the arrow in its working state. That
    // state must retain the chosen theme instead of reverting to the OS arrow.
    if(cursor==UI_CURSOR_WORKING)cursor=UI_CURSOR_ARROW;
    if (selected == Style::Frosted || selected == Style::Rose)
    {
        const size_t offset = selected == Style::Frosted ? 9 : 11;
        if (cursor == UI_CURSOR_ARROW) return offset;
        if (cursor == UI_CURSOR_HAND) return offset + 1;
    }
    const auto styleIndex = std::size_t(selected) >= firstGeneratedStyle ? std::size_t(Style::Aelo) : std::size_t(selected);
    for (size_t i = 0; i < themedDesigns; ++i)
        if (designs[i].type == cursor)
            return styleIndex < firstThemeStyle ? i :
                designs.size() + (styleIndex - firstThemeStyle) * themedDesigns + i;
    return designCount;
}

inline const Design& baseDesign(std::size_t index)
{
    return designs[index < designs.size() ? index : (index - designs.size()) % themedDesigns];
}

inline std::string assetName(std::size_t index)
{
    if (index < designs.size()) return designs[index].name;
    return std::string(themePacks[(index - designs.size()) / themedDesigns]) + "_" + baseDesign(index).name;
}
}
