"""Actual Spaces layer executor and eligibility policy; no viewer build/run."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1]


class SpacesDisplay(unittest.TestCase):
    def test_cards_stay_above_the_backdrop_when_search_keeps_focus(self):
        source = (ROOT/'source/indra/newview/rpspaces/llrpspacesoverview.cpp').read_text(encoding='utf-8')
        start = source.index('void Overview::raiseLayer()')
        method = source[start:source.index('void Overview::reshape(', start)]
        policy(r'''
#include <algorithm>
#include <array>
#include <vector>
#include <cassert>
struct Floater {bool visible=true;bool getVisible(){return visible;}};
struct Handle {Floater* p=nullptr;Floater* get()const{return p;}};
struct FloaterView {
 std::vector<Floater*> order;
 int moves=0;
 int getZOrder(Floater* p){return int(std::find(order.begin(),order.end(),p)-order.begin());}
 void sendChildToFront(Floater* p){++moves;order.erase(std::remove(order.begin(),order.end(),p),order.end());order.insert(order.begin(),p);}
} view,*gFloaterView=&view;
namespace RPSpaces {
struct Overview:Floater {struct Impl {std::array<Handle,12> cards;} data,*m=&data;void raiseLayer();};
'''+method+r'''
}
int main(){
 RPSpaces::Overview overview;std::array<Floater,12> cards;
 view.order.push_back(&overview);
 for(int n=0;n<12;++n){overview.m->cards[n].p=&cards[n];view.order.push_back(&cards[n]);}
 Floater* keyboardOwner=&overview;
 for(int focusChanges=0;focusChanges<100;++focusChanges){
  view.sendChildToFront(keyboardOwner); // Native refresh raises the search owner.
  overview.raiseLayer();
  auto backdrop=std::find(view.order.begin(),view.order.end(),&overview);
  for(auto& card:cards)assert(std::find(view.order.begin(),view.order.end(),&card)<backdrop);
  assert(keyboardOwner==&overview); // Raising the group does not steal typing focus.
  const auto priorMoves=view.moves;overview.raiseLayer();assert(view.moves==priorMoves);
 }
}
''', standard='c++20')
        native = (ROOT/'source/indra/llui/llfloater.cpp').read_text(encoding='utf-8')
        draw = native[native.index('void LLFloaterView::draw()'):native.index('LLRect LLFloaterView::getSnapRect()')]
        self.assertLess(draw.index('refresh();'), draw.index('overviewLayer();'))
        self.assertLess(draw.index('overviewLayer();'), draw.index('LLView::draw();'))

    def test_internal_overlays_are_not_user_windows_even_after_reloading_old_layouts(self):
        policy(r'''
#include "rpspaces/llrpspacespolicy.h"
#include <cassert>
int main(){
 for(auto name:{"aelo_flow","aelo_flow_status","aelo_spaces","aelo_spaces_card","aelo_spaces_switcher","grid_status","snapshot","notifications"})
  assert(!RPSpacesPolicy::userWindow(name));
 for(auto name:{"aurexa_inventory","im_container","aurexa_creator","aelo_outfit_catalog","preferences"})
  assert(RPSpacesPolicy::userWindow(name));
}
''', standard='c++20')


if __name__ == '__main__':
    unittest.main()
