/** Compile-time creator reservations. LGPL-2.1-only. */
#include "../source/indra/newview/llrphudlayout.h"
#include <array>

constexpr bool creatorMatrix()
{
    constexpr std::array<std::array<int,2>,3> screens{{{1920,1080},{2560,1440},{3840,2160}}};
    constexpr std::array<int,5> scales{60,80,100,125,150};
    for(const auto& screen:screens)for(const auto scale:scales)for(const bool compact:{false,true})for(const int count:{13,14,16})
    {
        const int width=screen[0]*100/scale,height=screen[1]*100/scale-80;
        const auto layout=RPHudLayout::creatorWorkspace(width,height,compact,0,count);
        const RPHudLayout::Bounds viewport{0,0,width,height};
        if(!viewport.contains(layout.header)||!viewport.contains(layout.dock)||
            !viewport.contains(layout.inspector)||!viewport.contains(layout.status))return false;
        if(layout.header.overlaps(layout.dock)||layout.dock.overlaps(layout.inspector)||
            layout.status.overlaps(layout.inspector)||layout.header.overlaps(layout.inspector))return false;
        for(int index=0;index<count;++index)
        {
            const int row=index/layout.columns,column=index%layout.columns;
            const int top=layout.dock.top-8-row*(layout.button+8);
            const int left=layout.dock.left+8+column*(layout.button+8);
            if(!layout.dock.contains({left,top-layout.button,left+layout.button,top}))return false;
        }
    }
    return true;
}
static_assert(creatorMatrix(),"Creator workspace reservations or tool targets exceed the required resolution/scale matrix");
int main(){return creatorMatrix()?0:1;}
