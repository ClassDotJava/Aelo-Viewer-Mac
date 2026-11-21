import unittest
from test_roleplay_stickers_083 import policy


class MeshBodyRegions(unittest.TestCase):
    def test_footless_bodies_cuffs_and_independent_overrides(self):
        policy(r'''
#include "rprigpreview/llrprigbodypolicy.h"
#include <cassert>
using namespace RPRigPreview::BodyPolicy;
void box(Extent& e,float x,float y,float z) {
    for(int i=0;i<4;++i) for(int n=0;n<8;++n)
        e.add((n&1)?x:-x,(n&2)?y:-y,(n&4)?z:-z);
}
int main() {
    Coverage reference{},body{};
    for(auto& region:reference)box(region,1,1,1);
    box(body[Torso],1,1,1);box(body[LeftHand],1,1,1);box(body[RightHand],1,1,1);
    auto replaced=replacements(reference,body,{});
    assert(replaced[Torso]&&replaced[LeftHand]&&replaced[RightHand]);
    assert(!replaced[Head]&&!replaced[LeftFoot]&&!replaced[RightFoot]);
    box(body[LeftFoot],1,1,1);
    replaced=replacements(reference,body,{});
    assert(replaced[LeftFoot]&&!replaced[RightFoot]);
    Mask standard{};standard[LeftHand]=true;
    replaced=replacements(reference,body,standard);
    assert(!replaced[LeftHand]&&replaced[RightHand]);
    Coverage cuff{};box(cuff[LeftHand],.05f,.05f,1);
    assert(!replacements(reference,cuff,{})[LeftHand]);
    Coverage loading{};
    for(bool hide:replacements(reference,loading,{}))assert(!hide);
    assert(region("mHandIndex3Left",Torso)==LeftHand);
    assert(region("mAnkleRight",Torso)==RightFoot);
    assert(region("mHead",Torso)==Head);
}
''', standard='c++20')
