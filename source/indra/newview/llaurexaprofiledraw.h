/** Small native profile primitives. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_PROFILE_DRAW_H
#define LL_AUREXA_PROFILE_DRAW_H
#include "llaurexacomponents.h"
#include "llaeloframepolicy.h"
#include "llrect.h"
#include "v4color.h"
#include <cmath>
namespace AurexaProfileDraw {
inline bool densityFits(const LLRect& box, S32 width, S32 height)
{
    const auto scale = LLUI::getScaleFactor();
    return width >= std::ceil(box.getWidth() * scale.mV[VX]) &&
        height >= std::ceil(box.getHeight() * scale.mV[VY]);
}

inline bool frame(const LLRect& box, LLTexture* texture, const LLRectf& uv,
                  int width, int height, const AeloFramePolicy::Frame& style, F32 alpha,
                  bool topCap = true, bool bottomCap = true)
{
    if (!texture || box.isEmpty() || !style.fitsSource(width, height)) return false;
    const int aspect = 100 * box.getWidth() / box.getHeight();
    if (aspect < style.minAspect || aspect > style.maxAspect) return false;
    const auto scale = LLUI::getScaleFactor();
    const F32 sx = scale.mV[VX], sy = scale.mV[VY];
    if (sx <= 0.f || sy <= 0.f || llmax(sx, sy) > F32(style.tier) + .01f) return false;
    const auto origin = gGL.getUITranslation();
    const auto coord = [](int n, F32 offset, F32 factor) { return ll_round((n + offset) * factor); };
    const int left = coord(box.mLeft, origin.mV[VX], sx), right = coord(box.mRight, origin.mV[VX], sx);
    const int bottom = coord(box.mBottom, origin.mV[VY], sy), top = coord(box.mTop, origin.mV[VY], sy);
    AeloFramePolicy::Axis x, y;
    if (!AeloFramePolicy::sliceAxis(right - left, left, right, width, style.margins[0], style.margins[2], x) ||
        !AeloFramePolicy::sliceAxis(top - bottom, bottom, top, height, style.margins[3], style.margins[1], y))
        return false;
    if (!bottomCap) y.destination[1] = y.destination[0];
    if (!topCap) y.destination[2] = y.destination[3];
    if (!gGL.getTexUnit(0)->bind(texture)) return false;
    gGL.color4f(1.f, 1.f, 1.f, alpha);
    gGL.begin(LLRender::TRIANGLES);
    const auto vertex = [&](int ix, int iy)
    {
        gGL.texCoord2f(uv.mLeft + F32(x.source[ix]) / F32(width) * uv.getWidth(),
                       uv.mBottom + F32(y.source[iy]) / F32(height) * uv.getHeight());
        gGL.vertex2f(F32(x.destination[ix]) / sx - origin.mV[VX],
                     F32(y.destination[iy]) / sy - origin.mV[VY]);
    };
    for (int row = 0; row < 3; ++row)
        for (int col = 0; col < 3; ++col)
        {
            if ((!bottomCap && row == 0) || (!topCap && row == 2)) continue;
            vertex(col, row); vertex(col + 1, row); vertex(col + 1, row + 1);
            vertex(col, row); vertex(col + 1, row + 1); vertex(col, row + 1);
        }
    gGL.end();
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    gGL.color4f(1.f, 1.f, 1.f, 1.f);
    return true;
}

inline LLRectf cover(S32 image_width,S32 image_height,S32 width,S32 height)
{
    if (image_width<=0 || image_height<=0 || width<=0 || height<=0) return LLRectf(0.f,1.f,1.f,0.f);
    const F32 ratio=(F32(width)/F32(height))/(F32(image_width)/F32(image_height));
    return ratio<1.f ? LLRectf((1.f-ratio)*.5f,1.f,(1.f+ratio)*.5f,0.f) :
        LLRectf(0.f,(1.f+1.f/ratio)*.5f,1.f,(1.f-1.f/ratio)*.5f);
}
// Map a cover crop into the actual UIImage region, excluding texture padding.
inline LLRectf clippedCover(const LLRectf& clip,S32 image_width,S32 image_height,S32 width,S32 height)
{
    const auto crop=cover(image_width,image_height,width,height);
    return LLRectf(clip.mLeft+crop.mLeft*clip.getWidth(),
                   clip.mBottom+crop.mTop*clip.getHeight(),
                   clip.mLeft+crop.mRight*clip.getWidth(),
                   clip.mBottom+crop.mBottom*clip.getHeight());
}
}
#endif
