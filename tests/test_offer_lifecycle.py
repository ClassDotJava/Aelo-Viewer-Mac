"""Compile and exercise the ACTUAL onChange body with a minimal panel/channel harness.
Run: python tests/test_offer_lifecycle.py [source-root]
Requires g++; the full viewer remains covered by the separate syntax/build checks.
"""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
source=(root/'indra/newview/llnotificationofferhandler.cpp').read_text()
start=source.index('void LLOfferHandler::onChange(');brace=source.index('{',start);depth=1;end=brace+1
while depth:
 depth+=(source[end]=='{')-(source[end]=='}');end+=1
body=source[start:end]
harness=r'''
#include <vector>
#include <functional>
#include <memory>
#include <cassert>
#include <algorithm>
#include <iostream>
struct Notification { int id; int getID() const {return id;} };
using LLNotificationPtr=std::shared_ptr<Notification>;
struct LLToastNotifyPanel {
 int id; bool dead=false;
 explicit LLToastNotifyPanel(int i):id(i) {}
 virtual ~LLToastNotifyPanel()=default;
 bool isDead() const {return dead;} int getID() const {return id;}
 static std::vector<std::reference_wrapper<LLToastNotifyPanel>> panels;
 static auto instance_snapshot() {return panels;}
};
std::vector<std::reference_wrapper<LLToastNotifyPanel>> LLToastNotifyPanel::panels;
struct LLIMToastNotifyPanel:LLToastNotifyPanel {
 using LLToastNotifyPanel::LLToastNotifyPanel; int updates=0;
 void updateNotification() {++updates;}
};
struct Channel {
 std::vector<int> visible{7,8};
 void removeToastByNotificationID(int id) {visible.erase(std::remove(visible.begin(),visible.end(),id),visible.end());}
};
struct Handle { Channel* channel; bool isDead() const {return !channel;} Channel* get() {return channel;} };
struct LLOfferHandler {Handle mChannel; void onChange(LLNotificationPtr);};
'''
checks=r'''
int main() {
 for(bool reverse:{false,true}) {
  LLIMToastNotifyPanel first(7),second(7),other(8),dead(7);dead.dead=true;
  LLToastNotifyPanel toast(7);
  LLToastNotifyPanel::panels={first,toast,second,other,dead};
  if(reverse) std::reverse(LLToastNotifyPanel::panels.begin(),LLToastNotifyPanel::panels.end());
  Channel channel;LLOfferHandler handler{{&channel}};
  handler.onChange(std::make_shared<Notification>(Notification{7}));
  assert(first.updates==1 && second.updates==1 && other.updates==0 && dead.updates==0);
  assert(channel.visible==std::vector<int>{8});
  handler.onChange(std::make_shared<Notification>(Notification{7})); // repeated event is harmless
  assert(channel.visible==std::vector<int>{8});
  handler.mChannel.channel=nullptr;handler.onChange(std::make_shared<Notification>(Notification{7}));
 }
 LLToastNotifyPanel::panels.clear();Channel channel;LLOfferHandler handler{{&channel}};
 handler.onChange(std::make_shared<Notification>(Notification{7}));
 assert(channel.visible==std::vector<int>{8}); // stored toast, no live panel
 std::cout<<"PASS offer updates all IM copies and dismisses only its toast, regardless of order; safe after channel destruction.\n";
}
'''
with tempfile.TemporaryDirectory() as temp:
 cpp=Path(temp)/'offer.cpp';cpp.write_text(harness+body+checks);binary=Path(temp)/'offer'
 subprocess.run(['g++','-std=c++17',str(cpp),'-o',str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
