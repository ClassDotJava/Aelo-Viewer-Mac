// Folder browsing regression scenarios; no viewer/network required.
#include "llaurexafolders.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>

struct Entry
{
    int id, parent;
    std::string sort_name, category;
    long created;
    bool is_folder, is_link;
};
int main()
{
    // A creator package keeps its garment, HUD, nested size folder and item
    // link together. The same original also remains in the flat collection.
    const std::vector<Entry> inventory = {
        {1,0,"clothing","Clothing",50,true,false},
        {2,1,"creator hair","Hair",40,true,false},
        {3,2,"hair","Hair",30,false,false},
        {4,2,"hud","HUDs",40,false,false},
        {5,2,"sizes","Unsorted",20,true,false},
        {6,5,"small","Hair",20,false,false},
        {7,2,"outfit link","Hair",30,false,true},
        {8,0,"loose notecard","Documents",50,false,false},
        {9,0,"package shortcut","Hair",40,true,true},
        {10,0,"empty folder","Unsorted",0,true,false}
    };
    auto descendant = [&](const Entry& e, int scope) {
        int parent = e.parent;
        while (parent != scope && parent != 0)
        {
            auto it = std::find_if(inventory.begin(),inventory.end(),[&](const Entry& p){return p.id==parent;});
            assert(it!=inventory.end()); parent=it->parent;
        }
        return parent==scope;
    };
    auto browse = [&](int scope, bool folders, bool collection, bool search, std::string category="") {
        std::vector<int> ids;
        for(const auto& e:inventory)
            if(AurexaFolders::include(e.is_folder,e.is_link,folders,collection,search,e.parent==scope,descendant(e,scope)) &&
               (category.empty() || e.category==category)) ids.push_back(e.id);
        return ids;
    };
    assert((browse(0,true,true,false)==std::vector<int>{1,8,9,10}));
    assert((browse(1,true,true,false)==std::vector<int>{2}));
    assert((browse(2,true,true,false)==std::vector<int>{3,4,5,7}));
    assert((browse(5,true,true,false)==std::vector<int>{6}));
    assert(browse(10,true,true,false).empty());
    // A category search discovers nested product folders. Opening that folder
    // without filters then reveals the HUD and subfolder too (assertion above).
    assert((browse(0,true,true,true,"Hair")==std::vector<int>{2,3,6}));
    assert((browse(2,true,true,true,"Hair")==std::vector<int>{3,6}));
    assert((browse(0,false,true,false)==std::vector<int>{3,4,6,8}));
    assert((browse(0,false,false,false)==std::vector<int>{3,4,6,8}));
    // Global sidebar sections can include original folders, never alias duplicates.
    assert((browse(0,true,false,false,"Hair")==std::vector<int>{2,3,6}));
    for(const auto& mode:{"name","recent","category"}) for(bool asc:{false,true})
    {
        auto sorted=inventory;
        std::sort(sorted.begin(),sorted.end(),[&](const Entry& a,const Entry& b){return AurexaFolders::before(a,b,mode,asc);});
        bool seen_item=false;
        for(const auto& e:sorted) { if(!e.is_folder) seen_item=true; else assert(!seen_item); }
        Entry a{100,0,"same","Hair",20,true,false},b=a;b.id=101;
        assert(AurexaFolders::before(a,b,mode,asc));
        assert(!AurexaFolders::before(b,a,mode,asc));
    }
    std::cout<<"PASS folder hierarchy, empty folders, aliases, scoped category searches, flat-view deduplication and six sort orders.\n";
}
