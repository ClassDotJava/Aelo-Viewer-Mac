/** Small native profile primitives. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_PROFILE_DRAW_H
#define LL_AUREXA_PROFILE_DRAW_H
#include "llrender.h"
#include "llrect.h"
#include "v4color.h"
#include <cmath>
namespace AurexaProfileDraw {
inline LLColor4 mix(const LLColor4& a, const LLColor4& b, F32 t)
{
    LLColor4 c;
    for (S32 i=0;i<4;++i) c.mV[i]=a.mV[i]*(1.f-t)+b.mV[i]*t;
    return c;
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
inline void rounded(const LLRect& rect,F32 radius,const LLColor4& top,const LLColor4& bottom,
                    LLTexture* texture=nullptr,const LLRectf& uv=LLRectf(0.f,1.f,1.f,0.f))
{
    if(rect.getWidth()<=0 || rect.getHeight()<=0) return;
    radius=llmin(radius,F32(llmin(rect.getWidth(),rect.getHeight()))*.5f);
    if(texture) gGL.getTexUnit(0)->bind(texture); else gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    auto vertex=[&](F32 x,F32 y) {
        const F32 tx=(x-F32(rect.mLeft))/F32(rect.getWidth());
        const F32 ty=(y-F32(rect.mBottom))/F32(rect.getHeight());
        const auto color=mix(bottom,top,ty);gGL.color4fv(color.mV);
        gGL.texCoord2f(uv.mLeft+(uv.mRight-uv.mLeft)*tx,uv.mBottom+(uv.mTop-uv.mBottom)*ty);
        gGL.vertex2f(x,y);
    };
    gGL.begin(LLRender::TRIANGLE_FAN);
    vertex(F32(rect.mLeft+rect.mRight)*.5f,F32(rect.mTop+rect.mBottom)*.5f);
    for(S32 corner=0;corner<4;++corner)
    {
        const F32 cx=corner==0 || corner==3 ? F32(rect.mRight)-radius : F32(rect.mLeft)+radius;
        const F32 cy=corner<2 ? F32(rect.mTop)-radius : F32(rect.mBottom)+radius;
        for(S32 i=0;i<=8;++i)
        {
            const F32 angle=(F32(corner)+F32(i)/8.f)*1.57079632679f;
            vertex(cx+std::cos(angle)*radius,cy+std::sin(angle)*radius);
        }
    }
    vertex(F32(rect.mRight),F32(rect.mTop)-radius);
    gGL.end();gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);gGL.color4f(1.f,1.f,1.f,1.f);
}
}
#endif
