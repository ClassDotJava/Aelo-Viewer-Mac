"""Shoe contact: where a sole meets the floor, for real shoe shapes. Never builds a viewer."""
import unittest
from test_contact_ui_083 import compile_run


class ShoeContact(unittest.TestCase):
    def test_contact_height_for_shoe_shapes(self):
        compile_run(r'''
#include "llaurexashoecontact.h"
#include <cassert>
#include <cmath>
#include <vector>
using namespace AurexaShoeContact;
bool near(float a,float b){return std::abs(a-b)<.0005f;}
int main(){
 // Stiletto: a broad forefoot sole 12-20 mm up, and a heel tip of three vertices on the floor.
 std::vector<float> stiletto;
 for(int i=0;i<600;++i)stiletto.push_back(.012f+.008f*float(i%9)/8.f);
 for(float z:{0.f,.002f,.004f})stiletto.push_back(z);
 assert(near(contactHeight(stiletto),0.f));
 // A flat sneaker sole with one stray vertex far below: the stray is ignored.
 std::vector<float> sneaker(1500,.0f);sneaker.push_back(-.3f);
 assert(near(contactHeight(sneaker),0.f));
 // Two strays together are still not a sole when they are 5 cm apart.
 std::vector<float> strays(800,.01f);strays.push_back(-.4f);strays.push_back(-.35f);
 assert(near(contactHeight(strays),.01f));
 // A platform: everything high up.
 std::vector<float> platform(2000,.05f);
 assert(near(contactHeight(platform),.05f));
 // A low-poly boot with no tight cluster: its lowest percentile.
 std::vector<float> boot{-.22f,-.19f,-.18f};
 assert(near(contactHeight(boot),-.22f));
 // Bare feet of a mesh body: only foot-weighted vertices arrive, a sole at 0 with toes above.
 std::vector<float> foot;
 for(int i=0;i<120;++i)foot.push_back(.0f+.03f*float(i)/120.f);
 assert(near(contactHeight(foot),0.f));
 // Too few points: no sole.
 std::vector<float> two{.0f,.1f};
 assert(std::isinf(contactHeight(two)));
 // lowerSole keeps the lowest of several meshes.
 float sole=std::numeric_limits<float>::infinity();
 std::vector<float> a(100,.03f),b(100,.01f);
 assert(lowerSole(a,sole)&&near(sole,.03f));
 assert(lowerSole(b,sole)&&near(sole,.01f));
 assert(!lowerSole(a,sole)&&near(sole,.01f));
 // Sampling: a small face is read in full; a big one in proportion; never more than it has.
 assert(faceSamples(20,50000,6000)==20);
 assert(faceSamples(500,50000,6000)==60);
 assert(faceSamples(25000,50000,6000)==3000);
 assert(faceSamples(30,30,6000)==30);
 assert(faceSamples(0,100,6000)==0);
}
''')


    def test_height_settles_once_and_holds(self):
        compile_run(r'''
#include "llaurexashoecontact.h"
#include <cassert>
#include <cmath>
using namespace AurexaShoeContact;
int main(){
 // A standing animation lifts a heel now and then: the middle measurement wins.
 assert(std::abs(settledHeight({.080f,.081f,.079f,.130f,.080f,.020f,.081f}) - .080f) < .0005f);
 assert(std::abs(settledHeight({.10f,.20f}) - .15f) < .0001f);
 assert(std::isnan(settledHeight({})));
 assert(settleSamples >= 5);
 // The glide reaches the height and then stays exactly there.
 float h = 0.f;
 for (int i = 0; i < 60; ++i) h = glideTo(h, .09f);
 assert(h == .09f);
 assert(glideTo(.09f, .09f) == .09f);
}
''')

    def test_holds_until_the_outfit_changes(self):
        import pathlib
        source = (pathlib.Path(__file__).resolve().parents[1] / 'source' / 'indra' / 'newview' / 'llaurexashoes.cpp').read_text(encoding='utf-8')
        self.assertIn('signature==lockedSignature&&std::isfinite(lockedBase)', source)
        self.assertIn('AurexaShoeContact::settledHeight(pending)', source)
        # No more chasing the measurement every few frames.
        self.assertNotIn('last=AurexaShoeContact::advance(', source)


if __name__ == '__main__':
    unittest.main()
