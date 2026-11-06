#include "llaurexacollectionlayout.h"
#include <cassert>
#include <map>
#include <set>
#include <iostream>
using namespace AurexaCollection;
bool overlaps(const Box& a,const Box& b) {return a.left<b.left+b.width && b.left<a.left+a.width && a.top<b.top+b.height && b.top<a.top+a.height;}
int main() {
 size_t cases=0;
 // Actual native layout routine: minimum size, default, 1080p logical sizes at 100/125/150% and larger windows.
 for(auto size:std::vector<std::pair<int,int>>{{1040,680},{1120,680},{1280,680},{1536,800},{1800,960}})
 for(bool form:{false,true})for(bool bulk:{false,true})for(bool organize:{false,true})for(bool folder:{false,true}) {
  auto boxes=layout(size.first,size.second,form,bulk);std::map<std::string,Box> byname;
  byname.emplace("root",Box{"root","",0,0,size.first,size.second,0});
  for(const auto& b:boxes)assert(byname.emplace(b.name,b).second);
  std::set<std::string> skip={"reduce_motion","bulk_explain","detail_label","empty","detail_empty","detail_thumbnail","detail_placeholder","object_preview"};
  if(!form)skip.insert("new_folder_form");
  if(!bulk)skip.insert("bulk_tools");
  skip.insert(organize?"preview_group":"organize_group");skip.insert(folder?"folder_rule":"folder_category_note");
  auto visible=[&](const Box& b) {std::string id=b.name;while(id!="root") {if(skip.count(id))return false;id=byname.at(id).parent;}return true;};
  for(size_t i=0;i<boxes.size();++i) {
   const auto& a=boxes[i];if(!visible(a))continue;const auto& parent=byname.at(a.parent);
   if(!(a.left>=0 && a.top>=0 && a.width>0 && a.height>0 && a.left+a.width<=parent.width && a.top+a.height<=parent.height)) {std::cerr<<a.name<<" bounds at "<<size.first<<"x"<<size.second<<"\n";return 1;}
   for(size_t j=i+1;j<boxes.size();++j) {const auto& b=boxes[j];if(!visible(b) || std::string(a.parent)!=b.parent)continue;if(overlaps(a,b)) {std::cerr<<a.name<<" overlaps "<<b.name<<"\n";return 1;}}
  }
  assert(byname.at("gallery_scroll").height>=250);
  ++cases;
 }
 std::cout<<"PASS "<<cases<<" native Collection layout states: bounds, sibling separation, expanded forms, bulk/inspector states and UI-scale dimensions.\n";
}
