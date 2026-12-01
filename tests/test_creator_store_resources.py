"""Native store layout, payload lock and lifetime contracts; no viewer launch."""
import build_test_support
from pathlib import Path
import json
import unittest
import xml.etree.ElementTree as ET
from test_contact_ui_083 import compile_run

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


class CreatorStoreResources(unittest.TestCase):
    def test_padded_artwork_preserves_rows_and_clipped_geometry(self):
        compile_run(r'''
#include "rpstorebuilder/llrpstorebuilderpolicy.h"
#include <cassert>
#include <cmath>
using namespace RPStoreBuilder::Policy;
int main(){
 for(int height:{1,128,200,240,960,1440,2048,2160,3072,4096}){
  int visited=0;
  for(int bottom=0;bottom<height;){
   const auto tile=strip(height,bottom);
   assert(tile.height>0&&(tile.height&(tile.height-1))==0);
   assert(tile.content+tile.gutter<=tile.height);
   for(int row=0;row<tile.content;++row){assert(sourceRow(tile,row+tile.gutter,height)==visited);++visited;}
   assert(sourceRow(tile,0,height)==std::max(0,bottom-tile.gutter));
   bottom+=tile.content;
  }
  assert(visited==height);
 }
 assert(uploadBytes(3840,2160)<40u*1024u*1024u);
 assert(uploadBytes(320,200)==512u*256u*4u);
 assert(uploadBytes(0,20)>gpuBudget);
 // The two clipped triangles must cover the band once, including boundary vertices.
 const Point triangles[2][3]={{{0,0},{100,0},{100,100}},{{0,0},{100,100},{0,100}}};
 float area=0;
 for(const auto& triangle:triangles){Point output[8];int n=clipTriangle(triangle,23,61,output);assert(n>=3&&n<=7);
  for(int i=0;i<n;++i){assert(output[i].y>=23&&output[i].y<=61);const auto a=output[i],b=output[(i+1)%n];area+=a.x*b.y-b.x*a.y;}}
 assert(std::abs(area*.5f-3800.f)<.01f);
 Point empty[8];assert(clipTriangle(triangles[0],101,120,empty)==0);
}''','c++20')

    def test_directory_geometry_and_density_matrix(self):
        compile_run(r'''
#include "rpstorebuilder/llrpstorebuilderpolicy.h"
#include <cassert>
using namespace RPStoreBuilder;
int main(){
 for(const auto resolution:{1920,2560,3840})for(const float scale:{.6f,.8f,1.f,1.25f,1.5f}){
  const int width=static_cast<int>(resolution/scale);
  const auto plan=Policy::grid(std::min(width-40,1100));
  assert(plan.columns>=1&&plan.columns<=4&&plan.cell>=200);
  assert(32+plan.columns*plan.cell+16*(plan.columns-1)<=plan.width);
  assert(plan.height>0);
  assert(Policy::enoughPixels(4096,960,scale));
  assert(!Policy::enoughPixels(16,960,scale));
 }
 assert(Policy::asset("0123456789abcdef0123456789abcdef"));
 assert(!Policy::asset("../../private"));assert(!Policy::store("store_../../secret"));
 assert(Policy::gpuBudget==64u*1024u*1024u&&Policy::pageLimit==24);
}''','c++20')

    def test_native_controls_registered_and_named(self):
        registry=(NV/'llviewerfloaterreg.cpp').read_text(encoding='utf-8')
        for name,file in [('rp_creator_stores','floater_rp_creator_stores.xml'),('rp_store_editor','floater_rp_store_editor.xml')]:
            self.assertIn('LLFloaterReg::add("'+name+'"',registry)
            tree=ET.parse(NV/'skins/default/xui/en'/file).getroot()
            names=[x.get('name') for x in tree.iter() if x.get('name')]
            self.assertEqual(len(names),len(set(names)))
            self.assertLessEqual(int(tree.get('min_height')),560)
        browser=(NV/'rpstorebuilder/llrpstorebuilder.cpp').read_text(encoding='utf-8')
        self.assertIn('pending.clear()',browser)
        self.assertIn('gAgent.prefersAdult()',browser)
        self.assertIn('gFocusMgr.getAppHasFocus()',browser)
        self.assertIn('LLMuteList::getInstance()->isMuted',browser)
        self.assertIn('if(!state.current()',browser)
        self.assertIn('AurexaRP::writeJSON',browser)
        self.assertIn('masked=true',browser)
        fonts=ET.parse(NV/'skins/default/xui/en/fonts.xml').getroot()
        sizes={x.get('name') for x in fonts.findall('font_size')}
        self.assertIn('Large',sizes)
        self.assertIn('heading?"Large":"Medium"',browser)
        self.assertIn('Policy::uploadBytes',browser)
        editor=(NV/'rpstorebuilder/llrpstoreeditor.cpp').read_text(encoding='utf-8')
        self.assertIn('setCommitOnSelectionChange(false)',editor)
        self.assertIn('const LLSD& doc=design;',editor)
        self.assertIn('s.previewAfterSave',editor)

    def test_data_is_not_executable_or_commerce_authority(self):
        import sys
        sys.path.insert(0,str(ROOT/'Decoration-Shop'))
        from store_builder_schema import SCHEMA,default_design,validate
        for field in ['price','owned','verified','html','css','javascript','iframe']:
            with self.assertRaises(ValueError):validate(dict(default_design(),**{field:True}))
        self.assertEqual(SCHEMA['properties']['blocks']['maxItems'],32)

    def test_source_payloads_match_manifest(self):
        import sys
        sys.path.insert(0,str(ROOT));from aelo_theme_update import digest
        lock=json.loads((ROOT/'source-lock.json').read_text(encoding='utf-8'))
        for path in [*sorted((NV/'rpstorebuilder').glob('*')),NV/'skins/default/xui/en/floater_rp_creator_stores.xml',NV/'skins/default/xui/en/floater_rp_store_editor.xml']:
            name=path.relative_to(ROOT/'source').as_posix()
            self.assertEqual(lock['prepared_083_themes_sha256'].get(name),digest(path),name)


if __name__=='__main__':unittest.main()
