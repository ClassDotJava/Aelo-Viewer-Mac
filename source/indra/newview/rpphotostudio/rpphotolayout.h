/** Responsive native camera chrome; no SDK or renderer dependency. LGPL-2.1-only. */
#pragma once
#include <algorithm>
#include <array>
namespace RPPhotoStudio
{
struct Rect {int x=0,y=0,w=0,h=0;};
struct Layout
{
    bool compact=false;
    Rect header,brand,classic,exit,keep,quick,bottom,shutter,gallery,pro,status,timer,guides;
    Rect drawer,drawerTitle,drawerClose,tabs,review,reviewTitle,reviewSurface;
    std::array<Rect,8> actions{};
    std::array<Rect,4> lenses{};
    std::array<Rect,5> modes{};
    std::array<Rect,3> reviewActions{};
};
inline Layout layout(int w,int h)
{
    Layout p;if(w<1||h<1)return p;
    p.compact=w<900;const int top=p.compact?88:52,quick=w<650?124:p.compact?84:44,bottom=w<650?300:192;
    p.header={0,h-top,w,top};p.brand={12,top-40,std::max(120,w-560),28};
    if(p.compact){p.brand={12,48,w-24,28};const int third=(w-48)/3;p.keep={12,6,third,32};p.exit={24+third,6,third,32};p.classic={36+2*third,6,third,32};}
    else{p.classic={w-112,10,100,32};p.exit={w-228,10,104,32};p.keep={w-420,10,180,32};}
    p.quick={12,h-top-quick,w-24,quick};const int columns=w<650?3:p.compact?4:8,button=(w-24)/columns;
    for(int i=0;i<8;++i)p.actions[i]={(i%columns)*button,quick-38-(i/columns)*40,button-6,32};
    const int panel=std::min(720,w-24);p.bottom={(w-panel)/2,0,panel,bottom};
    for(int i=0;i<4;++i)p.lenses[i]={(panel-240)/2+i*60,w<650?216:bottom-36,54,28};
    const int modes=w<650?3:5,mode=(panel-16)/modes;
    for(int i=0;i<5;++i)p.modes[i]={8+(i%modes)*mode,w<650?172-(i/modes)*36:bottom-78,mode-4,32};
    const int side=std::min(104,(panel-100)/2);p.shutter={(panel-72)/2,w<650?52:40,72,72};p.gallery={12,w<650?69:54,side,38};p.pro={panel-side-12,w<650?69:54,side,38};p.status={8,4,panel-16,w<650?40:28};
    p.timer={12,bottom-36,88,28};p.guides={panel-98,bottom-36,90,28};
    const int dw=std::min(520,w-24),dh=std::max(80,h-top-quick-bottom-16),dx=w-dw-12,dy=bottom+8;
    p.drawer={dx,dy,dw,dh};p.drawerTitle={12,dh-42,dw-112,28};p.drawerClose={dw-88,dh-42,76,28};p.tabs={8,8,dw-16,dh-64};
    const int rw=w-24,rh=h-top-16;p.review={12,8,rw,rh};p.reviewTitle={16,rh-42,rw-32,28};p.reviewSurface={16,68,rw-32,std::max(1,rh-126)};
    const int third=(rw-48)/3;for(int i=0;i<3;++i)p.reviewActions[i]={16+i*(third+8),16,third,36};
    return p;
}
}
