"""Execute the production add/drop methods against a small native command model."""
from pathlib import Path
import subprocess,sys,tempfile,xml.etree.ElementTree as ET
repo=Path(sys.argv[1]).resolve();source=(repo/'indra/newview/lltoolbarview.cpp').read_text()
add=source.split('S32 LLToolBarView::addCommand(',1)[1].split('S32 LLToolBarView::removeCommand',1)[0]
add='S32 LLToolBarView::addCommand('+add
drop=source.split('bool LLToolBarView::handleDropTool(',1)[1].split('void LLToolBarView::resetDragTool',1)[0]
drop='bool LLToolBarView::handleDropTool('+drop
preamble=r'''
#include <algorithm>
#include <cassert>
#include <string>
#include <vector>
using S32=int;
namespace LLToolBarEnums { enum EToolBarLocation{TOOLBAR_NONE,TOOLBAR_LEFT,TOOLBAR_RIGHT,TOOLBAR_BOTTOM,TOOLBAR_RADIAL,TOOLBAR_COUNT,TOOLBAR_FIRST=TOOLBAR_LEFT,TOOLBAR_LAST=TOOLBAR_RADIAL}; }
struct LLCommandId{std::string name;LLCommandId(const std::string& n):name(n){}bool operator==(const LLCommandId& b)const{return name==b.name;}};
struct LLCommandManager{static LLCommandManager& instance(){static LLCommandManager m;return m;} void* getCommand(const LLCommandId&id){return id.name=="bad"?nullptr:this;}};
namespace LLAssetType{enum EType{AT_WIDGET,AT_OTHER};}
enum EDragAndDropType{DAD_WIDGET,DAD_PERSON,DAD_OTHER};
struct LLInventoryObject{std::string id;LLAssetType::EType type=LLAssetType::AT_WIDGET;auto getUUID(){return id;}auto getType(){return type;}};
struct LLToolBar{
 static const int RANK_NONE=-1;std::vector<std::string> list;bool radial=false,readonly=false;
 bool isRadial(){return radial;}bool isReadOnly(){return readonly;}
 int getRankFromPosition(S32 x,S32){return std::clamp(x,0,int(list.size()));}
 int getRankFromPosition(const LLCommandId&id){auto it=std::find(list.begin(),list.end(),id.name);return it==list.end()?-1:int(it-list.begin());}
 int removeCommand(const LLCommandId&id){int i=getRankFromPosition(id);if(i>=0)list.erase(list.begin()+i);return i;}
 bool addCommand(const LLCommandId&id,int rank=-1){if(getRankFromPosition(id)>=0)return false; if(rank<0||rank>int(list.size()))rank=list.size();list.insert(list.begin()+rank,id.name);return true;}
};
struct LLToolBarButton{LLToolBar* parent;template<class T>T* getParentByType(){return parent;}};
struct LLToolBarView {
 LLToolBar* mToolbars[5];LLToolBarButton* mDragToolbarButton=nullptr;int saves=0;
 void saveToolbars(){++saves;}
 S32 addCommand(const LLCommandId&,LLToolBarEnums::EToolBarLocation,int=-1);
 static bool handleDropTool(void*,EDragAndDropType,S32,S32,LLToolBar*);
 static void resetDragTool(LLToolBarButton*);
};
LLToolBarView* gToolBarView;
void LLToolBarView::resetDragTool(LLToolBarButton* b){gToolBarView->mDragToolbarButton=b;}
'''
checks=r'''
int main(){
 LLToolBar left,right,bottom,wheel,toybox;wheel.radial=true;toybox.readonly=true;
 LLToolBarView v;gToolBarView=&v;v.mToolbars[1]=&left;v.mToolbars[2]=&right;v.mToolbars[3]=&bottom;v.mToolbars[4]=&wheel;
 left.list={"inventory","chat"};wheel.list={"inventory","view"};
 assert(v.addCommand(LLCommandId("inventory"),LLToolBarEnums::TOOLBAR_RIGHT)==2);
 assert(left.list==std::vector<std::string>{"chat"});assert(wheel.list==std::vector<std::string>({"inventory","view"}));
 assert(v.addCommand(LLCommandId("chat"),LLToolBarEnums::TOOLBAR_RADIAL)==4);
 assert(left.list==std::vector<std::string>{"chat"});
 int saves=v.saves;assert(!v.addCommand(LLCommandId("bad"),LLToolBarEnums::TOOLBAR_RADIAL));assert(v.saves==saves);
 assert(!v.addCommand(LLCommandId("view"),LLToolBarEnums::TOOLBAR_NONE));
 LLInventoryObject item{"chat"};LLToolBarButton origin{&wheel};v.mDragToolbarButton=&origin;
 assert(v.handleDropTool(&item,DAD_WIDGET,0,0,&wheel));
 assert(wheel.list==std::vector<std::string>({"chat","inventory","view"}));assert(left.list==std::vector<std::string>{"chat"});
 item.id="camera";v.mDragToolbarButton=nullptr;assert(v.handleDropTool(&item,DAD_WIDGET,2,0,&wheel));
 assert(wheel.list[2]=="camera");assert(!v.handleDropTool(nullptr,DAD_WIDGET,0,0,&wheel));
 assert(!v.handleDropTool(&item,DAD_PERSON,0,0,&wheel));item.id="bad";assert(!v.handleDropTool(&item,DAD_WIDGET,0,0,&wheel));
 item.id="inventory";assert(v.handleDropTool(&item,DAD_WIDGET,0,0,&bottom));
 assert(right.list.empty());assert(bottom.list==std::vector<std::string>{"inventory"});
 assert(std::count(wheel.list.begin(),wheel.list.end(),"inventory")==1);
 item.id="chat";v.mDragToolbarButton=&origin;assert(v.handleDropTool(&item,DAD_WIDGET,0,0,&toybox));
 assert(std::find(wheel.list.begin(),wheel.list.end(),"chat")==wheel.list.end());assert(left.list==std::vector<std::string>{"chat"});
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'test.cpp';p.write_text(preamble+add+drop+checks);exe=Path(t)/'test'
 subprocess.run(['g++','-std=c++17',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
root=ET.parse(repo/'indra/newview/app_settings/settings_per_account.xml').getroot()
setting=root.find('map');nodes=list(setting);entry=nodes[next(i for i,n in enumerate(nodes) if n.tag=='key' and n.text=='AurexaRadialCommands')+1]
values=[n.text for n in entry.find('array')]
commands={n.get('name') for n in ET.parse(repo/'indra/newview/app_settings/commands.xml').getroot()}
assert len(values)==8 and len(set(values))==8 and set(values)<=commands
layout=ET.parse(repo/'indra/newview/skins/default/xui/en/panel_toolbar_view.xml')
assert all(n.get('button_panel.background_visible')=='false' for n in layout.iter('toolbar'))
print('PASS production tool moves/reorder/drop validation, independent wheel/docks, no duplicates, valid defaults and transparent toolbar panels')
