// Compile with -std=c++17 -I source/indra/llui. Exercises the live dock policy.
#include "llaurexadock.h"
#include <cassert>
#include <cmath>
#include <iostream>
using AurexaDock::Visibility;
int main()
{
    Visibility dock;
    dock.update(0., 1.f/60.f, false, true, false, .8f);
    for(int frame=1;frame<=45;++frame) dock.update(frame/60.,1.f/60.f,false,true,false,.8f);
    assert(dock.amount==1.f); // no premature hiding before the grace period
    for(int frame=46;frame<=120;++frame) dock.update(frame/60.,1.f/60.f,false,true,false,.8f);
    assert(dock.amount==0.f); // eventually fully invisible, not a perpetual alpha tail
    for(int frame=121;frame<=150;++frame) dock.update(frame/60.,1.f/60.f,true,true,false,.8f);
    assert(dock.amount==1.f);
    for(int frame=151;frame<=180;++frame) dock.update(frame/60.,1.f/60.f,false,true,false,.8f);
    assert(dock.amount==1.f); // leaving the revealed dock restarts the delay
    dock.update(10.,1.f/60.f,false,true,true,.8f); assert(dock.amount==0.f);
    dock.update(10.1,1.f/60.f,true,true,true,.8f); assert(dock.amount==1.f);
    dock.update(100.,1.f/60.f,false,false,true,.8f); assert(dock.amount==1.f);
    dock.amount=.35f;
    dock.update(100.1,1.f/60.f,true,true,false,.8f,true);
    assert(dock.amount==.35f); // clicking during reveal cannot move the held target
    dock.update(100.2,1.f/60.f,true,true,false,.8f);
    assert(dock.amount>.35f);
    float slow=0.f,fast=0.f;
    for(int i=0;i<6;++i)slow=AurexaDock::approach(slow,1.f,1.f/30.f,.22f);
    for(int i=0;i<12;++i)fast=AurexaDock::approach(fast,1.f,1.f/60.f,.22f);
    assert(std::abs(slow-fast)<.00001f);
    assert(AurexaDock::approach(0.f,1.f,10.f,.22f)==1.f);
    assert(AurexaDock::magnification(0.f,100.f,1.25f)==1.25f);
    assert(AurexaDock::magnification(100.f,100.f,1.25f)==1.f);
    assert(AurexaDock::magnification(0.f,100.f,5.f)==1.3f);
    for(int size=32;size<=72;++size)
    {
        const auto geometry=AurexaDock::geometry(size,true,1.3f);
        const int spacing=size+geometry.gap;
        assert(geometry.size==size && geometry.labeled_width>=132);
        assert(AurexaDock::geometry(size,false,1.f).gap==6);
        for(int x=-150;x<=150;++x)
        {
            const float a=AurexaDock::magnification(float(x),spacing*1.6f,1.3f);
            const float b=AurexaDock::magnification(float(x-spacing),spacing*1.6f,1.3f);
            assert(a>=1.f && a<=1.3f && b>=1.f && b<=1.3f);
            const int ga=int(std::lround(size*(a-1.f)*.5f));
            const int gb=int(std::lround(size*(b-1.f)*.5f));
            assert(ga+gb<geometry.gap); // click targets never overlap, including between icons
            assert(ga<=geometry.padding && gb<=geometry.padding); // magnification stays inside reserved dock padding
        }
        assert(AurexaDock::magnification(0.f,spacing*1.6f,1.25f)>
               AurexaDock::magnification(float(spacing),spacing*1.6f,1.25f));
    }
    assert(AurexaDock::geometry(-1,true,5.f).size==32);
    assert(AurexaDock::geometry(999,true,5.f).size==72);
    std::cout << "PASS dock delay, reveal, reduced motion, pinned visibility, frame-rate independence, zoom limits and non-overlapping targets.\n";
}
