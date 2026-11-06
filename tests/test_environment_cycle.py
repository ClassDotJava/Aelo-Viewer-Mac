"""Exercise the actual native selection/completion methods with delayed asset loads."""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
source=(root/'indra/newview/llaurexaworkspace.cpp').read_text()
def method(signature):
 start=source.index(signature);pos=source.index('{',start)+1;depth=1
 while depth:depth+=(source[pos]=='{')-(source[pos]=='}');pos+=1
 return source[start:pos]+'\n'
harness=r'''
#include "llaurexaviewcontrols.h"
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>
using S32=int;using LLExtStat=int;
struct LLUUID {std::string s;LLUUID(std::string v=""):s(v){}bool notNull()const{return !s.empty();}bool isNull()const{return s.empty();}bool operator!=(const LLUUID&o)const{return s!=o.s;}bool operator==(const LLUUID&o)const{return s==o.s;}bool operator<(const LLUUID&o)const{return s<o.s;}static const LLUUID null;};const LLUUID LLUUID::null;
struct LLSD {std::string s;LLSD(std::string v=""):s(v){}std::string asString()const{return s;}};
struct Control {std::string value;void setValue(std::string s){value=s;}void setText(std::string s){value=s;}LLSD getValue()const{return LLSD(value);}};
using LLComboBox=Control;using LLTextBox=Control;
struct LLSettingsBase {using ptr_t=std::shared_ptr<LLSettingsBase>;std::string type;explicit LLSettingsBase(std::string s):type(s){}std::string getSettingsType()const{return type;}};
struct LLFloater {virtual ~LLFloater()=default;};
struct Handle {LLFloater* p;LLFloater* get()const{return p;}};
struct Agent {LLUUID id{"account"};bool connected=true;LLUUID getID()const{return id;}bool getRegion()const{return connected;}}gAgent;
struct Item {LLUUID asset;bool trash=false;LLUUID getAssetUUID()const{return asset;}};
namespace LLFolderType {enum {FT_TRASH};}
struct Inventory {std::map<LLUUID,Item> items;const Item*getItem(const LLUUID&id){auto i=items.find(id);return i==items.end()?nullptr:&i->second;}LLUUID findCategoryUUIDForType(int){return LLUUID("trash");}bool isObjectDescendentOf(const LLUUID&id,const LLUUID&){return items.count(id)&&items[id].trash;}}gInventory;
struct LLEnvironment {
 enum {ENV_LOCAL,TRANSITION_DEFAULT};int writes=0,shared=0,selected=0;std::string last;
 static LLEnvironment&instance(){static LLEnvironment e;return e;}
 void setEnvironment(int env,LLSettingsBase::ptr_t p){assert(env==ENV_LOCAL);++writes;last=p->type;}
 void setSelectedEnvironment(int env,int){assert(env==ENV_LOCAL);++selected;}
 void setSharedEnvironment(){++shared;}
};
using Callback=std::function<void(LLUUID,LLSettingsBase::ptr_t,S32,LLExtStat)>;
std::vector<Callback> callbacks;
struct LLSettingsVOBase {static void getSettingsAsset(LLUUID,Callback cb){callbacks.push_back(cb);}};
struct LLSettingsVOSky {static LLSettingsBase::ptr_t buildFromLegacyPresetFile(std::string,std::string,LLSD&){return std::make_shared<LLSettingsBase>("sky");}};
struct LLSettingsVOWater {static LLSettingsBase::ptr_t buildFromLegacyPresetFile(std::string,std::string,LLSD&){return std::make_shared<LLSettingsBase>("water");}};
struct LLSettingsVODay {static LLSettingsBase::ptr_t buildFromLegacyPresetFile(std::string,std::string,LLSD&){return std::make_shared<LLSettingsBase>("daycycle");}};
const std::array<const char*,3>PRESET_ROWS={"sky","water","daycycle"};
struct LLFloaterAurexaEnvironment:LLFloater {
 struct Preset {std::string key,label,filename,directory;LLUUID asset,item;};
 std::array<std::vector<Preset>,3>mPresets;std::array<std::string,3>mAppliedPresets;
 AurexaViewControls::PresetRequests mPresetRequests;LLUUID mPresetAccount{"account"};bool mApplyingPreset=false;
 std::map<std::string,Control>controls;template<class T>T*getChild(std::string s){return &controls[s];}
 Handle getHandle(){return {this};}
 void selectPreset(S32,const std::string&);void clearPresetSelection();void useSharedLighting();void cyclePreset(S32,S32);
};
'''
checks=r'''
int main(){
 LLFloaterAurexaEnvironment f;auto&e=LLEnvironment::instance();
 f.mPresets[0]={{"a","A","","",LLUUID("asset-a"),LLUUID::null},{"b","B","","",LLUUID("asset-b"),LLUUID::null}};
 f.mPresets[1]={{"w","Water","","",LLUUID("asset-w"),LLUUID::null}};
 f.mPresets[2]={{"d","Day","","",LLUUID("asset-d"),LLUUID::null}};
 auto done=[](size_t n,const char*type,int status=0){callbacks.at(n)(LLUUID(),std::make_shared<LLSettingsBase>(type),status,0);};
 f.selectPreset(0,"a");f.selectPreset(0,"b");done(1,"sky");done(0,"sky");assert(e.writes==1 && f.mAppliedPresets[0]=="b");
 f.cyclePreset(0,1);assert(f.controls["sky_preset"].value=="a");done(2,"sky");
 f.selectPreset(0,"b");f.selectPreset(1,"w");done(4,"water");done(3,"sky");assert(f.mAppliedPresets[0]=="b" && f.mAppliedPresets[1]=="w");
 // A day cycle invalidates both older component requests.
 f.selectPreset(0,"a");f.selectPreset(1,"w");f.selectPreset(2,"d");int before=e.writes;done(5,"sky");done(6,"water");assert(e.writes==before);done(7,"daycycle");assert(f.mAppliedPresets[0].empty() && f.mAppliedPresets[1].empty() && f.mAppliedPresets[2]=="d");
 // Fixed water supersedes a pending day; late day response must not erase it.
 f.selectPreset(2,"d");f.selectPreset(1,"w");done(9,"water");before=e.writes;done(8,"daycycle");assert(e.writes==before && f.mAppliedPresets[1]=="w");
 // Region reset and close both invalidate outstanding responses.
 f.selectPreset(0,"a");f.useSharedLighting();before=e.writes;done(10,"sky");assert(e.writes==before && e.shared==1);
 f.selectPreset(0,"b");f.mPresetRequests.cancel();done(11,"sky");assert(e.writes==before);
 // Failed/wrong-type assets never change the environment.
 f.selectPreset(0,"a");done(12,"sky",1);f.selectPreset(0,"a");done(13,"water");assert(e.writes==before);
 f.selectPreset(0,"a");gAgent.id=LLUUID("other");done(14,"sky");gAgent.id=LLUUID("account");assert(e.writes==before);
 f.selectPreset(0,"a");gAgent.connected=false;done(15,"sky");gAgent.connected=true;assert(e.writes==before);
 // A deleted/trashed inventory preset cannot apply after download.
 f.mPresets[0].push_back({"item","Owned sky","","",LLUUID("asset-i"),LLUUID("item-i")});
 gInventory.items[LLUUID("item-i")]={LLUUID("asset-i"),false};f.selectPreset(0,"item");gInventory.items.clear();done(16,"sky");assert(e.writes==before);
 gInventory.items[LLUUID("item-i")]={LLUUID("asset-i"),true};f.selectPreset(0,"item");done(17,"sky");assert(e.writes==before);
 // Local legacy conversion takes the same completion/type-validation path.
 f.mPresets[0].push_back({"file","Local","Default","/windlight/skies",LLUUID::null,LLUUID::null});f.selectPreset(0,"file");assert(e.writes==before+1 && f.mAppliedPresets[0]=="file");
 assert(e.writes==e.selected && !f.mApplyingPreset);
 std::cout<<"PASS actual preset methods: rapid/reversed downloads, independent sky/water, day-cycle conflicts, region reset, close cancellation, errors, logout/account change, deletion/trash and local conversion dispatch.\n";
}
'''
with tempfile.TemporaryDirectory()as td:
 cpp=Path(td)/'environment.cpp';exe=Path(td)/'environment';cpp.write_text(harness+''.join(method(s)for s in ['void LLFloaterAurexaEnvironment::selectPreset(', 'void LLFloaterAurexaEnvironment::clearPresetSelection()', 'void LLFloaterAurexaEnvironment::useSharedLighting()', 'void LLFloaterAurexaEnvironment::cyclePreset('])+checks)
 subprocess.run(['g++','-std=c++17','-I'+str(root/'indra/newview'),str(cpp),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
