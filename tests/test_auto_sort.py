"""Compile the actual native auto-sort/category methods against an inventory fixture.
Run: python tests/test_auto_sort.py [source-root]. No viewer/server connection needed.
"""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
source=(root/'indra/newview/llfloateraurexa.cpp').read_text()
def method(signature):
 start=source.index(signature);brace=source.index('{',start);depth=1;end=brace+1
 while depth:
  depth+=(source[end]=='{')-(source[end]=='}');end+=1
 return source[start:end]+'\n'
harness=r'''
#include "llaurexacategories.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <map>
using S32=int;
struct LLUUID {
 std::string s; LLUUID(std::string v=""):s(v){} std::string asString() const{return s;}
 bool isNull() const{return s.empty();} bool operator<(const LLUUID& o) const{return s<o.s;}
 bool operator==(const LLUUID& o) const{return s==o.s;} bool operator!=(const LLUUID& o) const{return s!=o.s;}
};
struct LLSD {
 std::map<std::string,LLSD> values;std::string value;
 LLSD& operator[](const std::string& key){return values[key];}
 const LLSD& operator[](const std::string& key) const{static LLSD empty;auto it=values.find(key);return it==values.end()?empty:it->second;}
 LLSD& operator=(const std::string& s){value=s;return *this;}
 std::string asString() const{return value;}
};
struct LLFrameTimer {float elapsed=0;float getElapsedTimeF32(){return elapsed+=.000001f;}};
namespace LLAssetType {enum Type {AT_OBJECT,AT_CLOTHING,AT_BODYPART,AT_ANIMATION,AT_TEXTURE,AT_NOTECARD,AT_LSL_TEXT,AT_LANDMARK,AT_SOUND,AT_GESTURE,AT_SETTINGS,AT_MATERIAL,AT_MESH,AT_CALLINGCARD,OTHER};}
namespace LLWearableType {enum Type {WT_SHOES,WT_HAIR,WT_SKIN,WT_TATTOO,WT_UNIVERSAL,WT_EYES,WT_ALPHA,OTHER};}
namespace LLFolderType {enum {FT_TRASH};}
struct LLViewerInventoryItem {
 LLUUID id,parent;std::string name;LLAssetType::Type type=LLAssetType::AT_OBJECT;bool link=false,wearable=false;
 LLWearableType::Type wear=LLWearableType::OTHER;
 LLUUID getUUID() const{return id;}LLUUID getParentUUID() const{return parent;}
 const std::string& getName() const{return name;}bool getIsLinkType() const{return link;}
 auto getType() const{return type;}auto getWearableType() const{return wear;}bool isWearableType()const{return wearable;}
};
struct Inventory {
 std::map<LLUUID,LLViewerInventoryItem> items,folders;
 LLUUID getRootFolderID() const{return LLUUID("root");}
 LLUUID findCategoryUUIDForType(int) const{return LLUUID("trash");}
 const LLViewerInventoryItem* getItem(LLUUID id) const{auto i=items.find(id);return i==items.end()?nullptr:&i->second;}
 const LLViewerInventoryItem* getCategory(LLUUID id) const{auto i=folders.find(id);return i==folders.end()?nullptr:&i->second;}
 bool isObjectDescendentOf(LLUUID id,LLUUID ancestor) const {
  for(int limit=0;limit<100;++limit){auto* obj=getItem(id);if(!obj)obj=getCategory(id);if(!obj)return false;id=obj->parent;if(id==ancestor)return true;}
  return false;
 }
} gInventory;
struct Control {std::string text;void setText(std::string s){text=s;}void setLabel(std::string s){text=s;}};
using LLTextBox=Control;using LLButton=Control;
const auto& CATEGORIES=AurexaCategories::names;
struct LLFloaterAurexa {
 bool mAutoRequested=false,mAutoSorting=false,mBuilt=true,mHasUndo=false;
 size_t mAutoCursor=0,mAutoChanged=0;S32 mAutoStage=0;int saves=0;
 LLSD mAutoMetadata,mMetadata,mUndoMetadata;std::map<LLUUID,AurexaCategories::Counts> mAutoCounts;
 std::vector<LLUUID> mIndexItems,mIndexFolders;std::map<std::string,Control> controls;
 template<class T>T* getChild(std::string name){return &controls[name];}
 void cancelAutoSort();void checkpoint();void advanceAutoSort();
 std::string categoryFor(const LLViewerInventoryItem*,bool automatic=true) const;
 void finishEdit(){cancelAutoSort();++saves;}
 void begin(){mAutoSorting=true;mAutoMetadata=mMetadata;mAutoCursor=0;mAutoStage=0;mAutoChanged=0;mAutoCounts.clear();}
 void finish(){int limit=10000;while(mAutoSorting && --limit)advanceAutoSort();assert(limit>0);}
};
'''
checks=r'''
int main(){
 LLFloaterAurexa f;
 auto folder=[&](std::string id,std::string parent,std::string name){LLViewerInventoryItem x;x.id=LLUUID(id);x.parent=LLUUID(parent);x.name=name;gInventory.folders[x.id]=x;f.mIndexFolders.push_back(x.id);};
 auto item=[&](std::string id,std::string parent,std::string name,LLAssetType::Type type=LLAssetType::AT_OBJECT){LLViewerInventoryItem x;x.id=LLUUID(id);x.parent=LLUUID(parent);x.name=name;x.type=type;gInventory.items[x.id]=x;f.mIndexItems.push_back(x.id);};
 folder("bundle","root","Creator collection");folder("fashion","bundle","Luna dress");folder("misc","bundle","Assorted 104");folder("manual","root","My stuff");folder("trash","root","Trash");
 for(int n=0;n<1234;++n)item("i"+std::to_string(n),"fashion","Variant "+std::to_string(n));
 item("hud","fashion","Dress HUD");item("demo","fashion","Dress DEMO");item("note","fashion","Readme",LLAssetType::AT_NOTECARD);
 item("chair","misc","Lounge chair");item("unknown","misc","Thing 104");item("sound","misc","Hair",LLAssetType::AT_SOUND);
 item("link","misc","Luna dress");gInventory.items[LLUUID("link")].link=true;
 item("gone","trash","Vintage chair");item("deleted","misc","Vintage chair");gInventory.items.erase(LLUUID("deleted"));
 item("brows","misc","Hair");auto& brow=gInventory.items[LLUUID("brows")];brow.wearable=true;brow.wear=LLWearableType::WT_HAIR;brow.type=LLAssetType::AT_BODYPART;
 item("rule","manual","Thing 20");item("rulehud","manual","HUD");
 f.mMetadata["items"]["i3"]["category"]="Unsorted";
 f.mMetadata["items"]["i0"]["category"]="Accessories";f.mMetadata["items"]["i0"]["tags"]="keep me";
 f.mMetadata["folders"]["manual"]["category"]="Furniture";f.mMetadata["folders"]["manual"]["display_category"]="Home & decor";
 // Cancellation discards staged labels and preserves all original metadata.
 f.begin();f.advanceAutoSort();assert(f.mAutoSorting && f.mAutoCursor<=256 && f.saves==0);
 assert(f.mMetadata["items"]["i1"]["auto_category"].asString().empty());f.cancelAutoSort();assert(f.saves==0);
 // A manual edit cancels a pending sort, then wins over generated labels.
 f.begin();f.advanceAutoSort();f.checkpoint();assert(!f.mAutoSorting);f.mMetadata["items"]["i2"]["category"]="Jewelry";
 f.begin();f.finish();assert(f.saves==1 && f.mHasUndo);
 assert(f.mMetadata["items"]["i1"]["auto_category"].asString()=="Clothing");
 assert(f.categoryFor(gInventory.getItem(LLUUID("i0")))=="Accessories");
 assert(f.categoryFor(gInventory.getItem(LLUUID("i2")))=="Jewelry");
 assert(f.categoryFor(gInventory.getItem(LLUUID("i3")))=="Unsorted");
 assert(f.mMetadata["items"]["i0"]["tags"].asString()=="keep me");
 assert(f.categoryFor(gInventory.getItem(LLUUID("hud")))=="HUDs");
 assert(f.categoryFor(gInventory.getItem(LLUUID("demo")))=="Demos");
 assert(f.categoryFor(gInventory.getItem(LLUUID("note")))=="Documents");
 assert(f.categoryFor(gInventory.getItem(LLUUID("chair")))=="Furniture");
 assert(f.categoryFor(gInventory.getItem(LLUUID("unknown")))=="Random objects");
 assert(f.categoryFor(gInventory.getItem(LLUUID("sound")))=="Sounds");
 assert(f.categoryFor(gInventory.getItem(LLUUID("brows")))=="Brows & bald bases");
 assert(f.categoryFor(gInventory.getItem(LLUUID("rule")))=="Furniture");
 assert(f.categoryFor(gInventory.getItem(LLUUID("rulehud")))=="HUDs");
 for(auto id:{"gone","deleted","link"})assert(f.mMetadata["items"][id]["auto_category"].asString().empty());
 assert(f.mMetadata["folders"]["fashion"]["auto_category"].asString()=="Clothing");
 assert(f.mMetadata["folders"]["misc"]["auto_category"].asString()=="Mixed folders");
 assert(f.mMetadata["folders"]["manual"]["display_category"].asString()=="Home & decor");
 assert(f.mMetadata["folders"]["bundle"]["auto_category"].asString()=="Mixed folders");
 // Repeated sorting is stable, and a later rename is reclassified.
 f.begin();f.finish();assert(f.mAutoChanged==0);
 gInventory.items[LLUUID("unknown")].name="Blue sofa";f.begin();f.finish();
 assert(f.categoryFor(gInventory.getItem(LLUUID("unknown")))=="Furniture");
 f.mMetadata=f.mUndoMetadata;f.mHasUndo=false;
 assert(f.categoryFor(gInventory.getItem(LLUUID("unknown")))=="Random objects");
 // No sort path changed any server folder location or link.
 assert(gInventory.getItem(LLUUID("chair"))->parent==LLUUID("misc"));assert(gInventory.getItem(LLUUID("link"))->link);
 std::cout<<"PASS actual batch methods: 1,200+ items; bounded work, cancel, manual priority, native types, folder propagation, links/trash/deletion, repeat, rename, undo.\n";
}
'''
with tempfile.TemporaryDirectory() as td:
 cpp=Path(td)/'sort.cpp';exe=Path(td)/'sort'
 cpp.write_text(harness+''.join(method(s) for s in ['void LLFloaterAurexa::cancelAutoSort()', 'void LLFloaterAurexa::checkpoint()', 'std::string LLFloaterAurexa::categoryFor(', 'void LLFloaterAurexa::advanceAutoSort()'])+checks)
 subprocess.run(['g++','-std=c++17','-I'+str(root/'indra/newview'),str(cpp),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
