#include "llaurexacollectionlayout.h"
#include "llaurexalayout.h"
#include <cassert>
#include <map>
#include <string>
int main(){
 for(int w:{1040,1120,1440,1920})for(int h:{680,800,1080})for(bool form:{false,true})for(bool bulk:{false,true}){
  const auto boxes=AurexaCollection::layout(w,h,form,bulk);std::map<std::string,AurexaCollection::Box> b;
  for(auto x:boxes)b.emplace(x.name,x);
  for(auto x:boxes){
   assert(x.width>0&&x.height>0);
   if(std::string(x.parent)=="root"){assert(x.left>=0&&x.top>=25&&x.left+x.width<=w&&x.top+x.height<=h);}
  }
  assert(b.at("subtitle").top+b.at("subtitle").height<b.at("search").top);
  assert(b.at("search").top+b.at("search").height<b.at("category_filter").top);
  assert(b.at("category_filter").top+b.at("category_filter").height<b.at("folder_back").top);
  assert(b.at("folder_back").top+b.at("folder_back").height<b.at("gallery_scroll").top);
  if(form)assert(b.at("new_folder_form").top+b.at("new_folder_form").height<b.at("gallery_scroll").top);
 }
 for(auto c:AurexaLayout::lofiHome())assert(c.left>=0&&c.top>=25&&c.left+c.width<=880&&c.top+c.height<=620);
}
