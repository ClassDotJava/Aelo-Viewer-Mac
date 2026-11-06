#include "llaurexaoverhead.h"
#include <cassert>
#include <iostream>
int main()
{
    using AurexaChat::overheadLayout;
    // Visible glyphs retain the same ink opacity throughout a camera zoom.
    for (float angle : {2.01f,2.5f,3.f,4.99f,5.f,12.f,60.f})
        assert(AurexaChat::angularOpacity(angle,true)==1.f);
    assert(AurexaChat::angularOpacity(2.f,true)==0.f);
    assert(AurexaChat::angularOpacity(1.f,true)==0.f);
    assert(AurexaChat::angularOpacity(3.5f,false)==.5f);
    assert(AurexaChat::angularOpacity(7.f,false)==1.f);
    const auto name=overheadLayout(90,18,0,0,18);
    assert(name.speech_height==0 && name.height==name.name_height);
    const auto short_message=overheadLayout(90,18,30,16,18);
    const auto long_message=overheadLayout(90,18,298,180,18);
    // A growing message cannot stretch the independent badge or change its baseline.
    assert(short_message.name_width==name.name_width && long_message.name_width==name.name_width);
    assert(short_message.name_height==long_message.name_height);
    assert(short_message.speech_bottom==long_message.speech_bottom);
    assert(long_message.width>=long_message.speech_width);
    assert(long_message.height==long_message.speech_bottom+long_message.speech_height);
    // Pointer is seven pixels below the speech card; there must still be clear air.
    for (float gap : {-100.f,0.f,12.f,18.f,36.f,100.f})
    {
        auto box=overheadLayout(280,64,35,16,gap);
        assert(box.speech_bottom-7>box.name_height);
        assert(box.width>=box.name_width && box.width>=box.speech_width);
        assert(box.speech_width<box.name_width); // Long names never force a huge speech card.
        assert(box.speech_bottom-box.name_height>=12 && box.speech_bottom-box.name_height<=36);
    }
    const auto anonymous=overheadLayout(0,0,240,56,18);
    assert(anonymous.name_height==0 && anonymous.speech_bottom>=7);
    const auto empty=overheadLayout(0,0,0,0,18);
    assert(empty.width==0 && empty.height==0);
    std::cout << "PASS independent name/speech sizes, growth, bounds, pointer clearance and absent-name states.\n";
}
