"""Group edit history and authored profile-studio geometry; no viewer build."""
from pathlib import Path
import unittest,xml.etree.ElementTree as E
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class StickerStudio(unittest.TestCase):
 def test_profile_stickers_draw_after_cards_frames_and_media(self):
  profile=(N/'llpanelprofile.cpp').read_text(encoding='utf-8')
  start=profile.index('void LLPanelProfileSecondLife::draw()')
  draw=profile[start:profile.index('bool LLPanelProfileSecondLife::handleMouseDown(',start)]
  stickers=draw.index('AurexaStickers::draw(')
  for operation in ('LLPanel::draw();','AurexaShop::drawProfile(', 'AurexaShop::drawCardFrame(', 'logo->draw('):
   self.assertGreater(stickers,draw.rindex(operation),operation)
  self.assertIn('AurexaStickers::Layer::Foreground',draw)
  self.assertNotIn('AurexaStickers::Layer::Behind',draw)
  self.assertNotIn('protectedAreas',draw)
  source=(N/'llaurexastickers.cpp').read_text(encoding='utf-8')
  self.assertIn('row["layer"]="top"',source)
  self.assertNotIn('getChild<LLComboBox>("placement_layer")',source)
  xui=E.parse(N/'skins/default/xui/en/floater_aurexa_stickers.xml').getroot()
  self.assertEqual(xui.find('.//*[@name="placement_layer"]').tag,'text')
 def test_free_top_layer_masks_the_union_of_protected_cards(self):
  source=(N/'llaurexastickers.cpp').read_text(encoding='utf-8')
  start=source.index('std::size_t visibleStickerPieces(')
  function=source[start:source.index('\n\n}',start)]
  policy(r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <span>
struct LLRect {
 int mLeft, mTop, mRight, mBottom;
 bool isEmpty() const {return mLeft>=mRight || mBottom>=mTop;}
 void intersectWith(const LLRect& other) {
  mLeft=std::max(mLeft,other.mLeft); mRight=std::min(mRight,other.mRight);
  mTop=std::min(mTop,other.mTop); mBottom=std::max(mBottom,other.mBottom);
 }
 bool contains(int x,int y) const {return mLeft<=x&&x<mRight&&mBottom<=y&&y<mTop;}
};
'''+function+r'''
int main(){
 const LLRect sticker{0,40,40,0};
 const std::array<LLRect,3> protectedAreas{{{0,35,20,10},{15,30,28,5},{35,40,40,0}}};
 std::array<LLRect,80> pieces;
 const auto count=visibleStickerPieces(sticker,protectedAreas,pieces);
 for(int x=0;x<40;++x)for(int y=0;y<40;++y){
  const bool protectedPixel=std::any_of(protectedAreas.begin(),protectedAreas.end(),
     [=](const auto& rect){return rect.contains(x,y);});
  const auto inside=std::count_if(pieces.begin(),pieces.begin()+count,
     [=](const auto& rect){return rect.contains(x,y);});
  assert(inside == (protectedPixel ? 0 : 1));
 }
}
''', standard='c++20')
 def test_group_history_undo_redo_branching_and_bounds(self):
  policy(r'''
#include "llaurexastickerhistory.h"
#include <cassert>
#include <vector>
int main(){AurexaStickerHistory<std::vector<int>> h;std::vector<int> rows={1,2};h.remember(rows);rows={3,4};assert(h.undo(rows)&&rows==std::vector<int>({1,2}));assert(h.redo(rows)&&rows==std::vector<int>({3,4}));assert(h.undo(rows));h.remember(rows);rows={5};assert(!h.redo(rows));for(int i=0;i<100;++i){h.remember(rows);rows={i};}int count=0;while(h.undo(rows))++count;assert(count==64);h.clear();assert(!h.undo(rows)&&!h.redo(rows));}
''')
 def test_library_and_precision_controls_do_not_overlap(self):
  path=N/'skins/default/xui/en/floater_aurexa_stickers.xml'
  self.assertEqual(authored_collisions(path),[])
  root=E.parse(path).getroot()
  for name in ['search','category','library_host','favorite','undo','redo','copy','paste','flip_x','flip_y','save']:
   self.assertIsNotNone(root.find('.//*[@name="'+name+'"]'),name)
if __name__=='__main__':unittest.main()
