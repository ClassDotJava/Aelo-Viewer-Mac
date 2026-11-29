"""Exercise native search methods with 120k rows and GL-free stand-ins.

These are source/policy checks, not account download or native UI benchmarks.
"""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'source/indra/newview'


def method(source, signature):
    start = source.index(signature)
    end = source.index('{', start) + 1
    depth = 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]


class InventorySearch(unittest.TestCase):
    def test_native_methods_match_120k_rows_without_unrelated_creator_requests(self):
        source = (NV / 'llinventoryfilter.cpp').read_text(encoding='utf-8')
        native = '\n'.join(method(source, sig) for sig in (
            'std::string searchUpper(',
            'bool LLInventoryFilter::check(const LLFolderViewModelItem*',
            'bool LLInventoryFilter::check(const LLInventoryItem*',
            'bool LLInventoryFilter::checkAgainstFilterSubString(',
            'void LLInventoryFilter::setFilterSubString(',
        ))
        policy(r'''
#include "llaeloinventorysearch.h"
#include <cassert>
#include <cctype>
#include <chrono>
#include <iostream>
struct LLUUID {std::string value="uuid-123";std::string asString()const{return value;}static const LLUUID null;};
const LLUUID LLUUID::null{};
struct LLStringUtil {static void toUpper(std::string& value){for(auto& c:value)c=char(std::toupper(static_cast<unsigned char>(c)));}};
// ASCII unit fixture; real UTF-8 conversion is checked with the SDK syntax pass.
std::wstring utf8str_to_wstring(const std::string& value){return {value.begin(),value.end()};}
struct LLWStringUtil{static void toUpper(std::wstring&) {}};
std::string wstring_to_utf8str(const std::wstring& value){std::string out;for(auto c:value)out.push_back(static_cast<char>(c));return out;}
namespace LLInventoryType {enum EType {IT_CATEGORY,IT_OBJECT};}
int creatorCalls=0,nameCalls=0,descriptionCalls=0,uuidCalls=0;
struct LLFolderViewModelItem {virtual ~LLFolderViewModelItem()=default;};
struct LLFolderViewModelItemInventory:LLFolderViewModelItem {
 std::string name="Cotton PJs Blue",description="SOFT COTTON";bool folder=false;
 auto getInventoryType()const{return folder?LLInventoryType::IT_CATEGORY:LLInventoryType::IT_OBJECT;}
 std::string getSearchableCreatorName()const{++creatorCalls;return "Design Studio";}
 std::string getSearchableDescription()const{++descriptionCalls;return description;}
 std::string getSearchableUUIDString()const{++uuidCalls;return "uuid-123";}
 std::string getSearchableName()const{++nameCalls;return name;}
 LLUUID getUUID()const{return {};}
};
struct LLInventoryItem{
 std::string name="Cotton PJs Blue",description="SOFT COTTON";
 std::string getName()const{++nameCalls;return name;}
 std::string getDescription()const{++descriptionCalls;return description;}
 LLUUID getUUID()const{++uuidCalls;return {};}
};
int gInventory=0;
std::string get_searchable_creator_name(int*,const LLUUID&){++creatorCalls;return "Design Studio";}
class LLInventoryFilter {public:
 enum {SEARCHTYPE_NAME,SEARCHTYPE_CREATOR,SEARCHTYPE_DESCRIPTION,SEARCHTYPE_UUID};
 enum {SHOW_ALL_FOLDERS=1,FILTERLINK_ONLY_LINKS=2,FILTERLINK_INCLUDE_LINKS=3,FILTERTYPE_UUID=4};
 enum {FILTER_RESTART,FILTER_LESS_RESTRICTIVE,FILTER_MORE_RESTRICTIVE};
 struct Ops {int mShowFolderState=0,mFilterLinks=0,mFilterTypes=0;LLUUID mFilterUUID;};
 Ops mFilterOps,mBackupFilterOps;
 std::string mFilterSubString,mFilterSubStringOrig,mExactToken;
 std::vector<std::string> mFilterTokens;
 int mSearchType=SEARCHTYPE_NAME,modified=-1;
 bool types=true,permissions=true,links=true,creator=true,visibility=true,favorites=true,thumbnails=true;
 bool hasFilterString()const{return !mFilterSubString.empty();}
 void setModified(int value){modified=value;}
 template<class T>bool checkAgainstFilterType(T)const{return types;}
 template<class T>bool checkAgainstPermissions(T)const{return permissions;}
 bool checkAgainstFilterLinks(const LLFolderViewModelItemInventory*)const{return links;}
 bool checkAgainstCreator(const LLFolderViewModelItemInventory*)const{return creator;}
 bool checkAgainstSearchVisibility(const LLFolderViewModelItemInventory*)const{return visibility;}
 bool checkAgainstFilterFavorites(LLUUID)const{return favorites;}
 bool checkAgainstFilterThumbnails(LLUUID)const{return thumbnails;}
 bool check(const LLFolderViewModelItem*);
 bool check(const LLInventoryItem*);
 bool checkAgainstFilterSubString(const std::string&)const;
 void setFilterSubString(const std::string&);
};
''' + native + r'''
int main(){
 LLInventoryFilter filter;LLFolderViewModelItemInventory tree;LLInventoryItem tile;
 auto both=[&](const std::string& query,bool expected){filter.setFilterSubString(query);assert(filter.check(&tree)==expected);assert(filter.check(&tile)==expected);};
 both("pjs",true);both("  pjs  ",true);both("PJs + BLUE",true);both(" blue + cotton ",true);
 both("cotton+red",false);both("\"COTTON PJS\"",true);both("\"PJS\"",true);both("\"Pj\"",false);
 both("\"PJS BLUE\"",true);assert(filter.modified==LLInventoryFilter::FILTER_RESTART);
 both("\"COTTON PJS\"",true);assert(filter.modified==LLInventoryFilter::FILTER_RESTART);
 tree.name=tile.name="Cotton PJs A+B";both("\"A+B\"",true);both("\"A\"",false);
 tree.name=tile.name="Cotton PJs Blue";
 filter.setFilterSubString("");creatorCalls=nameCalls=descriptionCalls=uuidCalls=0;
 for(int i=0;i<120000;++i){assert(filter.check(&tree));assert(filter.check(&tile));}
 assert(creatorCalls==0&&nameCalls==0&&descriptionCalls==0&&uuidCalls==0);
 filter.setFilterSubString("pjs");
 const auto started=std::chrono::steady_clock::now();
 for(int i=0;i<120000;++i){assert(filter.check(&tree));assert(filter.check(&tile));}
 std::cout<<"120k tree + 120k tile checks (fixture only): "
          <<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-started).count()<<" ms\n";
 assert(creatorCalls==0&&nameCalls==240000&&descriptionCalls==0&&uuidCalls==0);
 for(auto restriction:{&filter.types,&filter.permissions,&filter.links,&filter.creator,&filter.visibility,&filter.favorites,&filter.thumbnails}){
  *restriction=false;assert(!filter.check(&tree));*restriction=true;
 }
 filter.types=false;assert(!filter.check(&tile));filter.types=true;
 filter.permissions=false;assert(!filter.check(&tile));filter.permissions=true;
 filter.mSearchType=LLInventoryFilter::SEARCHTYPE_CREATOR;both("design studio",true);assert(creatorCalls==2);
 filter.mSearchType=LLInventoryFilter::SEARCHTYPE_DESCRIPTION;both("soft cotton",true);both("soft+cotton",false);
 filter.mSearchType=LLInventoryFilter::SEARCHTYPE_UUID;both("uuid-123",true);
 filter.mSearchType=LLInventoryFilter::SEARCHTYPE_NAME;both("absent item",false);
 tree.folder=true;filter.mFilterOps.mShowFolderState=LLInventoryFilter::SHOW_ALL_FOLDERS;assert(filter.check(&tree));
}
''', standard='c++20')

    def test_active_search_shares_two_ms_across_windows_and_charges_actual_cost(self):
        source = (NV / 'rpflow/llrpflow.cpp').read_text(encoding='utf-8')
        native = method(source, 'double inventory(') + '\n' + method(source, 'void inventoryCost(')
        policy(r'''
#include "llaeloinventorysearch.h"
#include <array>
#include <cassert>
#include <cmath>
enum class Task {Inventory};
struct Budget{double spent=0;void charge(Task,double ms){spent+=ms;}};
struct Runtime{double foregroundInventoryMs=0;bool inventoryForeground=false;Budget budget;}state,*runtime=&state;
struct Meter{struct Sample{std::array<double,1>taskMs{};}current;}sample,*meter=&sample;
bool on=true,capture=false;int ordinary=0;
bool enabled(){return on;}
bool capturing(){return capture;}
double allowance(Task,double){++ordinary;return .0001;}
''' + native + r'''
int main(){
 assert(inventory(.01,true)==.002);inventoryCost(.00125);
 assert(std::abs(inventory(.01,true)-.00075)<1e-9);inventoryCost(.001);
 assert(inventory(.01,true)==0);assert(runtime->budget.spent==2.25);
 assert(sample.current.taskMs[0]==2.25);
 assert(inventory(.01,false)==.0001&&ordinary==1);inventoryCost(.0001);
 assert(runtime->foregroundInventoryMs==2.25);
 on=false;assert(inventory(.01,true)==.01);
 on=true;capture=true;assert(inventory(.01,true)==.01);
}
''', standard='c++20')
        folder = (ROOT / 'source/indra/llui/llfolderview.cpp').read_text(encoding='utf-8')
        self.assertIn('isInVisibleChain() ? TIME_VISIBLE', method(folder, 'void LLFolderView::filter('))
        filter_source = (NV / 'llinventoryfilter.cpp').read_text(encoding='utf-8')
        self.assertIn('timeout > 1 && hasFilterString()', method(filter_source, 'void LLInventoryFilter::resetTime('))
        frame = method(source, 'void start(')
        self.assertIn('r.foregroundInventoryMs = 0.', frame)

    def test_idle_incomplete_fetch_retries_are_bounded_and_use_native_root_queue(self):
        source = (NV / 'llpanelmaininventory.cpp').read_text(encoding='utf-8')
        native = method(source, 'void LLPanelMainInventory::ensureSearchFetch(')
        policy(r'''
#include "llaeloinventorysearch.h"
#include <cassert>
using F64=double;double clockNow=100.;struct LLTimer{static double getElapsedSeconds(){return clockNow;}};
struct Inventory{bool usable=true;bool isInventoryUsable(){return usable;}int getRootFolderID(){return 42;}}gInventory;
struct LLInventoryModelBackgroundFetch{
 bool complete=false,active=false,started=false;int calls=0,startupCalls=0,resumeCalls=0;
 static LLInventoryModelBackgroundFetch& instance(){static LLInventoryModelBackgroundFetch f;return f;}
 bool inventoryFetchCompleted(){return complete;}bool folderFetchActive(){return active;}bool isEverythingFetched(){return complete;}bool inventoryFetchStarted(){return started;}
 void start(){++calls;++startupCalls;started=true;}
 void start(int id,bool recursive){assert(id==42&&recursive);++calls;++resumeCalls;}
};
struct LLPanelMainInventory{double mNextSearchRetry=0.;void ensureSearchFetch();};
''' + native + r'''
int main(){
 LLPanelMainInventory panel;auto& fetch=LLInventoryModelBackgroundFetch::instance();
 gInventory.usable=false;panel.ensureSearchFetch();assert(fetch.calls==0);
 gInventory.usable=true;panel.ensureSearchFetch();assert(fetch.calls==1);
 for(int i=0;i<1000;++i)panel.ensureSearchFetch();assert(fetch.calls==1);
 clockNow+=16;fetch.active=true;panel.ensureSearchFetch();assert(fetch.calls==1);
 fetch.active=false;panel.ensureSearchFetch();assert(fetch.calls==2&&fetch.startupCalls==1&&fetch.resumeCalls==1);
 clockNow+=16;fetch.complete=true;panel.ensureSearchFetch();assert(fetch.calls==2);
}
''')
        self.assertLess(method(source, 'void LLPanelMainInventory::onFilterEdit(').index('ensureSearchFetch()'),
                        method(source, 'void LLPanelMainInventory::onFilterEdit(').index('isGalleryViewMode()'))
        self.assertIn('ensureSearchFetch()', method(source, 'void LLPanelMainInventory::draw('))
        status = method(source, 'void LLPanelMainInventory::updateItemcountText(')
        for text in ('search incomplete', 'Searching ', 'Search: ', 'recent items', 'worn items', 'favorites', 'this folder'):
            self.assertIn(text, status)


if __name__ == '__main__':
    unittest.main()
