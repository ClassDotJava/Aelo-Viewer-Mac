from pathlib import Path
import subprocess,tempfile
n=Path(__file__).resolve().parents[1]/'source/indra/newview'
s=(n/'llsidepanelinventory.cpp').read_text();start=s.index('void LLSidepanelInventory::draw()');end=s.index('\nvoid LLSidepanelInventory::updateInbox()',start)
code="""#include <cassert>
using F64=double;
struct LLFrameTimer{static double now;static double getElapsedSeconds(){return now;}};double LLFrameTimer::now=0;
struct LLPanel{void draw(){}};
struct Inventory{bool ready=false;bool isInventoryUsable(){return ready;}}gInventory;
struct Handle{bool ready=false;void*get(){return ready?this:nullptr;}};
struct LLSidepanelInventory:LLPanel{Handle mInventoryPanelInbox;double mNextInboxCheck=0;int attempts=0;bool available=false;void updateInbox(){++attempts;if(available)mInventoryPanelInbox.ready=true;}void draw();};
"""+s[start:end]+"""
int main(){LLSidepanelInventory p;p.draw();assert(p.attempts==0);gInventory.ready=true;
LLFrameTimer::now=1;p.draw();assert(p.attempts==0);LLFrameTimer::now=2;p.draw();assert(p.attempts==1);
for(int i=0;i<1000;++i){p.draw();}
assert(p.attempts==1);
p.available=true;LLFrameTimer::now=4;p.draw();assert(p.attempts==2&&p.mInventoryPanelInbox.ready);
LLFrameTimer::now=100;p.draw();assert(p.attempts==2);}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(code)
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS visible inbox recovery: delayed login, delayed folder, throttling, stop after setup.')
