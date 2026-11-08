"""Exercise the actual native URL dispatcher without building the viewer."""
import os,re,unittest
import xml.etree.ElementTree as ET
from test_contact_ui_083 import ROOT,NV,compile_run

class CreatorMarketplace(unittest.TestCase):
 @unittest.skipUnless(os.name=='nt','MSVC syntax harness runs on Windows')
 def test_click_dispatch_validates_action_item_and_avatar(self):
  source=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
  start=source.index('class AurexaShopLinkHandler final')
  end=source.index('} shopLinkHandler;',start)+len('} shopLinkHandler;')
  compile_run(r'''
#include <cassert>
#include <string>
#include <vector>
#include <initializer_list>
struct LLSD {
 std::string value;std::vector<LLSD> values;
 LLSD()=default;explicit LLSD(std::string s):value(s){}
 LLSD(std::initializer_list<const char*> list){for(auto s:list)values.emplace_back(std::string(s));}
 int size() const{return int(values.size());}
 const LLSD& operator[](int i) const{return values.at(i);}
 std::string asString() const{return value;}
};
struct LLUUID {
 std::string value;explicit LLUUID(std::string s=""):value(s){}
 bool isNull() const{return value.empty();}
 bool operator!=(const LLUUID& b)const{return value!=b.value;}
};
LLUUID gAgentID("22222222-2222-4222-8222-222222222222");
struct LLMediaCtrl {};
constexpr int UNTRUSTED_CLICK_ONLY=42;
struct LLCommandHandler {
 LLCommandHandler(const char*,int policy){assert(policy==UNTRUSTED_CLICK_ONLY);}
 virtual bool handle(const LLSD&,const LLSD&,const std::string&,LLMediaCtrl*)=0;
 virtual ~LLCommandHandler()=default;
};
struct LLFloaterAurexaShop {
 std::string action,item,code;
 void marketplaceAction(const std::string& a,const std::string& i){action=a;item=i;}
 void connectCode(const std::string& c){code=c;}
} floater;
int opens=0;
struct LLFloaterReg {
 template<class T> static T* showTypedInstance(const char*){++opens;return &floater;}
};
''' + source[start:end] + r'''
int main(){
 auto call=[](LLSD args){return shopLinkHandler.handle(args,LLSD(),"",nullptr);};
 for(auto action:{"open","native","logout","fund"})assert(call({action}));
 assert(call({"buy","custom_a01"}));assert(floater.action=="buy"&&floater.item=="custom_a01");
 assert(call({"equip","custom_a01"}));assert(floater.action=="equip");
 const int before=opens;
 for(auto args:{LLSD{},LLSD{"unknown"},LLSD{"buy"},LLSD{"open","extra"},
               LLSD{"buy","../secret"},LLSD{"equip","https://bad"},LLSD{"equip","UPPER"},
               LLSD{"equip",""},LLSD{"buy","valid","extra"}})assert(!call(args));
 assert(opens==before);
 assert(call({"connect","22222222-2222-4222-8222-222222222222","test-code_123456789012345"}));
 assert(floater.code=="test-code_123456789012345");
 const int connected=opens;
 assert(!call({"connect","11111111-1111-4111-8111-111111111111","test-code_123456789012345"}));
 assert(!call({"connect","22222222-2222-4222-8222-222222222222","short"}));
 assert(!call({"connect","22222222-2222-4222-8222-222222222222","bad/code_123456789012345"}));
 assert(opens==connected);gAgentID=LLUUID();assert(!call({"open"}));assert(opens==connected);
}
''')
 def test_legacy_controls_remain_resolvable_under_media_page(self):
  root=ET.parse(NV/'skins/default/xui/en/floater_aurexa_shop.xml').getroot()
  names=[n.get('name') for n in root.iter() if n.get('name')]
  self.assertEqual(len(names),len(set(names)))
  browser=root.find("./panel[@name='marketplace_page']/web_browser[@name='marketplace_browser']")
  self.assertIsNotNone(browser)
  legacy=root.find("./scroll_container[@name='legacy_shop']/panel[@name='legacy_content']")
  self.assertIsNotNone(legacy)
  source=(NV/'llaurexashop.cpp').read_text(encoding='utf-8');source=source[source.index('bool LLFloaterAurexaShop::postBuild()'):]
  literal_controls=set(re.findall(r'getChild<[^>]+>\("([a-z_]+)"\)',source))
  self.assertFalse(literal_controls-set(names))
  legacy_names={n.get('name') for n in legacy.iter()}
  for control in ('gift','equip','buy','search','heading','preview_message','remove_theme'):
   self.assertIn(control,legacy_names)

if __name__=='__main__':unittest.main()
