"""Actual generated pixels, transparent reading wells, motion and release paths."""
import hashlib,importlib.util,json,math,sys,unittest
from pathlib import Path
from PIL import Image,ImageChops
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT/'design/decoration-art-2026'
NV=ROOT/'source/indra/newview';WEB=ROOT/'Decoration-Shop'

class DecorationArtwork(unittest.TestCase):
 def test_actual_native_draw_keeps_ornaments_proportional_and_text_clear(self):
  policy(r"""
#include "llaelodecorationgeometry.h"
#include <cassert>
#include <vector>
using namespace AeloDecorationGeometry;
int main(){
 for(const auto& art:AeloDecorationData::entries)
 for(const auto size:{std::array{80,80},std::array{600,96},std::array{360,460},std::array{650,780},std::array{1400,1000}})
 for(bool top:{false,true})for(bool bottom:{false,true}){
  Rect outer{10,size[1]+10,size[0]+10,10};int count=0;std::vector<std::array<int,2>> left;
  compose(art,outer,top,bottom,[&](Rect r,float u0,float v0,float u1,float v1){
   ++count;assert(r.width()>0&&r.height()>0);
   for(float uv:{u0,v0,u1,v1})assert(std::isfinite(uv)&&uv>=0.f&&uv<=1.f);
   const int bleed=std::string_view(art.kind)=="card"?4:0;
   assert(r.left>=outer.left-bleed&&r.right<=outer.right+bleed);
   assert(r.bottom>=outer.bottom-(art.chat&&!bottom?2:bleed)&&r.top<=outer.top+(art.chat&&!top?2:bleed));
   if(art.chat&&r.left==outer.left+6)left.push_back({r.bottom,r.top});
   if(std::string_view(art.kind)=="border")
    assert(std::abs(float(r.width())/r.height()-float(art.width)/art.height)<.035f);
  });
  assert(count>0&&count<1000);
  if(art.chat&&!top&&!bottom){
   std::sort(left.begin(),left.end());int covered=outer.bottom-2;
   for(const auto& edge:left){assert(edge[0]<=covered);covered=std::max(covered,edge[1]);}
   assert(covered>=outer.top+2);
  }
 }
}
""",standard='c++20')
 def test_every_official_frame_and_chat_has_new_generated_art(self):
  plan=json.loads((PROJECT/'plan.json').read_text());report=json.loads((PROJECT/'build-report.json').read_text())
  expansion=json.loads((PROJECT/'expansion-plan.json').read_text())
  expected={c+'_'+kind for source,kind,key in [(plan,'frame','frames'),(plan,'chat','chats'),(expansion,'border','borders'),(expansion,'nametag','nametags'),(expansion,'card','cards')] for c in source[key]}
  self.assertEqual((len(plan['frames']),len(plan['chats'])),(24,17))
  self.assertFalse(report['missing']);self.assertFalse(report['errors']);self.assertEqual({r['id'] for r in report['artwork']},expected)
  for row in report['artwork']:
   with self.subTest(id=row['id']):
    record=json.loads((PROJECT/'records'/(row['id']+'.json')).read_text())
    self.assertEqual(record['tool'],'built-in image_gen');self.assertTrue(record['prompt'])
    self.assertEqual(hashlib.sha256((ROOT/record['destination']).read_bytes()).hexdigest(),record['sha256'])
    with Image.open(NV/'skins/default/textures'/row['native']) as image:
     self.assertEqual(image.mode,'RGBA');self.assertLessEqual(max(image.size),2048);self.assertGreaterEqual(image.width,1024)
     l,t,r,b=row['margins'];opening=image.getchannel('A').crop((l,t,image.width-r,image.height-b))
     
     if row['kind']!='card':self.assertLessEqual(opening.getextrema()[1],2)
     ratio=min(1,(20 if row['kind'] in ('chat','nametag') else 120)/max(1,max(row['margins'])))
     self.assertEqual(row['insets'],[math.ceil(m*ratio)+12 for m in row['margins']])
    art=row['web'];self.assertEqual(art['source_sha256'],record['sha256'])
    with Image.open(WEB/art['animated'].lstrip('/')) as animation:
     self.assertGreaterEqual(animation.n_frames,24) # Lossy WebP may merge adjacent equivalent frames.
     durations=[]
     for frame in range(animation.n_frames):animation.seek(frame);animation.load();durations.append(animation.info['duration'])
     self.assertEqual(sum(durations),art['duration']*1000);self.assertLessEqual(max(durations),500 if art.get('web_pack') else 250)
     animation.seek(0);first=animation.convert('RGBA');animation.seek(animation.n_frames//4)
     self.assertIsNotNone(ImageChops.difference(first.convert('RGB'),animation.convert('RGB')).getbbox())
 def test_web_motion_matches_the_production_cpp_material_sampler(self):
  spec=importlib.util.spec_from_file_location('art_compiler',ROOT/'tools/build_decoration_art.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  checks=[]
  for alias in sorted(set(module.ALIASES.values())|set(module.KINDS)):
   _,period,amplitude=module.PROFILES[alias]
   for phase,x,y in [(0,.1,.9),(1.7,.7,.15),(6.28318530718,.3,.6)]:
    values=module.motion(module.KINDS[alias],phase,x,y,amplitude*.6)
    checks.append('{const auto p=AeloNativeMotion::sample(*AeloNativeMotion::find("'+alias+'"),'+str(float(phase))+'f,'+str(x)+'f,'+str(y)+'f,.6f);'+''.join('assert(std::abs(p.'+key+'-('+format(float(value),'.9f')+'f))<.00001f);' for key,value in zip(('dx','dy','du','dv','light'),values))+'}')
  policy('#include "../llui/llaelonativemotion.h"\n#include <cassert>\nint main(){'+''.join(checks)+'}',standard='c++20')
 def test_artwork_metadata_and_unknown_asset_paths_are_safe(self):
  sys.path.insert(0,str(WEB));import decoration_art
  self.assertEqual(len(decoration_art.INDEX),131)
  for ident,row in decoration_art.INDEX.items():
   item={'id':ident,'price':150};decoration_art.annotate(item)
   self.assertEqual(item['price'],150);self.assertEqual(item['artwork_v2'],row)
   for key in ('poster','animated'):self.assertIsNotNone(decoration_art.asset(row[key]))
  for path in ('/previews/decoration-art-v2/../../server.py','/previews/decoration-art-v2/not_existing-1234567890abcdef.webp'):
   self.assertIsNone(decoration_art.asset(path))
  creator={'id':'crimson_court_frame','custom':True,'artwork_v2':{}};decoration_art.annotate(creator);self.assertNotIn('artwork_v2',creator)

if __name__=='__main__':unittest.main()
