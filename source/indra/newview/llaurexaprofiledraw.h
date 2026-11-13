/** Small native profile primitives. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_PROFILE_DRAW_H
#define LL_AUREXA_PROFILE_DRAW_H
#include "llaurexacomponents.h"
#include "llrect.h"
#include "v4color.h"
#include <cmath>
namespace AurexaProfileDraw {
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
