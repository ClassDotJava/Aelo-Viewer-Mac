#include "llaurexaaopolicy.h"
#include <cassert>
#include <iostream>
int main() {
 using namespace AurexaAO;
 assert(randomIndex(0,0,0)==0 && randomIndex(0,1,0)==0);
 for(size_t count=2; count<=200; ++count) for(size_t current=0; current<count; ++current) {
   std::set<size_t> outcomes;
   for(size_t draw=0; draw<count-1; ++draw) {
     const auto next=randomIndex(current,count,draw);
     assert(next<count && next!=current); outcomes.insert(next);
   }
   assert(outcomes.size()==count-1);
 }
 assert(randomIndex(14,3,0)!=14%3);

 assert(chooseState({"Standing"},false,false,false)=="Standing");
 assert(chooseState({"Standing","Walking"},false,false,false)=="Walking");
 assert(chooseState({"Standing","Walking","Running"},false,false,false)=="Running");
 assert(chooseState({"Standing","Walking","Crouch walking"},false,false,false)=="Crouch walking");
 assert(chooseState({"Standing","Flying","Hovering"},false,false,false)=="Flying");
 assert(chooseState({"Flying","Flying up"},false,false,false)=="Flying up");
 assert(chooseState({"Falling","Landing"},false,false,false)=="Landing");
 assert(chooseState({"Standing","Turning left"},false,false,false)=="Turning left");
 assert(chooseState({"Standing"},true,false,false).empty());
 assert(chooseState({"Sitting"},false,false,false).empty());
 assert(chooseState({"Ground sitting","Standing"},true,false,false).empty());
 assert(chooseState({"Ground sitting","Sitting"},true,true,false)=="Ground sitting");
 assert(chooseState({"Standing"},true,true,false)=="Sitting");
 assert(chooseState({"Walking"},false,true,true).empty());
 assert(chooseState({},false,true,false).empty());
 assert(chooseState({"Unknown animation"},false,true,false).empty());
 for(auto state:states) {
   assert(validState(state));
   if(std::string(state)!="Typing") assert(chooseState({state},false,true,false)==state);
 }
 assert(chooseState({"Typing","Standing"},false,false,false)=="Standing");
 assert(chooseState({"Typing","Walking"},false,false,false)=="Walking");
 assert(chooseState({"Typing"},false,false,false).empty());
 assert(firestormState("Standing:CY:RN:CT30")=="Standing");
 assert(firestormState("Sitting On Ground")=="Ground sitting");
 assert(firestormState("Pre Jumping")=="Pre-jump");
 assert(firestormState("Hover.U")=="Flying up");
 assert(firestormState("Typing")=="Typing");
 assert(firestormState("Swimming Forward").empty());
 assert(!validState("Not an AO state"));
 assert(cycleIndex(0,0,false)==0);
 assert(cycleIndex(0,1,true)==0);
 assert(cycleIndex(2,3,false)==0);
 assert(cycleIndex(0,3,true)==2);
 assert(cycleIndex(99,3,true)==2);
 std::cout << "PASS: AO state precedence, seat/ground-sit pauses, suspended/unknown states and stand cycling.\n";
}
