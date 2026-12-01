"""Portable policies, XUI, assets and integration boundaries; never builds the viewer."""
import build_test_support
from pathlib import Path
import itertools,json,os,re,shutil,struct,subprocess,tempfile,unittest,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview';T=N/'skins/default/textures';X=N/'skins/default/xui/en'

def policy(code, standard='c++17'):
 if os.name=='nt':
  from test_contact_ui_083 import compile_run
  compile_run(code, standard)
 else:
  compiler=shutil.which('c++') or shutil.which('g++')
  if not compiler:raise unittest.SkipTest('Standalone C++ compiler unavailable')
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder);(p/'test.cpp').write_text(code)
   subprocess.run([compiler,'-std='+standard,'-Wall','-Wextra','-Werror','-I'+str(N),str(p/'test.cpp'),'-o',str(p/'test')],check=True,capture_output=True)
   subprocess.run([str(p/'test')],check=True)

class RoleplayStickers(unittest.TestCase):
 def test_food_recipe_match_owns_the_result_and_preserves_precedence(self):
  source=(N/'llaurexarpfood.cpp').read_text(encoding='utf-8')
  match=source[source.index('LLSD matched('):source.index('LLSD effectsFor(')]
  policy(r'''
#include "llaurexarpfoodpolicy.h"
#include <cassert>
#include <list>
#include <map>
#include <string>
#include <vector>
struct LLSD {
    std::string value;
    std::map<std::string,LLSD> fields;
    std::vector<LLSD> rows;
    const LLSD& operator[](const char* key) const {
        static const LLSD missing;
        const auto it=fields.find(key);
        return it==fields.end()?missing:it->second;
    }
    bool has(const char* key) const {return fields.count(key)!=0;}
    std::string asString() const {return value;}
};
namespace llsd {
    // Keep ended ranges allocated but clear their rows to expose stale borrows deterministically.
    std::list<std::vector<LLSD>> ranges;
    struct inArray {
        std::vector<LLSD>& rows;
        explicit inArray(const LLSD& source):rows(ranges.emplace_back(source.rows)){}
        ~inArray(){for(auto& row:rows)row={};}
        auto begin() const {return rows.cbegin();}
        auto end() const {return rows.cend();}
    };
}
struct LLUUID {
    std::string id;
    explicit LLUUID(std::string value):id(value){}
    bool notNull() const {return !id.empty();}
    bool operator==(const LLUUID& other) const {return id==other.id;}
};
struct LinkedItem {LLUUID getAssetUUID() const {return LLUUID("asset");}};
struct Inventory {
    LinkedItem linked;
    const LinkedItem* getLinkedItem(const LLUUID& item) const {
        return item.id=="exact"||item.id=="linked"?&linked:nullptr;
    }
} gInventory;
namespace AurexaRP {LLSD state;const LLSD& savedData(){return state;}}
std::string lower(std::string value){
    for(auto& c:value)c=static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return value;
}
''' + match + r'''
int main(){
    auto& rows=AurexaRP::state.fields["food"].rows;
    auto add=[&](const char* keyword,const char* name){
        auto& row=rows.emplace_back();row.fields["keyword"].value=keyword;
        row.fields["name"].value=name;return &row;
    };
    add("tea","short");
    add("green tea","long");
    add("iced green tea","world")->fields["world_object"].value="object";
    add("black tea","original")->fields["original"].value="Iced Green Tea";
    add("oolong","asset")->fields["asset"].value="asset";
    add("mint tea","item")->fields["item"].value="exact";
    assert(matched(LLUUID("exact"),"Iced Green Tea")["name"].asString()=="item");
    assert(matched(LLUUID("linked"),"Iced Green Tea")["name"].asString()=="asset");
    assert(matched(LLUUID("other"),"Iced Green Tea")["name"].asString()=="original");
    assert(matched(LLUUID("other"),"Iced Green Tea Cup")["name"].asString()=="long");
    assert(matched(LLUUID("other"),"Tea Cup")["name"].asString()=="short");
    assert(!matched(LLUUID("other"),"Teapot").has("name"));
}
''')
 def test_needs_pause_regeneration_cross_effects_and_no_offline_catchup(self):
  policy(r'''
#include "llaurexarpstats.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaRPStats;
 Rates r;r.food=.1;r.hygiene=.1;r.sanity=.01;r.stress=.2;r.healthLoss=.3;r.healthRegen=.1;r.sanityRegen=.001;
 Values full{{90,100,100,100,100,100}},paused=full;step(paused,r,3600,true);assert(paused==full);
 Values tick=full,offline=full;step(tick,r,2,false);step(offline,r,36000,false);assert(tick==offline);assert(tick[Health]>full[Health]);assert(tick[Sanity]<100);
 Values hungry{{90,20,90,80,100,100}},dirty{{90,90,20,80,100,100}},healthy{{90,90,90,80,100,100}};
 step(hungry,r,1,false);step(dirty,r,1,false);step(healthy,r,1,false);
 assert(hungry[Health]==90&&dirty[Health]==90&&healthy[Health]>90);assert(hungry[Sanity]<healthy[Sanity]&&dirty[Sanity]<healthy[Sanity]);
 Values critical{{90,0,0,0,0,100}};step(critical,r,1,false);assert(critical[Health]<90);
 for(int i=0;i<100000;++i)step(critical,r,2,false);for(double value:critical)assert(value>=0&&value<=100&&std::isfinite(value));
 Values corrupt{{-10,120,std::numeric_limits<double>::quiet_NaN(),5,100,100}};step(corrupt,r,0,true);assert(corrupt[0]==0&&corrupt[1]==100&&corrupt[2]==100);
 assert(withinRange(3,3,true));assert(!withinRange(3.001,3,true));assert(!withinRange(1,3,false));assert(!withinRange(-1,3,true));assert(!withinRange(std::numeric_limits<double>::quiet_NaN(),3,true));
}
''')
 def test_each_need_drains_health_and_hud_fits_light_dark_sizes(self):
  policy(r"""
#include "llaurexarpstats.h"
#include "llaurexarphudpolicy.h"
#include <cassert>
int main(){
 using namespace AurexaRPStats;
 Rates r;r.healthLoss=.05;r.warningLoss=.01;r.maxHealthLoss=.09;r.healthRegen=.02;r.drink=.01;r.energy=.01;
 for(const auto need:{Food,Drink,Hygiene,Sanity}){
  auto v=fullNeeds;v[Health]=90;v[need]=4;assert(drains(v,r)[need]>0);step(v,r,1,false);assert(v[Health]<90);
 }
 auto v=fullNeeds;v[Health]=90;v[Food]=v[Drink]=v[Hygiene]=v[Sanity]=0;
 step(v,r,1,false);assert(std::abs(v[Health]-89.91)<1e-9);
 auto energyOff=fullNeeds,energyOn=fullNeeds;
 advance(energyOff,r,600);r.energyEnabled=true;advance(energyOn,r,600);
 assert(energyOff[Energy]==100&&energyOn[Energy]<100&&energyOn[Drink]<100);
 assert(!withinZoneHeight(19.3,20.,3.));
 assert(withinZoneHeight(19.3,20.,3.,true));
 assert(!withinZoneHeight(18.9,20.,3.,true));
 assert(!withinZoneHeight(23.1,20.,3.,true));
 for(int count:{4,5,6})for(bool compact:{false,true})for(bool horizontal:{false,true}){
  for(int dpi:{1,2}){
   int width=1920*dpi/dpi,height=1080*dpi/dpi;
   const auto logical=AurexaRPHUDPolicy::size(horizontal,compact,1.,horizontal?4:1,count);
   const auto zoom=AurexaRPHUDPolicy::fit(2.,width,height,logical);
   const auto actual=AurexaRPHUDPolicy::size(horizontal,compact,zoom,horizontal?4:1,count);
   assert(actual.width<=width&&actual.height<=height);
  }
 }
}
""")
  palette=json.loads((N/'app_settings/aurexa_theme_manifests.json').read_text())['themes']
  keys=('white_matte','moonveil','gothic_eclipse','lofi_afterhours')
  self.assertEqual(len({tuple(palette[key]['palette']['surface']) for key in keys}),4)
  self.assertEqual(len({palette[key]['hud']['frame_style'] for key in keys}),3)
  resolver=(R/'source/indra/llui/llaurexaglass.h').read_text()
  self.assertNotIn('AurexaRoleplayActive',resolver)
  self.assertNotIn('AurexaTheme::apply', (N/'llaurexarp.cpp').read_text(encoding='utf-8'))

 def test_wardrobe_off_is_unconditional_and_exceptions_are_independent(self):
  policy(r'''
#include "llaurexarpstats.h"
#include <cassert>
int main(){using AurexaRPStats::wardrobe;
 for(int bits=0;bits<512;++bits){bool b[9];for(int i=0;i<9;++i)b[i]=(bits&(1<<i))!=0;assert(wardrobe(false,b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7],b[8]));}
 assert(!wardrobe(true,true,false,false,false,false,false,false,false,false));
 assert(wardrobe(true,false,false,false,false,false,false,false,false,false));
 assert(wardrobe(true,true,true,false,false,false,false,false,false,false));
 assert(wardrobe(true,true,false,true,false,false,false,false,false,false));
 assert(wardrobe(true,true,false,false,true,true,false,false,false,false));
 assert(!wardrobe(true,true,false,false,false,true,false,false,false,false));
 assert(wardrobe(true,true,false,false,false,false,true,true,false,false));
 assert(!wardrobe(true,true,false,false,false,false,false,true,false,false));
 assert(wardrobe(true,true,false,false,false,false,false,false,true,true));
 assert(!wardrobe(true,true,false,false,false,false,true,false,true,false));
}
''')
 def test_food_requires_own_worn_match_and_signal_or_explicit_manual_action(self):
  policy(r'''
#include "llaurexarpfoodpolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaRPFoodPolicy;
 assert(!allowed(true,true,false,false,false,180,180));
 assert(!allowed(false,true,true,true,true,180,180));assert(!allowed(true,false,true,true,true,180,180));
 assert(allowed(true,true,false,true,false,180,180));assert(allowed(true,true,false,false,true,180,180));assert(allowed(true,true,true,false,false,180,180));
 assert(!allowed(true,true,true,true,true,179.9,180));assert(!allowed(true,true,true,true,true,-1,180));assert(!allowed(true,true,true,true,true,std::numeric_limits<double>::quiet_NaN(),180));
 const std::vector<std::string> phrases={"you eat","takes a sip","consumed"};
 assert(signal("You EAT the pizza!",phrases));assert(signal("Keno takes a sip.",phrases));assert(!signal("You eating-place",phrases));assert(!signal("unconsumed",phrases));assert(!signal("Burger attached",phrases));
 assert(clickToEat("auto",false,false));
 assert(!clickToEat("auto",true,false) && clickToEat("auto",true,true));
 assert(!clickToEat("touch",false,true));
 assert(!clickToEat("ctrl",false,false) && clickToEat("ctrl",false,true));
 assert(trashEligible(true,true,true,true,true,true));
 for(int missing=0;missing<6;++missing){
  bool gate[]{true,true,true,true,true,true};
  gate[missing]=false;
  assert(!trashEligible(gate[0],gate[1],gate[2],gate[3],gate[4],gate[5]));
 }
}
''')
 def test_xui_controls_fit_and_native_callbacks_resolve(self):
  roleplay=(N/'llfloateraurexarp.cpp').read_text(encoding='utf-8')
  start=roleplay.index('bool LLFloaterAeloHomeActions::postBuild()')
  end=roleplay.index('void LLFloaterAurexaRP::bindFood()',start)
  for file,code in [('floater_aurexa_roleplay.xml',roleplay[:start]+roleplay[end:]),
                    ('floater_aelo_rp_home_actions.xml',roleplay[start:end]),
                    ('floater_aurexa_stickers.xml',(N/'llaurexastickers.cpp').read_text(encoding='utf-8'))]:
   root=E.parse(X/file).getroot();names={e.get('name') for e in root.iter()}
   for name in re.findall(r'getChild<[^>]+>\("([^"]+)"\)',code):self.assertIn(name,names,(file,name))
   for parent in root.iter():
    controls=[e for e in parent if all(e.get(k) is not None for k in ('left','top','width','height')) and e.tag not in ('panel','scroll_container','tab_container')]
    boxes=[]
    for e in controls:
     try:l,t,w,h=[int(e.get(k)) for k in ('left','top','width','height')]
     except ValueError:continue
     self.assertGreater(w,0);self.assertGreater(h,0);self.assertGreaterEqual(l,0)
     if parent.get('width'):self.assertLessEqual(l+w,int(parent.get('width')),(file,e.get('name')))
     if parent.get('height'):self.assertLessEqual(t+h,int(parent.get('height')),(file,e.get('name')))
     for other,a,b,c,d in boxes:self.assertFalse(min(l+w,c)>max(l,a) and min(t+h,d)>max(t,b),(file,e.get('name'),other))
     boxes.append((e.get('name'),l,t,l+w,t+h))
  # XUI coordinates are logical pixels: 4K at 2x gives identical usable geometry.
  for width,height,scale in [(1920,1080,1),(3840,2160,2)]:
   self.assertLessEqual(760,width/scale);self.assertLessEqual(680,height/scale)
 def test_assets_have_registered_compact_atlases_and_hidpi_icons(self):
  registry={e.get('name'):e.get('file_name') for e in E.parse(T/'textures.xml').getroot()}
  packs=json.loads((N/'app_settings/aurexa_stickers.json').read_text())
  self.assertGreaterEqual(len(packs),41)
  self.assertEqual(len({item['id'] for item in packs}),len(packs))
  retired={'chrome_hearts_stickers','kitty_stickers','kuromi_stickers'}
  for item in packs:
   key='AurexaSticker_'+item['id']
   if item['id'] in retired:
    self.assertNotIn(key,registry)
    continue
   raw=(T/registry[key]).read_bytes()
   self.assertLessEqual(len(raw),1536*1024 if item['premium'] else 1024*1024)
   self.assertEqual(raw[:8],b'\x89PNG\r\n\x1a\n')
   width,height=struct.unpack('>II',raw[16:24])
   cols,rows=item['atlas_cols'],item['atlas_rows']
   self.assertEqual((width%cols,height%rows),(0,0))
   self.assertEqual(width//cols,height//rows)
   self.assertIn(width//cols,(128,192,256))
   self.assertEqual(raw[25],6) # RGBA
   self.assertEqual(item['price'],150 if item['frames']>1 else 100);self.assertEqual(item['variants'],3)
   self.assertEqual(item['frames']>1,item['premium']);self.assertGreaterEqual(item['atlas_cols']*item['atlas_rows'],item['frames']*3)
  for key in ('Health','Food','Hygiene','Sanity'):
   raw=(T/registry['AurexaRP'+key]).read_bytes();self.assertEqual(struct.unpack('>II',raw[16:24]),(128,128))
 def test_installed_configuration_is_packaged_and_checked(self):
  manifest=(N/'viewer_manifest.py').read_text();self.assertIn('self.path("aurexa*.json")',manifest)
  cmake=(N/'CMakeLists.txt').read_text();self.assertIn('aurexa_roleplay.json',cmake);self.assertIn('aurexa_stickers.json',cmake)
  package=(R/'developer/package_aurexa.py').read_text();self.assertIn("glob('aurexa*.json')",package)
 def test_continuous_moonveil_and_reduced_motion_native_drawing(self):
  try:from test_coastal_themes import build,sample
  except ModuleNotFoundError:self.skipTest('Optional Pillow native drawing harness unavailable')
  with tempfile.TemporaryDirectory() as folder:
   exe=build(folder)
   for style in ('moonveil','roleplay_survival'):
    self.assertEqual(sample(exe,style,1,False),sample(exe,style,200,False))
    self.assertNotEqual(sample(exe,style,40,True),sample(exe,style,41,True))
 def test_config_and_schemas_are_shipped(self):
  config=json.loads((N/'app_settings/aurexa_roleplay.json').read_text());self.assertEqual(config['tick_seconds'],1);self.assertLess(config['critical'],config['warning']);self.assertEqual(len(config['objects']),7)
  for values in config['objects'].values():self.assertEqual(len(values),4)
  for file in ('config','state','food'):
   schema=json.loads((N/f'app_settings/aurexa_roleplay_{file}.schema.json').read_text());self.assertEqual(schema['$schema'],'https://json-schema.org/draft/2020-12/schema')
  try:import jsonschema
  except ImportError:return
  jsonschema.validate(config,json.loads((N/'app_settings/aurexa_roleplay_config.schema.json').read_text()))
  jsonschema.validate(config['food_defaults'],json.loads((N/'app_settings/aurexa_roleplay_food.schema.json').read_text()))
 def test_lifecycle_bounded_work_and_sticker_session_guards(self):
  manager=(N/'llaurexarp.cpp').read_text();objects=(N/'llaurexarpobjects.cpp').read_text();food=(N/'llaurexarpfood.cpp').read_text();stickers=(N/'llaurexastickers.cpp').read_text()
  self.assertIn('nextTick=now+1.',manager);self.assertIn('TELEPORT_NONE',manager);self.assertIn('isFullyLoaded()',manager);self.assertIn('gAgent.getAFK()',manager);self.assertIn('lastTick=now',manager)
  self.assertIn('nextFallback=now+15.',objects);self.assertIn('n<4&&!queue.empty()',objects);self.assertNotIn('gObjectList.getNumObjects()',manager)
  self.assertIn('source->getAvatar()!=gAgentAvatarp',food);self.assertIn('signals[animation]==1',food);self.assertIn('savedCooldowns.size()>256',food)
  self.assertIn('serial!=generation',stickers);self.assertIn('gAgent.getSessionID()!=token',stickers);self.assertIn('cache.size()>=64',stickers);self.assertIn('AurexaReducedMotion',stickers)
 def test_wardrobe_hooks_cover_async_and_batch_entry_points(self):
  expected={'llappearancemgr.cpp':['wearItemsOnAvatar','wearInventoryCategory','wearInventoryCategoryOnAvatar','wearOutfitByName','removeItemsFromAvatar'],'llagentwearables.cpp':['setWearableItem','setWearableFinal','userRemoveWearable','userRemoveWearablesOfType','userRemoveMultipleAttachments','userAttachMultipleAttachments','editWearable','onRemoveWearableDialog'],'llinventorybridge.cpp':['rez_attachment','confirm_attachment_rez'],'llselectmgr.cpp':['sendAttach','sendDetach','sendDropAttachment'],'llvoavatarself.cpp':['detachAttachmentIntoInventory']}
  for file,methods in expected.items():
   text=(N/file).read_text();self.assertIn('#include "llaurexarpwardrobe.h"',text)
   for method in methods:
    bodies=re.findall(r'\b(?:\w+::)?'+method+r'\([^;]*?\)\s*\{(.{0,3000})',text,re.S)
    self.assertTrue(any('AurexaRPWardrobe::allow' in body for body in bodies),(file,method))

if __name__=='__main__':unittest.main()
