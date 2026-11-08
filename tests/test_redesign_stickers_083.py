"""Group edit history and authored profile-studio geometry; no viewer build."""
from pathlib import Path
import unittest,xml.etree.ElementTree as E
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class StickerStudio(unittest.TestCase):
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
