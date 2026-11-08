"""Exercise real storefront/connection routing without building the viewer."""
import unittest,xml.etree.ElementTree as E
from pathlib import Path
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview';X=N/'skins/default/xui/en'

class WebsiteShop(unittest.TestCase):
 def test_website_opens_before_catalogue_and_link_routes_do_not_revert_it(self):
  text=(N/'llaurexashop.cpp').read_text(encoding='utf-8')
  a=text.index('void LLFloaterAurexaShop::showMarketplace(');show=text[a:text.index('void LLFloaterAurexaShop::marketplaceAction(',a)]
  a=text.index(' LLFloater::onOpen(key);',text.index('void LLFloaterAurexaShop::onOpen('));opened=text[a:text.index(' if(gFloaterView)',a)]
  a=text.index('void LLFloaterAurexaShop::marketplaceAction(');action=text[a:text.index(' if(action=="native")',a)]+'}\n'
  policy(r'''
#include <cassert>
#include <map>
#include <string>
#include <vector>
double clockTime=10;bool web=true;std::string serviceAddress="https://shop.example";
std::string endpoint(){return serviceAddress;}
struct ID{std::string asString(){return "22222222-2222-4222-8222-222222222222";}}gAgentID;
struct Settings{bool getBOOL(const char*){return web;}}gSavedSettings;
struct LLFrameTimer{static double getElapsedSeconds(){return clockTime;}};
namespace AurexaShopPerf{bool fresh(double now,double birth,double ttl){return now>=birth&&now-birth<ttl;}}
struct Control{bool visible=false,plugin=false,updates=false;std::vector<std::string> urls;void setVisible(bool b){visible=b;}void setTrustedContent(bool){}void setFrequentUpdates(bool b){updates=b;}void* getMediaPlugin(){return plugin?this:nullptr;}void navigateTo(std::string value){urls.push_back(value);}};
using LLUICtrl=Control;using LLPanel=Control;using LLButton=Control;using LLCheckBoxCtrl=Control;using LLMediaCtrl=Control;
int bought=0;namespace AurexaShopAccount{void buy(const std::string&){++bought;}}
struct LLFloater{void onOpen(int){}};
struct LLFloaterAurexaShop:LLFloater{
 std::string mMarketplacePage="discover",mBrowserIdentity,mToken,error;double mBrowserAt=-100.;
 bool mNativeRequested=false,mMarketplaceAvailable=false,mShowMarketplace=false,mNeedMarketplaceLogin=false;int nativeCalls=0;std::map<std::string,Control> controls;
 template<class T>T* getChild(const char* key){return &controls[key];}
 void status(std::string s){error=s;}void marketplaceAction(const std::string&,const std::string&);void showMarketplace(const std::string&);void showNativeShop(){++nativeCalls;mShowMarketplace=false;mNativeRequested=true;}
 void open(){int key=0;
'''+opened+r'''
 }
};
'''+show+action+r'''
int main(){LLFloaterAurexaShop shop;shop.open();auto& browser=shop.controls["marketplace_browser"];
 assert(shop.mShowMarketplace&&shop.nativeCalls==0&&!shop.controls["legacy_shop"].visible);assert(browser.urls.size()==1&&browser.urls.back().find("/shop?viewer=1")!=std::string::npos);
 shop.open();assert(browser.urls.size()==1);shop.marketplaceAction("buy","test_nametag");assert(bought==1&&shop.mShowMarketplace&&shop.nativeCalls==0);shop.showMarketplace("create");assert(browser.urls.back().find("/link?viewer=1")!=std::string::npos&&browser.urls.back().find("mode=create&start=1")!=std::string::npos&&!shop.mNeedMarketplaceLogin);
 shop.showMarketplace("connect");assert(browser.urls.back().find("mode=link&start=1")!=std::string::npos);assert(shop.nativeCalls==0);
 const auto count=browser.urls.size();serviceAddress="";shop.showMarketplace("discover");assert(browser.urls.size()==count&&!shop.error.empty());
 serviceAddress="https://shop.example";LLFloaterAurexaShop offline;web=false;offline.open();assert(offline.nativeCalls==1);web=true;offline.open();assert(offline.nativeCalls==1&&!offline.mShowMarketplace);
}
''')
 def test_connect_and_create_always_open_account_page_even_during_account_refresh(self):
  text=(N/'llaurexashopaccount.cpp').read_text(encoding='utf-8');a=text.index('void AurexaShopAccount::connect(bool create)');body=text[a:text.index('void AurexaShopAccount::refresh()',a)]
  policy(r'''
#include <cassert>
#include <string>
#include <vector>
bool busy=true;std::string message,origin="https://shop.example";std::vector<bool> opened;int shown=0,hidden=0;
struct ID{bool null=false;bool isNull(){return null;}}avatar;
struct Agent{bool region=true;void* getRegion(){return region?this:nullptr;}}gAgent;
void ensure(){}
namespace LLFloaterReg{void showInstance(const char*){++shown;}void hideInstance(const char*){++hidden;}}
namespace AurexaShop{void openAccount(bool create){opened.push_back(create);}}
namespace AurexaShopAccount{void connect(bool);}
'''+body+r'''
int main(){AurexaShopAccount::connect(false);AurexaShopAccount::connect(true);assert(opened.size()==2&&!opened[0]&&opened[1]&&hidden==2);assert(busy);
 avatar.null=true;AurexaShopAccount::connect(false);assert(opened.size()==2&&shown==1&&!message.empty());avatar.null=false;gAgent.region=false;AurexaShopAccount::connect(true);assert(opened.size()==2&&shown==2);gAgent.region=true;origin="";AurexaShopAccount::connect(false);assert(shown==3&&message.find("invalid")!=std::string::npos);
}
''')
 def test_browser_controls_and_welcome_have_no_collisions(self):
  for name in ['floater_aurexa_shop.xml','floater_aurexa_shop_connect.xml']:
   self.assertFalse(authored_collisions(X/name),name)
  panel=E.parse(X/'floater_aurexa_shop.xml').find("panel[@name='marketplace_page']")
  for name in ['web_external','web_retry','web_native','web_connect','marketplace_browser']:
   node=panel.find("*[@name='"+name+"']");self.assertIsNotNone(node);self.assertLessEqual(int(node.get('top'))+int(node.get('height')),int(panel.get('height')))

if __name__=='__main__':unittest.main()
