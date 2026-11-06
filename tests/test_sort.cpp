#include <algorithm>
#include <cassert>
#include <string>
#include <vector>
#include "llaurexasort.h"
struct Item {int id;std::string sort_name,category;long created;};
int main()
{
 const std::vector<Item> source{{1,"zebra","Clothing",50},{2,"alpha","Objects",20},{3,"beta","Animations",80},{4,"alpha","Clothing",20}};
 auto order=[&](const std::string& mode,bool asc){auto values=source;std::sort(values.begin(),values.end(),[&](const Item&a,const Item&b){return AurexaSort::before(a,b,mode,asc);});std::vector<int> ids;for(auto& v:values)ids.push_back(v.id);return ids;};
 assert((order("name",true)==std::vector<int>{2,4,3,1}));
 assert((order("name",false)==std::vector<int>{1,3,2,4}));
 assert((order("recent",false)==std::vector<int>{3,1,2,4}));
 assert((order("recent",true)==std::vector<int>{2,4,1,3}));
 assert((order("category",true)==std::vector<int>{3,4,1,2}));
 assert((order("category",false)==std::vector<int>{2,4,1,3}));
 for(auto mode:{"name","recent","category"}) for(bool asc:{true,false})
  for(const auto& a:source) for(const auto& b:source){assert(!AurexaSort::before(a,a,mode,asc));if(AurexaSort::before(a,b,mode,asc))assert(!AurexaSort::before(b,a,mode,asc));}
}
