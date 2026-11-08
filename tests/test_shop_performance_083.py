"""Shop scheduling, indexed private catalog lifecycle and native controls. No viewer build."""
import os,unittest,xml.etree.ElementTree as ET
from test_contact_ui_083 import ROOT,NV,compile_run

class ShopPerformance(unittest.TestCase):
 @unittest.skipUnless(os.name=='nt','MSVC policy harness runs on Windows')
 def test_preview_budgets_and_reopen_expiry(self):
  compile_run(r'''
#include "llaurexashopperf.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaShopPerf;
 assert(fresh(159.99,100.));assert(!fresh(160.,100.));assert(!fresh(99.,100.));
 const auto nan=std::numeric_limits<double>::quiet_NaN();assert(!fresh(nan,100.));assert(!fresh(100.,nan));
 assert(previewInterval(true,false)==.125);assert(previewInterval(false,false)<.084);assert(previewInterval(false,true)==.5);
 assert(frame(.25,12,8.,true,false)==2);assert(frame(1.5,12,8.,true,false)==0);
 assert(frame(.5,12,8.,false,false)==0);assert(frame(.5,12,8.,true,true)==0);
 assert(frame(-1.,12,8.,true,false)==0);assert(frame(nan,12,8.,true,false)==0);
 for(int frames:{0,1,3,12,16,100})for(double fps:{0.,1.,8.,12.,100.})for(int n=0;n<10000;++n){
  const int cell=frame(double(n)*.013,frames,fps,true,false);assert(cell>=0&&cell<std::max(1,std::min(frames,16)));
 }
 assert(atlasPixels(0,0)==16384.f);assert(atlasPixels(224,132)==473088.f);
 assert(atlasPixels(2000000000,2000000000)==1048576.f);
}
''')

 @unittest.skipUnless(os.name=='nt','MSVC source harness runs on Windows')
 def test_large_catalog_index_deduplication_and_account_reset(self):
  source=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
  start=source.index('LLSD LLFloaterAurexaShop::selected() const')
  code=source[start:source.index('void LLFloaterAurexaShop::connectCode(',start)]
  compile_run(r'''
#include <algorithm>
#include <cassert>
#include <map>
#include <set>
#include <string>
#include <vector>
using S32=int;using F64=double;
int reads=0;
struct LLSD {
 std::map<std::string,LLSD> fields;std::vector<LLSD> values;std::string value;
 LLSD()=default;LLSD(const std::string& v):value(v){}
 LLSD& operator[](const char* key){return fields[key];}
 const LLSD& operator[](const char* key) const {static const LLSD empty;const auto it=fields.find(key);return it==fields.end()?empty:it->second;}
 std::string asString() const{++reads;return value;}
 int asInteger() const{return value.empty()?0:std::stoi(value);}
};
namespace llsd {const std::vector<LLSD>& inArray(const LLSD& v){return v.values;}}
namespace LLStringUtil {void toLower(std::string& s){std::transform(s.begin(),s.end(),s.begin(),[](char c){return c>='A'&&c<='Z'?char(c+32):c;});}}
bool known(const std::string& id){return id.rfind("test_",0)==0;}
struct Icon {void setImage(void*){}};
using LLUIImagePtr=void*;
class LLFloaterAurexaShop {public:
 LLSD selected() const;bool owns(const std::string&)const;void rebuildCatalog();
 LLSD mSelection,mCatalog,mAccount;
 struct CatalogEntry {LLSD item;std::string id,name,search,kind,theme;S32 price=0;};
 std::vector<CatalogEntry> mCatalogCache;std::vector<S32> mFiltered;
 std::map<std::string,LLSD> mItemsByID;std::set<std::string> mOwnedIDs;
 struct Slot {void* source=nullptr;void* image=nullptr;int discard=0;Icon* icon=nullptr;};
 std::vector<Slot> mSlots;bool mActionsDirty=false;F64 mNextPreview=100.;
};
'''+code+r'''
LLSD item(std::string id,std::string name){LLSD out;out["id"]=LLSD(id);out["name"]=LLSD(name);out["collection"]=LLSD("Summer");out["theme"]=LLSD("Breeze");return out;}
int main(){
 LLFloaterAurexaShop shop;auto& publicItems=shop.mCatalog["items"].values;
 for(int i=0;i<30000;++i)publicItems.push_back(item("test_"+std::to_string(i),"Public"));
 publicItems.push_back(item("unexpected","Ignore"));
 shop.mAccount["owned"].values={LLSD("test_0"),LLSD("test_private"),LLSD("test_personal")};
 shop.mAccount["owned_items"].values={item("test_0","Duplicate"),item("test_private","Private")};
 shop.mAccount["personal_items"].values={item("test_personal","Personal")};
 shop.rebuildCatalog();assert(shop.mCatalogCache.size()==30002);assert(shop.mItemsByID.size()==30002);
 assert(shop.mItemsByID.at("test_0")["name"].asString()=="Public");
 assert(shop.mCatalogCache.back().search=="personal summer breeze");
 assert(shop.owns("test_private")&&shop.owns("test_personal")&&!shop.owns("test_1"));
 shop.mSelection=shop.mItemsByID.at("test_private");reads=0;
 for(int n=0;n<1000;++n){assert(shop.owns("test_private"));assert(shop.selected()["id"].asString()=="test_private");}
 assert(reads==1000); // no catalog or ownership scans while drawing/reading selection
 shop.mAccount=LLSD();shop.rebuildCatalog();assert(shop.mCatalogCache.size()==30000);
 assert(!shop.owns("test_private")&&!shop.mItemsByID.count("test_private")&&!shop.mItemsByID.count("test_personal"));
 assert(shop.mActionsDirty&&shop.mNextPreview==0.);
}
''')

 def test_shop_only_low_power_default_and_preview_controls(self):
  root=ET.parse(NV/'skins/default/xui/en/floater_aurexa_shop.xml').getroot()
  control=root.find("./check_box[@name='shop_low_power']")
  self.assertEqual(control.get('control_name'),'AurexaShopLowPower')
  settings=ET.parse(NV/'app_settings/settings.xml').getroot().find('map')
  entries=list(settings);index=next(i for i,e in enumerate(entries) if e.tag=='key' and e.text=='AurexaShopLowPower')
  setting=entries[index+1];self.assertIn(setting.find('boolean').text,('true','1'))
  for i in range(8):self.assertIsNotNone(root.find(".//*[@name='aurexa_art_preview_"+str(i)+"']"))

if __name__=='__main__':unittest.main()
