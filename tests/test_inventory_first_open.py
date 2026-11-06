from pathlib import Path
import tempfile,subprocess
r=Path(__file__).resolve().parents[1];n=r/'source/indra/newview'
def extract(text,sig):
 start=text.index(sig);end=text.index('{',start)+1;depth=1
 while depth:depth+=(text[end]=='{')-(text[end]=='}');end+=1
 return text[start:end]
inv=(n/'llinventorypanel.cpp').read_text();side=(n/'llsidepanelinventory.cpp').read_text();main=(n/'llpanelmaininventory.cpp').read_text()
f=extract(main,'void LLPanelMainInventory::onVisibilityChange(');assert 'LLPanel::onVisibilityChange(new_visibility)' in f and 'if (new_visibility && mActivePanel) initInventoryViews();' in f
cpp='''#include <cassert>
#include <type_traits>
struct LLUUID{bool notNull() const{return true;}};namespace LLFolderType{enum EType{FT_INBOX};}
struct LLPanelMarketplaceInbox{void onClearSearch(){}};
struct LLInventoryModelBackgroundFetch{static LLInventoryModelBackgroundFetch&instance(){static LLInventoryModelBackgroundFetch f;return f;}void start(LLUUID){}};
const char*MARKETPLACE_INBOX_PANEL="marketplace";
struct LLPanel{void draw(){}};constexpr int VIEWS_UNINITIALIZED=0;
struct LLInventoryPanel:LLPanel{int mViewsInitialized=0,starts=0;void initializeViewBuilding(){if(!mViewsInitialized){++starts;mViewsInitialized=1;}}void updateSelection(){}void draw();};
struct LLButton{bool toggled=false;void setToggleState(bool v){toggled=v;}};
struct Main{bool single=true;int initialized=0;bool isSingleFolderMode(){return single;}void toggleViewMode(){single=!single;}void selectAllItemsPanel(){}void initInventoryViews(){++initialized;}};
struct Layout{bool visible=false;void setVisible(bool v){visible=v;}};
struct Handle{LLInventoryPanel*p=nullptr;LLInventoryPanel*get(){return p;}};
struct Inventory{LLUUID findCategoryUUIDForType(LLFolderType::EType){return {};}bool usable=true;bool isInventoryUsable(){return usable;}}gInventory;
const char*INBOX_BUTTON_NAME="inbox";
struct LLSidepanelInventory{Main main;Main*mPanelMainInventory=&main;Layout layout;Layout*mInboxLayoutPanel=&layout;LLButton button;bool mInboxEnabled=false,exists=true,observing=false;int expanded=0,updates=0;LLInventoryPanel panel;Handle mInventoryPanelInbox;
template<class T>T*getChild(const char*){if constexpr(std::is_same_v<T,LLButton>)return &button;else{static LLPanelMarketplaceInbox inbox;return &inbox;}}void updateInbox(){++updates;if(exists){mInboxEnabled=true;mInventoryPanelInbox.p=&panel;}else observeInboxCreation();}void observeInboxCreation(){observing=true;}void onToggleInboxBtn(){++expanded;}void openInbox();};
'''+extract(inv,'void LLInventoryPanel::draw()')+'\n'+extract(side,'void LLSidepanelInventory::openInbox()')+'''
int main(){LLInventoryPanel p;p.draw();assert(p.starts==1);p.draw();assert(p.starts==1);p.mViewsInitialized=3;p.draw();assert(p.starts==1);
LLSidepanelInventory s;s.openInbox();assert(!s.main.single&&s.layout.visible&&s.button.toggled&&s.panel.starts==1&&s.expanded==1);s.openInbox();assert(s.panel.starts==1&&s.expanded==2);
LLSidepanelInventory pending;pending.exists=false;pending.openInbox();assert(pending.observing&&pending.button.toggled&&!pending.mInboxEnabled);pending.exists=true;pending.openInbox();assert(pending.layout.visible&&pending.panel.starts==1);
LLSidepanelInventory early;gInventory.usable=false;early.openInbox();assert(early.updates==0&&early.observing);gInventory.usable=true;early.openInbox();assert(early.layout.visible&&early.panel.starts==1);}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'test.cpp').write_text(cpp);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
print('PASS inventory: first draw starts once, repeat opens, single-folder to inbox, missing/delayed inbox, readiness transition, visibility forwarding. UI stubs, not live account.')
