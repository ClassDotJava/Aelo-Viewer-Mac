"""Source-only render/input regressions. No viewer build, network or account access."""
from pathlib import Path
import unittest, xml.etree.ElementTree as E
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1]; N=R/'source/indra/newview'; X=N/'skins/default/xui/en'

class DirectShopVisibility(unittest.TestCase):
 def test_native_checkout_switch_uses_direct_account_flow(self):
  source=(N/'llaurexashop.cpp').read_text(encoding='utf-8')
  start=source.index('void LLFloaterAurexaShop::request(')
  dispatch=source[start:source.index(' const std::string base=endpoint();',start)]
  policy(r'''
#include <cassert>
#include <string>
struct LLSD {std::string value;const LLSD& operator[](const char*)const{return *this;}std::string asString()const{return value;}};
bool direct=true;int legacy=0,bought=0;
struct Settings {bool getBOOL(const char*){return direct;}}gSavedSettings;
namespace AurexaShopAccount {void buy(const std::string& id){assert(id=="moonveil_stickers");++bought;}}
struct LLFloaterAurexaShop {bool mBusy=false;void request(const std::string&,const LLSD&,bool);};
'''+dispatch+r'''
 (void)quiet;++legacy;
}
int main(){LLFloaterAurexaShop shop;LLSD item{"moonveil_stickers"};
 shop.request("/checkout",item,false);assert(bought==1&&legacy==0);
 shop.request("/catalog",item,false);assert(bought==1&&legacy==1);
 direct=false;shop.request("/checkout",item,false);assert(bought==1&&legacy==2);
 shop.mBusy=true;shop.request("/checkout",item,false);assert(bought==1&&legacy==2);
}
''')

 def test_visibility_categories_exclusion_and_flycam_precedence(self):
  policy(r'''
#include "llaurexavisibilitypolicy.h"
#include <cassert>
int main(){using namespace AurexaVisibilityPolicy;Mask flags{};
 for(int bits=0;bits<512;++bits){bool b[9];for(int i=0;i<9;++i)b[i]=(bits&(1<<i))!=0;
  assert(!objectVisible(flags,b[0],b[1],b[2],b[3],false,b[5],b[6],b[7]));
  assert(objectVisible(flags,b[0],b[1],b[2],b[3],true,false,b[6],b[7]));
  assert(!objectVisible(flags,b[0],b[1],b[2],b[3],true,true,b[6],b[7]));
 }
 flags[MyAvatar]=true;
 assert(objectVisible(flags,true,true,false,true,false,false,false,false));
 assert(objectVisible(flags,false,true,true,true,false,false,false,false));
 assert(!objectVisible(flags,false,true,true,false,false,false,false,false));
 assert(!objectVisible(flags,true,false,false,true,false,false,false,false));
 flags[OtherAvatars]=true;assert(objectVisible(flags,true,false,false,true,false,false,false,false));
 flags[Decorations]=true;assert(objectVisible(flags,false,false,false,true,false,false,true,false));
 assert(!objectVisible(flags,false,false,false,true,false,false,false,true));
 flags[SelectedObjects]=true;assert(objectVisible(flags,false,false,false,true,false,false,false,true));
 for(int bits=0;bits<16;++bits){bool alt=bits&1,fly=bits&2,context=bits&4,capture=bits&8;
  assert(altOrbit(alt,fly,context,capture)==(alt&&!fly&&context&&!capture));}
}
''')

 def test_real_render_scope_empty_scene_categories_nested_restoration(self):
  source=(N/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  code=source[source.index('AeloPhoto::RenderScope::RenderScope()'):source.index('void AeloPhoto::renderBackground()')]
  policy(r'''
#include "llaurexavisibilitypolicy.h"
#include <cassert>
#include <vector>
#include <cstdint>
using S32=int;
bool choosingSubject=false,studioActive=false,isolating=false,visibilityOn=false,emptyScene=false;
AurexaVisibilityPolicy::Mask categories{};
namespace AurexaVisibility {bool active(){return visibilityOn;}bool empty(){return emptyScene;}bool category(AurexaVisibilityPolicy::Category c){return categories[c];}}
struct LLPipeline {
 static bool sReflectionRender,sShadowRender;static int sUseOcclusion;
 enum {RENDER_TYPE_SKY,RENDER_TYPE_WL_SKY,RENDER_TYPE_CLOUDS,RENDER_TYPE_TERRAIN,RENDER_TYPE_GRASS,RENDER_TYPE_TREE,RENDER_TYPE_VOIDWATER,RENDER_TYPE_WATER,RENDER_TYPE_PARTICLES,RENDER_TYPE_HUD_PARTICLES,RENDER_TYPE_HUD,RENDER_TYPE_AVATAR,RENDER_TYPE_VOLUME,END_RENDER_TYPES};
 using Mask=std::uint32_t;Mask mask=(1u<<END_RENDER_TYPES)-1;std::vector<Mask> stack;
 void pushRenderTypeMask(){stack.push_back(mask);}void popRenderTypeMask(){assert(!stack.empty());mask=stack.back();stack.pop_back();}
 template<class... T>void clearRenderTypeMask(T... types){for(int t:{int(types)...})if(t!=END_RENDER_TYPES)mask&=~(1u<<t);}
 void andRenderTypeMask(int sentinel){assert(sentinel==END_RENDER_TYPES);mask=0;}
 bool has(int t)const{return (mask&(1u<<t))!=0;}
}gPipeline;
bool LLPipeline::sReflectionRender=false,LLPipeline::sShadowRender=false;int LLPipeline::sUseOcclusion=2;
namespace AeloPhoto {class RenderScope {bool mActive=false;S32 mOcclusion=0;public:RenderScope();~RenderScope();};}
'''+code+r'''
int main(){const auto original=gPipeline.mask;
 {AeloPhoto::RenderScope scope;assert(gPipeline.mask==original&&gPipeline.stack.empty()&&LLPipeline::sUseOcclusion==2);}
 visibilityOn=emptyScene=true;
 for(int pass=0;pass<3;++pass){LLPipeline::sReflectionRender=pass==1;LLPipeline::sShadowRender=pass==2;
  {AeloPhoto::RenderScope scope;assert(gPipeline.mask==0&&LLPipeline::sUseOcclusion==0);
   {AeloPhoto::RenderScope nested;assert(gPipeline.mask==0);}assert(gPipeline.mask==0);}
  assert(gPipeline.mask==original&&gPipeline.stack.empty()&&LLPipeline::sUseOcclusion==2);
 }
 LLPipeline::sShadowRender=LLPipeline::sReflectionRender=false;emptyScene=false;
 for(int c=0;c<AurexaVisibilityPolicy::Count;++c){categories.fill(false);categories[c]=true;
  {AeloPhoto::RenderScope scope;
   assert(gPipeline.has(LLPipeline::RENDER_TYPE_SKY)==(c==AurexaVisibilityPolicy::Sky));
   assert(gPipeline.has(LLPipeline::RENDER_TYPE_TREE)==(c==AurexaVisibilityPolicy::Terrain));
   assert(gPipeline.has(LLPipeline::RENDER_TYPE_WATER)==(c==AurexaVisibilityPolicy::Water));
   assert(gPipeline.has(LLPipeline::RENDER_TYPE_PARTICLES)==(c==AurexaVisibilityPolicy::Particles));
   assert(!gPipeline.has(LLPipeline::RENDER_TYPE_HUD));assert(gPipeline.has(LLPipeline::RENDER_TYPE_AVATAR));}
  assert(gPipeline.mask==original);
 }
 choosingSubject=true;emptyScene=true;{AeloPhoto::RenderScope scope;assert(gPipeline.mask==original&&gPipeline.stack.empty());}
 choosingSubject=false;visibilityOn=false;studioActive=isolating=true;
 {AeloPhoto::RenderScope scope;assert(!gPipeline.has(LLPipeline::RENDER_TYPE_SKY));}
 LLPipeline::sShadowRender=true;{AeloPhoto::RenderScope scope;assert(gPipeline.mask==original);}
 assert(gPipeline.stack.empty()&&LLPipeline::sUseOcclusion==2);
}
''')

 def test_real_object_filter_parent_exclusion_and_terrain(self):
  source=(N/'llaurexavisibility.cpp').read_text(encoding='utf-8')
  code=source[source.index('bool AurexaVisibility::hidden('):source.index('void AurexaVisibility::update()')]
  policy(r'''
#include "llaurexavisibilitypolicy.h"
#include <cassert>
#include <set>
enum {LL_PCODE_LEGACY_TREE=10,LL_PCODE_TREE_NEW,LL_PCODE_LEGACY_GRASS};
struct LLViewerObject {enum{LL_VO_SURFACE_PATCH=100,LL_VO_WATER,LL_VO_VOID_WATER,LL_VO_SKY,LL_VO_WL_SKY,LL_VO_CLOUDS,LL_VO_PART_GROUP,LL_VO_HUD_PART_GROUP};int id;bool av=false,att=false;int pcode=0;LLViewerObject* parent=nullptr;LLViewerObject* avatar=nullptr;
 explicit LLViewerObject(int n):id(n){}virtual ~LLViewerObject()=default;
 bool isAvatar(){return av;}bool isAttachment(){return att;}int getID(){return id;}int getPCode(){return pcode;}
 LLViewerObject* getParent(){return parent;}LLViewerObject* getAvatar(){return avatar;}
 LLViewerObject* getRootEdit(){auto* r=this;while(r->parent&&!r->parent->av)r=r->parent;return r;}};
bool enabled=true,attachments=true;AurexaVisibilityPolicy::Mask mask{};std::set<int> keep,excluded,decorations,selection;
struct Agent {int getID(){return 1;}}gAgent;
namespace AurexaVisibility {bool hidden(LLViewerObject*);}
'''+code+r'''
int main(){using AurexaVisibility::hidden;
 LLViewerObject self(1),other(2),hat(3),world(4),child(5),tree(6);self.av=other.av=true;
 hat.att=true;hat.avatar=&self;hat.parent=&self;child.parent=&world;tree.pcode=LL_PCODE_LEGACY_TREE;
 assert(hidden(&self)&&hidden(&world)&&hidden(&hat));keep.insert(1);
 assert(!hidden(&self)&&!hidden(&hat)&&hidden(&other));attachments=false;assert(hidden(&hat));keep.insert(3);assert(!hidden(&hat));
 excluded.insert(1);assert(hidden(&self)&&hidden(&hat));excluded.clear();attachments=true;
 keep.insert(4);assert(!hidden(&world)&&!hidden(&child));excluded.insert(5);assert(hidden(&child)&&!hidden(&world));
 keep.clear();excluded.clear();selection.insert(4);mask[AurexaVisibilityPolicy::SelectedObjects]=true;assert(!hidden(&world)&&!hidden(&child));
 assert(hidden(&tree));mask[AurexaVisibilityPolicy::Terrain]=true;assert(!hidden(&tree));excluded.insert(6);assert(hidden(&tree));
 for(int code:{LLViewerObject::LL_VO_SURFACE_PATCH,LLViewerObject::LL_VO_WATER,LLViewerObject::LL_VO_VOID_WATER,LLViewerObject::LL_VO_SKY,LLViewerObject::LL_VO_WL_SKY,LLViewerObject::LL_VO_CLOUDS,LLViewerObject::LL_VO_PART_GROUP}){LLViewerObject environment(20);environment.pcode=code;mask.fill(false);assert(hidden(&environment));for(int cat:{AurexaVisibilityPolicy::Terrain,AurexaVisibilityPolicy::Water,AurexaVisibilityPolicy::Sky,AurexaVisibilityPolicy::Particles})mask[cat]=true;assert(!hidden(&environment));excluded.insert(20);assert(hidden(&environment));excluded.erase(20);}
 enabled=false;assert(!hidden(&self)&&!hidden(&world)&&!hidden(&tree));assert(!hidden(nullptr));
}
''')

 def test_new_panels_do_not_overlap_at_1080p_or_4k(self):
  files=['floater_aurexa_shop_connect.xml','floater_aurexa_shop_upload.xml','floater_aurexa_upload_costs.xml','floater_aurexa_visibility.xml','floater_aurexa_shop_detail.xml','floater_aurexa_shop_receipt.xml','panel_preferences_aurexa_shop_account.xml','floater_aelo_photo_studio.xml']
  for name in files:
   path=X/name;root=E.parse(path).getroot()
   self.assertFalse(authored_collisions(path),name)
   for scale,width,height in [(1,1920,1080),(2,3840,2160)]:
    # Logical control geometry is unchanged at 200% UI scale. The full-screen
    # workspace reflows; fixed dialogs must fit the corresponding logical area.
    if name!='floater_aelo_photo_studio.xml':
     self.assertLessEqual(int(root.get('width'))*scale,width,name)
     self.assertLessEqual(int(root.get('height'))*scale,height,name)
   for parent in root.iter():
    if parent.tag not in ('floater','panel'):continue
    for node in parent:
     if not all(node.get(k,'').isdigit() for k in ('left','top','width','height')):continue
     if parent.get('width','').isdigit():self.assertLessEqual(int(node.get('left'))+int(node.get('width')),int(parent.get('width')),name+':'+str(node.get('name')))
     if parent.get('height','').isdigit():self.assertLessEqual(int(node.get('top'))+int(node.get('height')),int(parent.get('height')),name+':'+str(node.get('name')))

 def test_transparency_and_charge_skip_do_not_restore_after_crash(self):
  global_settings=E.parse(N/'app_settings/settings.xml').getroot()
  account=E.parse(N/'app_settings/settings_per_account.xml').getroot()
  def setting(root,key):
   keys=list(root.find('map'));i=next(i for i,k in enumerate(keys) if k.tag=='key' and k.text==key);row=list(keys[i+1]);return {row[j].text:row[j+1].text for j in range(0,len(row),2)}
  self.assertEqual(setting(global_settings,'AurexaTransparencyActive')['Persist'],'0')
  self.assertEqual(setting(global_settings,'AurexaTransparencyActive')['Value'],'0')
  self.assertEqual(setting(account,'AurexaUploadSkipSmall')['Value'],'0')
  self.assertEqual(setting(account,'AurexaTransparencyAutoAdd')['Value'],'0')
  self.assertEqual(setting(global_settings,'AurexaShopServiceEnabled')['Value'],'0')

if __name__=='__main__':unittest.main()
