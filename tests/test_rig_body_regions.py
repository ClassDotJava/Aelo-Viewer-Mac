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
    // A declared mesh body hides system hands even when its outline is
    // offset by the avatar's shape; a body without feet keeps them.
    Coverage shaped{};
    for(int n=0;n<40;++n)box(shaped[Torso],1,1,1);
    // Hands offset well outside the system hands' outline (a different shape).
    for(int n=0;n<800;++n)for(auto* e:{&shaped[LeftHand],&shaped[RightHand]})
        e->add(2.f+(n&1)*.5f,2.f+((n>>1)&1)*.5f,2.f+((n>>2)&1)*.5f);
    assert(!replacements(reference,shaped,{})[LeftHand]);
    auto declared=declaredReplacements(reference,shaped,{});
    assert(declared[LeftHand]&&declared[RightHand]&&declared[Torso]);
    // A mesh body hides the system feet as well, like its alpha in-world.
    assert(declared[LeftFoot]&&declared[RightFoot]);
    Mask feet{};feet[LeftFoot]=feet[RightFoot]=true;
    assert(!declaredReplacements(reference,shaped,feet)[LeftFoot]);
    Mask keep{};keep[RightHand]=true;
    assert(!declaredReplacements(reference,shaped,keep)[RightHand]);
}
''', standard='c++20')
