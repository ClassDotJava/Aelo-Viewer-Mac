#include "llaurexagraphics.h"
#include <cassert>
#include <limits>
#include <iostream>
int main() {
    using namespace AurexaGraphics;
    for (const auto& name : {"cinematic", "clean", "warm", "unknown"}) {
        const auto l=look(name);
        assert(l.contrast>=.85f && l.contrast<=1.2f);
        assert(l.saturation>=.7f && l.saturation<=1.25f);
        assert(l.warmth>=-.3f && l.warmth<=.3f);
        assert(l.strength>=0 && l.strength<=1);
        assert(l.exposure>=.5 && l.exposure<=4);
        assert(l.toneMix>=0 && l.toneMix<=1);
    }
    const auto everyday=quality("everyday"), high=quality("high"), photo=quality("photo");
    assert(!everyday.ssr && high.ssr && photo.ssr);
    assert(everyday.aa<high.aa && high.aa<photo.aa && photo.aa==3);
    assert(everyday.shadows==1 && high.shadows==2 && photo.shadowScale<=1.5f);
    assert(photo.probes<=128 && photo.anisotropy<=16);
    assert(quality("unknown").aa==everyday.aa);
    assert(bounded(std::numeric_limits<float>::quiet_NaN(),0,1,.5)==.5);
    assert(bounded(std::numeric_limits<float>::infinity(),0,1,.5)==.5);
    assert(bounded(-9,0,1,.5)==0 && bounded(9,0,1,.5)==1);
    std::cout<<"PASS graphics profiles: bounded parameters, conservative fallback and increasing quality cost.\n";
}
