/** Native premium artwork. Original assets; SPDX-License-Identifier: LGPL-2.1-only. */
#pragma once
#include "llaurexacomponents.h"
#include "llaeloappearance.h"
#include "llaelonativeoriginals.h"
#include "llaelonativemotion.h"
#include "llframetimer.h"
#include "llpointer.h"
#include "lltexture.h"
#include <array>
#include <cmath>
#include <string>
#include <string_view>
#include <vector>

namespace AeloNativePremium
{
enum class Surface { Button, Hover, Pressed, Selected, Dock, VerticalDock, Compass, Window, Panel, Chat, Close, Minimize };
struct Theme { const char* id; const char* name; const char* purchase; };
inline constexpr std::array themes{
    Theme{"mecha_pulse","Mecha Pulse","mecha_pulse_theme"},
    Theme{"crimson_court","Crimson Court","crimson_court_theme"},
    Theme{"deep_current","Deep Current","deep_current_theme"},
    Theme{"velvet_hour","Velvet Hour","velvet_hour_theme"},
    Theme{"glasshouse","Glasshouse","glasshouse_theme"},
    Theme{"gothic_eclipse","Gothic Eclipse","gothic_eclipse_theme"},
    Theme{"lofi_afterhours","Lo-fi Afterhours","lofi_afterhours_theme"},
    Theme{"sakura_daydream","Sakura Daydream","sakura_daydream_theme"},
    Theme{"velvet_senpai","Velvet Senpai","velvet_senpai_theme"},
    Theme{"static_hearts","Static Hearts","static_hearts_theme"},
    Theme{"seaside_reverie","Seaside Reverie","seaside_reverie_theme"},
    Theme{"cozy_breeze","Cozy Breeze","cozy_breeze_theme"},
    Theme{"dreem","Dreem","dreem_theme"},
    Theme{"moonveil","Moonveil","moonveil_theme"},
    Theme{"contact_sheet","Contact Sheet","contact_sheet_theme"},
    Theme{"arcade_cabinet","Arcade Cabinet","hudpack_arcade_cabinet"},
    Theme{"paper_district","Paper District","hudpack_paper_district"},
    Theme{"sample_room","Sample Room","hudpack_sample_room"},
    Theme{"night_service","Night Service","hudpack_night_service"},
    Theme{"kitty_hotline","Kitty Hotline","hudpack_kitty_hotline"},
    Theme{"chromaforge","Chromaforge","hudpack_chromaforge"},
    Theme{"lumen_grove","Lumen Grove","hudpack_lumen_grove"},
    Theme{"sunstone_relay","Sunstone Relay","hudpack_sunstone_relay"}};

inline const Theme* find(std::string_view id)
{
    for(const auto& theme:themes)if(id==theme.id)return &theme;
    return nullptr;
}
inline const Theme* purchasedAs(std::string_view id)
{
    for(const auto& theme:themes)if(id==theme.purchase)return &theme;
    return nullptr;
}
inline bool migrated(std::string_view id)
{
    const auto* theme=find(id);return theme&&std::string_view(theme->purchase).starts_with("hudpack_");
}

inline constexpr std::array<S32,13> buttonSizes{24,32,40,48,56,64,80,96,112,128,160,192,256};
// Space outside the live keys belongs to the sculpted dock end ornaments.
inline S32 dockEndGutter(S32 height,std::string_view id={})
{
    const auto* original=AeloNativeOriginals::find(id);
    return llclamp(llceil(F32(height)*(original?original->dockEndRatio:.8f))+4,18,80);
}
struct Sample
{
    LLPointer<LLTexture> texture;
    F32 usedU=1.f,usedV=1.f;
    S32 pixels=0;
};
struct Picture:Sample
{
    std::array<F32,4> content{0.f,0.f,1.f,1.f};
    F32 aspect=1.f;
    LLColor4 average=LLColor4::black;
    LLColor4 darkPatch=LLColor4::black,lightPatch=LLColor4::black;
};
struct Tile:Picture
{
    std::array<Sample,buttonSizes.size()> controls;
    std::vector<std::array<F32,2>> outline;
};
struct Artwork
{
    std::array<Tile,16> tiles;
    // Original authored compass, opaque material well, and full dock frame.
    std::array<Picture,3> originals;
    // A readiness handle retained for existing consumers. Controls have optical
    // sizes; other ornaments have isolated mips. No neighboring art is sampled.
    LLPointer<LLTexture> texture;
    std::string id;
    bool motion=true;
    F64 readyAt=0.;
};
// Only the active artwork is held here. The viewer thread swaps complete loads.
inline Artwork artwork;
inline bool artworkLoadFailed=false;

struct CompassSpec { const char* id;F32 wings,wingHeight,trim,crest,roundness; };
inline constexpr std::array compassSpecs{
    CompassSpec{"mecha_pulse",.19f,.72f,.10f,.18f,.12f},
    CompassSpec{"crimson_court",.22f,.84f,.085f,.21f,.30f},
    CompassSpec{"deep_current",.22f,.68f,.10f,.19f,.48f},
    CompassSpec{"velvet_hour",.21f,.78f,.075f,.22f,.42f},
    CompassSpec{"glasshouse",.22f,.88f,.085f,.20f,.38f},
    CompassSpec{"gothic_eclipse",.23f,.82f,.08f,.23f,.19f},
    CompassSpec{"lofi_afterhours",.19f,.67f,.075f,.18f,.34f},
    CompassSpec{"sakura_daydream",.22f,.80f,.075f,.21f,.46f},
    CompassSpec{"velvet_senpai",.22f,.78f,.07f,.22f,.45f},
    CompassSpec{"static_hearts",.21f,.78f,.08f,.20f,.28f},
    CompassSpec{"seaside_reverie",.22f,.69f,.09f,.20f,.48f},
    CompassSpec{"cozy_breeze",.21f,.80f,.08f,.20f,.44f},
    CompassSpec{"dreem",.22f,.79f,.07f,.21f,.46f},
    CompassSpec{"moonveil",.23f,.84f,.07f,.20f,.43f},
    CompassSpec{"contact_sheet",.18f,.75f,.10f,.17f,.06f},
    CompassSpec{"arcade_cabinet",.20f,.80f,.11f,.20f,.12f},
    CompassSpec{"paper_district",.20f,.74f,.085f,.18f,.12f},
    CompassSpec{"sample_room",.20f,.76f,.09f,.19f,.10f},
    CompassSpec{"night_service",.19f,.72f,.09f,.18f,.16f},
    CompassSpec{"kitty_hotline",.22f,.81f,.07f,.23f,.48f},
    CompassSpec{"chromaforge",.20f,.78f,.10f,.20f,.19f},
    CompassSpec{"lumen_grove",.23f,.86f,.08f,.21f,.44f},
    CompassSpec{"sunstone_relay",.21f,.78f,.10f,.20f,.24f}};
inline const CompassSpec& compassSpec(std::string_view id)
{
    for(const auto& spec:compassSpecs)if(id==spec.id)return spec;
    return compassSpecs[0];
}
struct CompassLayout { LLRect body,text,leftWing,rightWing,crest,topTrim,bottomTrim;F32 radius=0.f; };
inline CompassLayout compassLayout(std::string_view id,const LLRect& box)
{
    const auto& spec=compassSpec(id);const S32 h=box.getHeight(),w=box.getWidth();
    const bool compact=w>=h*7;
    const F32 scale=F32(h)/(compact?32.f:88.f);
    const S32 pad=llmax(2,ll_round(6.f*scale)),trim=llmax(2,ll_round(F32(h)*spec.trim));
    const S32 wing=llmin(ll_round(F32(w)*spec.wings),ll_round(F32(h)*1.2f));
    const S32 wingH=llmin(h-pad*2,ll_round(F32(h)*spec.wingHeight));
    CompassLayout layout;
    layout.body=LLRect(box.mLeft+pad,box.mTop-pad-trim/2,box.mRight-pad,box.mBottom+pad+trim/2);
    layout.radius=F32(h)*spec.roundness;
    layout.leftWing=LLRect(box.mLeft,box.getCenterY()+(wingH+1)/2,box.mLeft+wing,box.getCenterY()-wingH/2);
    layout.rightWing=LLRect(box.mRight-wing,layout.leftWing.mTop,box.mRight,layout.leftWing.mBottom);
    const S32 railInset=llmax(pad,wing/2);
    layout.topTrim=LLRect(box.mLeft+railInset,box.mTop-pad,box.mRight-railInset,box.mTop-pad-trim);
    layout.bottomTrim=LLRect(layout.topTrim.mLeft,box.mBottom+pad+trim,layout.topTrim.mRight,box.mBottom+pad);
    const S32 crest=llmax(6,ll_round(F32(h)*spec.crest));
    layout.crest=LLRect(box.getCenterX()-crest,box.mBottom+crest+pad,box.getCenterX()+crest,box.mBottom+pad);
    if(compact)layout.crest=LLRect(box.getCenterX()-h/2,box.mTop-pad,box.getCenterX()+h/2,box.mBottom+pad);
    layout.text=LLRect(box.mLeft+wing+pad,box.mTop-llmax(5,ll_round(10.f*scale)),
        box.mRight-wing-pad,box.mBottom+llmax(10,ll_round(16.f*scale)));
    if(const auto* original=AeloNativeOriginals::find(id);original&&original->compassAspect>0.f)
    {
        const S32 width=llmin(w,ll_round(F32(h)*original->compassAspect));
        const S32 height=llmin(h,ll_round(F32(w)/original->compassAspect));
        layout.body=LLRect(box.getCenterX()-width/2,box.getCenterY()+(height+1)/2,
            box.getCenterX()+(width+1)/2,box.getCenterY()-height/2);
        layout.text=LLRect(layout.body.mLeft+width*21/100,layout.body.mTop-llmax(3,height/5),
            layout.body.mRight-width*21/100,layout.body.mBottom+llmax(3,height/12));
    }
    return layout;
}

inline const AeloNativeOriginals::Art* compassWarp=nullptr;
inline LLRect compassWarpBox;
struct MotionContext
{
    const AeloNativeMotion::Profile* profile=nullptr;
    LLRect box;
    F32 phase=0.f,gain=1.f;
    bool detailed=true,stationary=false;
};
inline MotionContext motionContext;
struct MotionScope
{
    MotionContext previous;
    MotionScope(std::string_view id,const LLRect& box,F64 now,bool enabled,bool detailed,F32 gain):previous(motionContext)
    {
        const auto* profile=enabled?AeloNativeMotion::find(id):nullptr;
        const F32 phase=profile?F32(std::fmod(now,F64(profile->period))/F64(profile->period))*F_TWO_PI:0.f;
        motionContext={profile,box,phase,gain,detailed};
    }
    ~MotionScope(){motionContext=previous;}
};
inline AeloNativeMotion::Point motionAt(F32 x,F32 y)
{
    if(!motionContext.profile||motionContext.box.isEmpty())return {};
    return AeloNativeMotion::sample(*motionContext.profile,motionContext.phase,
        llclamp((x-F32(motionContext.box.mLeft))/F32(motionContext.box.getWidth()),0.f,1.f),
        llclamp((y-F32(motionContext.box.mBottom))/F32(motionContext.box.getHeight()),0.f,1.f),motionContext.gain);
}
inline F32 compassDepth(const AeloNativeOriginals::Art& art,const std::array<int,11>& edge,F32 percent)
{
    constexpr std::array<S32,11> stations{0,6,15,25,36,50,64,75,85,94,100};
    for(size_t i=1;i<stations.size();++i)if(percent<=F32(stations[i]))
    {
        F32 t=(percent-F32(stations[i-1]))/F32(stations[i]-stations[i-1]);
        if(art.curved)t=t*t*(3.f-2.f*t);
        return F32(edge[i-1])+t*F32(edge[i]-edge[i-1]);
    }
    return F32(edge.back());
}
inline void artVertex(F32 x,F32 y,const AeloNativeMotion::Point* supplied=nullptr)
{
    const auto motion=supplied?*supplied:motionAt(x,y);
    if(compassWarp&&!compassWarpBox.isEmpty())
    {
        const F32 percent=llclamp((x-F32(compassWarpBox.mLeft))/F32(compassWarpBox.getWidth())*100.f,0.f,100.f);
        const F32 roof=F32(compassWarpBox.mTop)-F32(compassWarpBox.getHeight())*.01f*compassDepth(*compassWarp,compassWarp->roof,percent);
        const F32 floor=F32(compassWarpBox.mTop)-F32(compassWarpBox.getHeight())*.01f*compassDepth(*compassWarp,compassWarp->floor,percent);
        y=floor+(y-F32(compassWarpBox.mBottom))/F32(compassWarpBox.getHeight())*(roof-floor);
    }
    gGL.vertex2f(x+(motionContext.stationary?0.f:motion.dx),y+(motionContext.stationary?0.f:motion.dy));
}

inline void quad(const LLRect& box,F32 u0,F32 v0,F32 u1,F32 v1,F32 alpha,const LLColor4& tint=LLColor4::white,bool flow=false)
{
    if(box.isEmpty())return;
    // The isolated textures contain premultiplied alpha, including their mips.
    gGL.begin(LLRender::TRIANGLES);
    // Subdivide only visible artwork, never the widgets or their text. The
    // reduced-effects path keeps material motion with a smaller fixed mesh.
    const S32 columns=motionContext.profile?llclamp(box.getWidth()/(motionContext.detailed?24:48),1,12):1;
    const S32 rows=motionContext.profile?llclamp(box.getHeight()/24,1,motionContext.detailed?4:2):1;
    const auto vertex=[&](F32 u,F32 v){
        const F32 x=F32(box.mLeft)+u*F32(box.getWidth()),y=F32(box.mBottom)+v*F32(box.getHeight());
        const auto motion=motionAt(x,y);
        gGL.color4f(tint.mV[0]*alpha*motion.light,tint.mV[1]*alpha*motion.light,
            tint.mV[2]*alpha*motion.light,tint.mV[3]*alpha);
        const F32 flowWeight=motionContext.stationary?1.f:std::sin(F_PI*u)*std::sin(F_PI*v);
        const F32 du=flow?motion.du*flowWeight+(motionContext.stationary?motion.dx/F32(box.getWidth()):0.f):0.f;
        const F32 dv=flow?motion.dv*flowWeight+(motionContext.stationary?motion.dy/F32(box.getHeight()):0.f):0.f;
        gGL.texCoord2f(u0+llclamp(u+du,0.f,1.f)*(u1-u0),v0+llclamp(v+dv,0.f,1.f)*(v1-v0));
        artVertex(x,y,&motion);
    };
    for(S32 row=0;row<rows;++row)for(S32 column=0;column<columns;++column)
    {
        const F32 left=F32(column)/F32(columns),right=F32(column+1)/F32(columns);
        const F32 bottom=F32(row)/F32(rows),top=F32(row+1)/F32(rows);
        vertex(left,bottom);vertex(right,bottom);vertex(right,top);
        vertex(left,bottom);vertex(right,top);vertex(left,top);
    }
    gGL.end();
}
inline const Sample& bindCell(S32 index,F32 logicalPixels=0.f)
{
    const auto& tile=artwork.tiles[size_t(index)];
    const Sample* selected=&tile;
    if(index<4&&logicalPixels>0.f)
    {
        const F32 scale=llmax(LLRender::sUIGLScaleFactor.mV[0],LLRender::sUIGLScaleFactor.mV[1]);
        // Reserve the 12% Orbit hover enlargement before choosing a source.
        // Keep the same sharper optical sample throughout the transition.
        const F32 wanted=logicalPixels*llmax(.25f,scale)*1.3f;
        for(const auto& candidate:tile.controls)
        {
            if(!candidate.texture)continue;
            if(F32(candidate.pixels)>=wanted){selected=&candidate;break;}
        }
    }
    gGL.getTexUnit(0)->bind(selected->texture.get());
    return *selected;
}
inline LLRect fittedCell(S32 index,const LLRect& box)
{
    const auto& tile=artwork.tiles[size_t(index)];
    const F32 aspect=tile.aspect*(tile.content[2]-tile.content[0])/(tile.content[3]-tile.content[1]);
    const S32 width=llmin(box.getWidth(),ll_round(F32(box.getHeight())*aspect));
    const S32 height=llmin(box.getHeight(),ll_round(F32(box.getWidth())/aspect));
    return LLRect(box.getCenterX()-width/2,box.getCenterY()+(height+1)/2,
        box.getCenterX()+(width+1)/2,box.getCenterY()-height/2);
}
inline void fitted(S32 index,const LLRect& box,F32 alpha)
{
    const auto& sample=bindCell(index);const auto& c=artwork.tiles[size_t(index)].content;
    quad(fittedCell(index,box),c[0]*sample.usedU,c[1]*sample.usedV,c[2]*sample.usedU,c[3]*sample.usedV,alpha);
}
inline void trim(S32 index,const LLRect& box,F32 alpha)
{
    if(box.isEmpty())return;
    const auto& sample=bindCell(index);const auto& tile=artwork.tiles[size_t(index)];const auto& c=tile.content;
    const F32 aspect=tile.aspect*(c[2]-c[0])/(c[3]-c[1]);
    const S32 natural=llmax(4,ll_round(F32(box.getHeight())*aspect));
    // Repeat the horizontal strip at its original aspect, cropping the final
    // repeat. Never pull a square button bezel across the compass or dock.
    for(S32 left=box.mLeft;left<box.mRight;left+=natural)
    {
        const S32 right=llmin(left+natural,box.mRight);
        const F32 fraction=F32(right-left)/F32(natural);
        quad(LLRect(left,box.mTop,right,box.mBottom),c[0]*sample.usedU,c[1]*sample.usedV,
            (c[0]+(c[2]-c[0])*fraction)*sample.usedU,c[3]*sample.usedV,alpha);
    }
}
struct FrameCaps { S32 x,bottom,top;bool icon; };
inline FrameCaps frameCaps(const LLRect& box,S32 corner)
{
    const S32 shortest=llmin(box.getWidth(),box.getHeight());
    const bool icon=shortest<=96&&box.getWidth()*10<=box.getHeight()*16&&box.getHeight()*10<=box.getWidth()*16;
    return {icon?ll_round(F32(box.getWidth())*.26f):llmin(corner,ll_round(F32(shortest)*.30f)),
        icon?ll_round(F32(box.getHeight())*.28f):llmin(corner,ll_round(F32(shortest)*.30f)),
        icon?ll_round(F32(box.getHeight())*.32f):llmin(corner,ll_round(F32(shortest)*.34f)),icon};
}
inline void picture(const Picture& art,const LLRect& box,F32 alpha)
{
    if(!art.texture||box.isEmpty())return;
    gGL.getTexUnit(0)->bind(art.texture.get());
    quad(box,0.f,0.f,art.usedU,art.usedV,alpha,LLColor4::white,true);
}
inline std::array<F32,4> coverUV(const Picture& art,const LLRect& box)
{
    const F32 aspect=F32(box.getWidth())/F32(llmax(1,box.getHeight()));
    const F32 width=llmin(1.f,aspect/art.aspect),height=llmin(1.f,art.aspect/aspect);
    return {(.5f-width/2.f)*art.usedU,(.5f-height/2.f)*art.usedV,
        (.5f+width/2.f)*art.usedU,(.5f+height/2.f)*art.usedV};
}
inline void widePicture(const Picture& art,const LLRect& box,F32 alpha)
{
    if(!art.texture||box.isEmpty())return;
    gGL.getTexUnit(0)->bind(art.texture.get());
    const F32 natural=F32(box.getHeight())*art.aspect;
    const S32 cap=llmin(box.getWidth()/4,ll_round(natural*.25f));
    const S32 center=llmin(box.getWidth()/4,ll_round(natural*.16f));
    const std::array<S32,6> x{box.mLeft,box.mLeft+cap,box.getCenterX()-center/2,
        box.getCenterX()+(center+1)/2,box.mRight-cap,box.mRight};
    constexpr std::array<F32,6> u{0.f,.25f,.42f,.58f,.75f,1.f};
    for(S32 part=0;part<5;++part)
    {
        if(part==1||part==3)
        {
            const S32 repeat=llmax(2,ll_round(natural*(u[size_t(part+1)]-u[size_t(part)])));
            for(S32 left=x[size_t(part)];left<x[size_t(part+1)];left+=repeat)
            {
                const S32 right=llmin(left+repeat,x[size_t(part+1)]);
                const F32 end=u[size_t(part)]+(u[size_t(part+1)]-u[size_t(part)])*F32(right-left)/F32(repeat);
                quad(LLRect(left,box.mTop,right,box.mBottom),u[size_t(part)]*art.usedU,0.f,end*art.usedU,art.usedV,alpha);
            }
        }
        else quad(LLRect(x[size_t(part)],box.mTop,x[size_t(part+1)],box.mBottom),
            u[size_t(part)]*art.usedU,0.f,u[size_t(part+1)]*art.usedU,art.usedV,alpha);
    }
}
inline void integratedDockPicture(const Picture& art,const LLRect& box,F32 alpha)
{
    if(!art.texture||box.isEmpty())return;
    // One authored object and a continuous UV field: no repeated middle strips,
    // extra rectangular backing, separate end sprites or seams between pieces.
    gGL.getTexUnit(0)->bind(art.texture.get());
    const F32 width=F32(box.getWidth()),height=F32(box.getHeight());
    const F32 cap=llmin(width/3.f,height*art.aspect*.12f),capFraction=cap/width;
    const S32 columns=llclamp(box.getWidth()/(motionContext.detailed?20:40),6,32);
    const S32 rows=motionContext.detailed?4:2;
    const auto vertex=[&](F32 u,F32 v){
        const F32 x=F32(box.mLeft)+u*width,y=F32(box.mBottom)+v*height;
        const auto motion=motionAt(x,y);
        const F32 sourceU=u<capFraction?u/capFraction*.12f:
            u>1.f-capFraction?1.f-(1.f-u)/capFraction*.12f:
            .12f+(u-capFraction)/(1.f-2.f*capFraction)*.76f;
        const F32 flow=std::sin(F_PI*u)*std::sin(F_PI*v);
        gGL.color4f(alpha*motion.light,alpha*motion.light,alpha*motion.light,alpha);
        gGL.texCoord2f(llclamp(sourceU+motion.du*flow,0.f,1.f)*art.usedU,
            llclamp(v+motion.dv*flow,0.f,1.f)*art.usedV);
        artVertex(x,y,&motion);
    };
    gGL.begin(LLRender::TRIANGLES);
    for(S32 row=0;row<rows;++row)for(S32 column=0;column<columns;++column)
    {
        const F32 left=F32(column)/F32(columns),right=F32(column+1)/F32(columns);
        const F32 bottom=F32(row)/F32(rows),top=F32(row+1)/F32(rows);
        vertex(left,bottom);vertex(right,bottom);vertex(right,top);
        vertex(left,bottom);vertex(right,top);vertex(left,top);
    }
    gGL.end();
}
inline bool backdrop(std::string_view id,LLTexture* texture,const LLRectf& clip,F32 sourceAspect,
                     const LLRect& box,F32 alpha,bool animate)
{
    if(!find(id)||!texture||box.isEmpty())return false;
    animate=animate&&gFocusMgr.getAppHasFocus()&&AeloAppearance::tokens.premiumMotion&&!AeloAppearance::tokens.reduceMotion;
    const F32 targetAspect=F32(box.getWidth())/F32(box.getHeight());
    const F32 spanX=llmin(1.f,targetAspect/sourceAspect)*(animate?.98f:1.f);
    const F32 spanY=llmin(1.f,sourceAspect/targetAspect)*(animate?.98f:1.f);
    const F32 u0=clip.mLeft+(.5f-spanX/2.f)*clip.getWidth(),u1=clip.mLeft+(.5f+spanX/2.f)*clip.getWidth();
    const F32 v0=clip.mBottom+(.5f-spanY/2.f)*clip.getHeight(),v1=clip.mBottom+(.5f+spanY/2.f)*clip.getHeight();
    MotionScope motion(id,box,LLFrameTimer::getElapsedSeconds(),animate,true,2.f);
    motionContext.stationary=true; // Material flows inside a fixed wallpaper viewport.
    gGL.getTexUnit(0)->bind(texture);
    gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
    quad(box,u0,v0,u1,v1,alpha,LLColor4::white,true);
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);gGL.setSceneBlendType(LLRender::BT_ALPHA);
    gGL.color4f(1.f,1.f,1.f,1.f);return true;
}
inline void controlBacking(S32 index,const LLRect& box,const LLColor4& color,F32 /*time*/=0.f)
{
    const auto& points=artwork.tiles[size_t(index)].outline;
    if(points.size()<3)return;
    const auto caps=frameCaps(box,llmax(8,ll_round(F32(box.getHeight())*(compassWarp ? .30f : .34f))));
    const auto map=[](F32 value,F32 length,F32 lo,F32 hi,F32 first,F32 last){
        if(value<lo)return value/lo*first;
        if(value>hi)return length-(1.f-value)/(1.f-hi)*last;
        return first+(value-lo)/(hi-lo)*(length-first-last);};
    const auto& material=artwork.originals[1];
    const auto uv=coverUV(material,box);
    const std::array<F32,2> center{.5f,.5f};
    const auto vertex=[&](const std::array<F32,2>& point,bool textured=false){
        const F32 x=map(point[0],F32(box.getWidth()),.26f,.74f,F32(caps.x),F32(caps.x));
        const F32 y=map(point[1],F32(box.getHeight()),.28f,.68f,F32(caps.bottom),F32(caps.top));
        const auto motion=motionAt(F32(box.mLeft)+x,F32(box.mBottom)+y);
        if(textured)
        {
            const F32 flow=std::sin(F_PI*point[0])*std::sin(F_PI*point[1]);
            const F32 alpha=color.mV[3];
            gGL.color4f(alpha*motion.light,alpha*motion.light,alpha*motion.light,alpha);
            gGL.texCoord2f(uv[0]+llclamp(x/F32(box.getWidth())+motion.du*flow,0.f,1.f)*(uv[2]-uv[0]),
                uv[1]+llclamp(y/F32(box.getHeight())+motion.dv*flow,0.f,1.f)*(uv[3]-uv[1]));
        }
        artVertex(F32(box.mLeft)+x,F32(box.mBottom)+y,&motion);};
    const auto fan=[&](bool textured=false){
        for(size_t i=0;i<points.size();++i){vertex(center,textured);vertex(points[i],textured);vertex(points[(i+1)%points.size()],textured);}
    };
    gGL.setSceneBlendType(LLRender::BT_ALPHA);
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);gGL.color4fv(color.mV);
    gGL.begin(LLRender::TRIANGLES);
    fan();
    gGL.end();
    if(material.texture)
    {
        gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
        gGL.getTexUnit(0)->bind(material.texture.get());
        const F32 alpha=color.mV[3];gGL.color4f(alpha,alpha,alpha,alpha);
        gGL.begin(LLRender::TRIANGLES);
        fan(true);
        gGL.end();gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
        gGL.setSceneBlendType(LLRender::BT_ALPHA);
        // A small theme-token veil keeps live glyphs readable while retaining
        // the original glass, fabric, water or paper artwork beneath them.
        static LLColor4 lastAverage,lastDark,lastLight,lastFace,lastInk;
        static F32 veil=.18f;
        const auto& ink=AeloAppearance::tokens.ink;
        const LLColor4 face(color.mV[0],color.mV[1],color.mV[2],1.f);
        if(lastAverage!=material.average||lastDark!=material.darkPatch||lastLight!=material.lightPatch||lastFace!=face||lastInk!=ink)
        {
            lastAverage=material.average;lastDark=material.darkPatch;lastLight=material.lightPatch;lastFace=face;lastInk=ink;veil=.18f;
            while(veil<1.f&&llmin(AeloAppearance::contrast(ink,AurexaProfileDraw::mix(material.darkPatch,face,veil)),
                AeloAppearance::contrast(ink,AurexaProfileDraw::mix(material.lightPatch,face,veil)))<4.5f)veil=llmin(1.f,veil+.10f);
        }
        gGL.color4f(color.mV[0],color.mV[1],color.mV[2],color.mV[3]*veil);
        gGL.begin(LLRender::TRIANGLES);
        fan();
        gGL.end();
    }
}
inline void cell(S32 index,const LLRect& box,F32 alpha)
{
    const auto& tile=bindCell(index);
    constexpr F32 gutter=.006f;
    quad(box,gutter*tile.usedU,gutter*tile.usedV,(1.f-gutter)*tile.usedU,(1.f-gutter)*tile.usedV,alpha);
}

inline void rail(const Sample& tile,S32 left,S32 right,S32 center,S32 thickness,F32 alpha,const LLColor4& tint)
{
    if(right<=left)return;
    // Turn the bezel's straight side into a connecting rail. Repeat short
    // sections so neither carved grain nor metal highlights are pulled across
    // a long text button. The crown is drawn separately over the join.
    const S32 natural=llmax(4,ll_round(F32(thickness)*.40f/.17f));
    const S32 count=llclamp((right-left+natural-1)/natural,1,24);
    gGL.color4f(tint.mV[0]*alpha,tint.mV[1]*alpha,tint.mV[2]*alpha,tint.mV[3]*alpha);
    gGL.begin(LLRender::TRIANGLES);
    for(S32 part=0;part<count;++part)
    {
        const S32 x0=left+(right-left)*part/count,x1=left+(right-left)*(part+1)/count;
        const S32 y0=center-thickness/2,y1=y0+thickness;
        const std::array<S32,4> x{x0,x1,x1,x0},y{y0,y0,y1,y1};
        const std::array<F32,4> u{.04f*tile.usedU,.04f*tile.usedU,.21f*tile.usedU,.21f*tile.usedU};
        const std::array<F32,4> v{.68f*tile.usedV,.28f*tile.usedV,.28f*tile.usedV,.68f*tile.usedV};
        for(const S32 vertex:{0,1,2,0,2,3}){
            const auto motion=motionAt(F32(x[vertex]),F32(y[vertex]));
            gGL.color4f(tint.mV[0]*alpha*motion.light,tint.mV[1]*alpha*motion.light,
                tint.mV[2]*alpha*motion.light,tint.mV[3]*alpha);
            gGL.texCoord2f(u[vertex],v[vertex]);artVertex(F32(x[vertex]),F32(y[vertex]),&motion);
        }
    }
    gGL.end();
}

// Border-only nine-slice: generated centers never cover live text or controls.
// Corners keep device-independent proportions instead of stretching a bitmap.
inline void border(S32 index,const LLRect& box,S32 corner,F32 alpha,const LLColor4& tint=LLColor4::white)
{
    if(box.getWidth()<8||box.getHeight()<8)return;
    constexpr F32 inset=.006f;
    const auto caps=frameCaps(box,corner);
    const bool icon=caps.icon;
    // Large square bezels retain their full sculpted proportions. Wide labels
    // use normal-sized end caps and an unstretched central crown/jewel.
    const S32 capX=caps.x,capTop=caps.top,capBottom=caps.bottom;
    const F32 sourcePixels=llmax(F32(capX)/.26f,llmax(F32(capTop)/.32f,F32(capBottom)/.28f));
    const auto& tile=bindCell(index,sourcePixels);
    const std::array<F32,4> u{inset*tile.usedU,.26f*tile.usedU,.74f*tile.usedU,(1.f-inset)*tile.usedU};
    const std::array<F32,4> v{inset*tile.usedV,.28f*tile.usedV,.68f*tile.usedV,(1.f-inset)*tile.usedV};
    const std::array<S32,4> x{box.mLeft,box.mLeft+capX,box.mRight-capX,box.mRight};
    const std::array<S32,4> y{box.mBottom,box.mBottom+capBottom,box.mTop-capTop,box.mTop};
    if(!icon)
    {
        rail(tile,x[1],x[2],box.mTop-capTop/2,llclamp(capTop/2,2,6),alpha,tint);
        rail(tile,x[1],x[2],box.mBottom+capBottom/2,llclamp(capBottom/2,2,6),alpha,tint);
    }
    for(S32 row=0;row<3;++row)for(S32 column=0;column<3;++column)
    {
        if(row==1&&column==1)continue;
        if(compassWarp&&row==2&&column==1)continue; // Live bearing labels own this gap; the crest has its own slot.
        LLRect target(x[column],y[row+1],x[column+1],y[row]);
        if(!icon&&column==1)
        {
            // Fill the join with a quiet edge; fit the illustrated centerpiece
            // to its source aspect rather than stretching it across the label.
            const S32 width=llmin(target.getWidth(),ll_round(F32(target.getHeight())*.48f/(row==0?.28f:.32f)));
            target.mLeft=box.getCenterX()-width/2;target.mRight=target.mLeft+width;
        }
        quad(target,u[column],v[row],u[column+1],v[row+1],alpha,tint);
    }
}

enum class Motion { Flap, Ripple, Rotate, Float, Steam, Pulse, Train, Paper, Cloth };
inline Motion motionFor(std::string_view id)
{
    if(id=="glasshouse"||id=="gothic_eclipse"||id=="moonveil"||id=="sakura_daydream"||id=="cozy_breeze")return Motion::Flap;
    if(id=="deep_current"||id=="seaside_reverie"||id=="chromaforge"||id=="velvet_hour"||id=="velvet_senpai")return Motion::Ripple;
    if(id=="contact_sheet"||id=="paper_district")return Motion::Paper;
    if(id=="sample_room")return Motion::Cloth;
    if(id=="mecha_pulse"||id=="arcade_cabinet"||id=="sunstone_relay")return Motion::Rotate;
    if(id=="lofi_afterhours")return Motion::Steam;
    if(id=="night_service")return Motion::Train;
    if(id=="kitty_hotline"||id=="static_hearts"||id=="crimson_court"||id=="lumen_grove")return Motion::Pulse;
    return Motion::Float;
}

// Animate only the original motif's vertices. Frame corners and live text never
// shift. A fixed mesh needs no allocations, render targets or network requests.
inline void motif(S32 index,const LLRect& available,F32 alpha,F32 time,std::string_view id)
{
    if(time<=0.f){fitted(index,available,alpha);return;}
    const LLRect box=fittedCell(index,available);
    const auto motion=motionFor(id);
    const F32 phase=time*F_TWO_PI/(motion==Motion::Flap?4.f:motion==Motion::Rotate?12.f:6.f)+F32(index)*.8f;
    const auto& tile=bindCell(index);
    const auto& content=artwork.tiles[size_t(index)].content;
    const auto vertex=[&](F32 x,F32 y){
        F32 px=(x-.5f)*F32(box.getWidth()),py=(y-.5f)*F32(box.getHeight());
        if(motion==Motion::Flap)px*=.76f+.24f*std::cos(phase);
        else if(motion==Motion::Ripple)px+=std::sin(phase+y*5.f)*y*F32(box.getWidth())*.025f;
        else if(motion==Motion::Steam){px+=std::sin(phase+y*7.f)*y*y*F32(box.getWidth())*.035f;py+=y*y*2.f*std::sin(phase*.5f);}
        else if(motion==Motion::Paper){py+=3.f*std::sin(phase+x*F_TWO_PI)*x*x;px+=.8f*std::sin(phase-y*F_TWO_PI)*y*y;}
        else if(motion==Motion::Cloth){py+=2.f*std::sin(phase+x*F_TWO_PI)*y*y;px+=.6f*std::sin(phase-y*F_TWO_PI);}
        else if(motion==Motion::Rotate){const F32 angle=.065f*std::sin(phase);const F32 xx=px;px=xx*std::cos(angle)-py*std::sin(angle);py=xx*std::sin(angle)+py*std::cos(angle);}
        else if(motion==Motion::Train)px+=F32(box.getWidth())*.025f*std::sin(phase*.5f);
        else if(motion==Motion::Float)py+=2.f*std::sin(phase*.5f);
        else {const F32 pulse=1.f+.025f*std::sin(phase);px*=pulse;py*=pulse;}
        gGL.texCoord2f((content[0]+x*(content[2]-content[0]))*tile.usedU,
            (content[1]+y*(content[3]-content[1]))*tile.usedV);
        gGL.vertex2f(F32(box.getCenterX())+px,F32(box.getCenterY())+py);
    };
    gGL.color4f(alpha,alpha,alpha,alpha);
    gGL.begin(LLRender::TRIANGLES);
    constexpr S32 mesh=6;
    for(S32 y=0;y<mesh;++y)for(S32 x=0;x<mesh;++x){
        const F32 u=F32(x)/mesh,v=F32(y)/mesh,uu=F32(x+1)/mesh,vv=F32(y+1)/mesh;
        vertex(u,v);vertex(uu,v);vertex(uu,vv);vertex(u,v);vertex(uu,vv);vertex(u,vv);
    }
    gGL.end();
}
inline void dockEnds(std::string_view id,const LLRect& box,F32 alpha,F32 time,bool vertical)
{
    const auto* original=AeloNativeOriginals::find(id);
    if(!original||!original->nativeDockEnds)return;
    const S32 end=dockEndGutter(vertical?box.getWidth():box.getHeight(),id);
    // Original sculpted end assets, rather than empty legacy tray outlines.
    // Vertical rails keep lamps, fabric and paper ornaments upright.
    if(vertical)
    {
        motif(4,LLRect(box.mLeft+2,box.mTop-2,box.mRight-2,box.mTop-end),alpha,time,id);
        motif(5,LLRect(box.mLeft+2,box.mBottom+end,box.mRight-2,box.mBottom+2),alpha,time,id);
    }
    else
    {
        motif(4,LLRect(box.mLeft+2,box.mTop-2,box.mLeft+end,box.mBottom+2),alpha,time,id);
        motif(5,LLRect(box.mRight-end,box.mTop-2,box.mRight-2,box.mBottom+2),alpha,time,id);
    }
}

inline bool draw(std::string_view id,Surface role,const LLRect& box,F32 alpha,
                 const LLColor4& surface,const LLColor4& /*accent*/,F32 hover=0.f,bool animate=true)
{
    if(!find(id)||box.isEmpty())return false;
    const bool ready=id==artwork.id&&artwork.texture;
    const F64 now=LLFrameTimer::getElapsedSeconds();
    const F32 artworkAlpha=ready&&artwork.motion?alpha*llclamp(F32((now-artwork.readyAt)/.16),0.f,1.f):alpha;
    const F32 time=artwork.motion?F32(std::fmod(now,24.)):0.f;
    const F32 pulse=.5f+.5f*std::sin(time*F_TWO_PI/8.f);
    const bool dock=role==Surface::Dock||role==Surface::VerticalDock;
    const bool window=role==Surface::Window||(role==Surface::Panel&&box.getHeight()>96)||role==Surface::Chat;
    // Adaptive effects select mesh detail; the resident's animation preference
    // controls whether artwork moves. Poor FPS must not silently freeze a theme.
    MotionScope motion(id,box,now,ready&&artwork.motion,animate,dock||role==Surface::Compass?1.25f:window?1.f:.65f);
    const F32 radius=id=="paper_district"||id=="contact_sheet"||id=="sample_room"?2.f:
        id=="mecha_pulse"||id=="chromaforge"||id=="sunstone_relay"?4.f:10.f;
    LLRect artBox(box);
    // Keep neighboring dock keys separate. The illustration owns this box;
    // enlarging every key made frames overlap and read as a blurry stack.
    // Hover changes the light on one bezel. Stacking the generated Hover image
    // over the base added its opaque halo and a second, differently shaped rim.
    const S32 state=role==Surface::Pressed?2:role==Surface::Selected?3:0;
    if(role==Surface::Compass&&!ready)
    {
        // Claim the surface while its authored image loads. A generic box here
        // made the retired compass appear to flash before the actual artwork.
    }
    else if(window)
        AurexaProfileDraw::rounded(box,radius,surface%alpha,surface%alpha);
    else if(!dock&&ready&&role!=Surface::Compass&&role!=Surface::Close&&role!=Surface::Minimize)
    {
        LLRect well(box);well.stretch(-1);
        controlBacking(state,well,surface%artworkAlpha,time);
    }
    // Claim native surfaces while loading. Falling through here painted the
    // retired theme first and replaced it one control at a time afterwards.
    if(!ready)
    {
        // A real loading failure must not leave the resident with bare glyphs.
        // This readable temporary surface never invokes retired theme artwork.
        if(artworkLoadFailed&&!window)
        {
            const LLRect fallback=role==Surface::Compass?compassLayout(id,box).body:box;
            AurexaProfileDraw::rounded(fallback,radius,surface%alpha,surface%alpha);
        }
        gGL.color4f(1.f,1.f,1.f,1.f);return true;
    }
    alpha=artworkAlpha;
    gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
    if(role==Surface::Close||role==Surface::Minimize)fitted(role==Surface::Close?11:12,box,alpha);
    else if(role==Surface::Compass)
    {
        const auto layout=compassLayout(id,box);
        if(artwork.originals[0].texture)picture(artwork.originals[0],layout.body,alpha);
        else
        {
            // Retain each original compass silhouette and its substantial
            // illustrated bezel; there is no shared thin capsule replacement.
            compassWarp=AeloNativeOriginals::find(id);compassWarpBox=box;
            controlBacking(0,box,surface%alpha,time);
            gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
            border(0,box,ll_round(F32(box.getHeight())*.30f),alpha);
            compassWarp=nullptr;
            motif(8,layout.leftWing,alpha,time,id);motif(9,layout.rightWing,alpha,time,id);
            motif(10,layout.crest,alpha,time,id);
        }
    }
    else
    {
        const S32 cap=window?26:dock?18:llmax(8,ll_round(F32(box.getHeight())*.34f));
        if(!dock)
        {
            if(window)
            {
                LLRect artShadow(artBox);artShadow.translate(0,-1);
                border(0,artShadow,cap,alpha*.45f,LLColor4::black);
            }
            const F32 feedback=role==Surface::Pressed?-.06f:role==Surface::Selected?.12f:.14f*llclamp(hover,0.f,1.f);
            const F32 light=window?1.f:1.f+feedback;
            border(window?0:state,artBox,cap,alpha,LLColor4(light,light,light,1.f));
        }
        if(dock)
        {
            const auto* original=AeloNativeOriginals::find(id);
            if(role==Surface::VerticalDock)
            {
                gGL.pushMatrix();gGL.translatef(F32(box.getCenterX()),F32(box.getCenterY()),0.f);
                gGL.rotatef(90.f,0.f,0.f,1.f);
                const LLRect horizontal(-box.getHeight()/2,(box.getWidth()+1)/2,(box.getHeight()+1)/2,-box.getWidth()/2);
                MotionScope horizontalMotion(id,horizontal,now,artwork.motion,animate,1.25f);
                if(original&&original->integratedDock)integratedDockPicture(artwork.originals[2],horizontal,alpha);
                else
                {
                    controlBacking(0,horizontal,surface%alpha,time);
                    gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
                    if(original&&original->dockIllustrated)widePicture(artwork.originals[2],horizontal,alpha);
                    else border(0,horizontal,llmax(8,ll_round(F32(box.getWidth())*.34f)),alpha);
                }
                gGL.popMatrix();
            }
            else
            {
                if(original&&original->integratedDock)integratedDockPicture(artwork.originals[2],box,alpha);
                else
                {
                    controlBacking(0,box,surface%alpha,time);
                    gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
                    if(original&&original->dockIllustrated)widePicture(artwork.originals[2],box,alpha);
                    else border(0,box,llmax(8,ll_round(F32(box.getHeight())*.34f)),alpha);
                }
            }
            dockEnds(id,box,alpha,time,role==Surface::VerticalDock);
        }
        if(window&&role!=Surface::Chat&&box.getWidth()>280&&box.getHeight()>160)
        {
            const S32 size=llmin(56,box.getWidth()/8);
            motif(13,LLRect(box.mLeft+6,box.mBottom+size+6,box.mLeft+size+6,box.mBottom+6),alpha*.84f,time,id);
            motif(14,LLRect(box.mRight-size-6,box.mBottom+size+6,box.mRight-6,box.mBottom+6),alpha*(.84f+.10f*pulse),time,id);
        }
    }
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    gGL.setSceneBlendType(LLRender::BT_ALPHA);
    // Motion is applied to the painted material/ornament mesh above, rather
    // than an unrelated dot traveling over otherwise static artwork.
    gGL.color4f(1.f,1.f,1.f,1.f);return true;
}

inline bool scene(std::string_view id,const LLRect& box,F32 alpha,F32 time)
{
    if(!find(id)||box.isEmpty())return false;
    if(id!=artwork.id||!artwork.texture)return true;
    if(artwork.motion)alpha*=llclamp(F32((LLFrameTimer::getElapsedSeconds()-artwork.readyAt)/.16),0.f,1.f);
    const S32 size=llclamp(box.getHeight()/5,48,180);
    const S32 x=box.mLeft+box.getWidth()/5,y=box.mBottom+box.getHeight()/4;
    gGL.blendFunc(LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA);
    motif(13,LLRect(x-size/2,y+size/2,x+size/2,y-size/2),alpha,time,id);
    const S32 xx=box.mLeft+box.getWidth()*2/5,yy=box.mBottom+box.getHeight()*3/4;
    motif(14,LLRect(xx-size/2,yy+size/2,xx+size/2,yy-size/2),alpha*.75f,time,id);
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    gGL.setSceneBlendType(LLRender::BT_ALPHA);
    gGL.color4f(1.f,1.f,1.f,1.f);return true;
}
}
