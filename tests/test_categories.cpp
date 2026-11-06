#include "llaurexacategories.h"
#include <cassert>
#include <iostream>
int main() {
    using namespace AurexaCategories;
    for (auto name : {"Brow Shaper", "bald base", "NEW - EYEBROWS", "Brows Shape"}) assert(suggest(name) == "Brows & bald bases");
    for (auto name : {"Hairbase", "Hair Base", "SKIN", "Lipstick", "tattoo layer"}) assert(suggest(name) == "Skin & makeup");
    for (auto name : {"Luna Hair", "HAIR - brown", "Wig"}) assert(suggest(name) == "Hair");
    for (auto name : {"Mesh Hair HUD", "Hair resizer", "Dress HUD"}) { assert(suggest(name) == "HUDs"); assert(!folderEligible(name)); }
    for (auto name : {"DEMO Hair", "Dress Demo", "Demos HUD"}) { assert(suggest(name) == "Demos"); assert(!folderEligible(name)); }
    for (auto name : {"chairman", "Huddle", "demolition", "hairpin", "Thing 104"}) assert(suggest(name).empty());
    assert(suggest("Evening dress") == "Clothing");
    assert(suggest("Boots black") == "Shoes");
    assert(suggest("Pearl earrings") == "Jewelry");
    assert(folderEligible("Luna Hair"));
    assert(folderEligible("chair"));
    for (auto pair : std::map<std::string,std::string>{{"chair","Furniture"},{"Coffee table","Furniture"},{"curtains","Home & decor"},{"skybox","Buildings"},{"tree","Landscaping"},{"motorcycle","Vehicles"},{"puppy","Pets"},{"pizza","Food & drinks"},{"teleporter","Tools & gadgets"},{"pose","Poses"},{"unpacker","Boxes & unpackers"}}) assert(suggest(pair.first)==pair.second);
    assert(!folderEligible("unpacker"));
    assert(objectCategory("Thing 104", "Unknown collection")=="Random objects");
    assert(objectCategory("Variant 2", "Luna hair")=="Hair");
    assert(objectCategory("Demo", "Luna hair")=="Demos");
    assert(objectCategory("HUD", "Luna hair")=="HUDs");
    assert(folderCategory("Luna hair", {{"HUDs",1}})=="Hair");
    assert(folderCategory("Pack 2026", {{"Shoes",2},{"HUDs",1},{"Documents",1}})=="Shoes");
    assert(folderCategory("Pack 2026", {{"Shoes",2},{"Furniture",1}})=="Mixed folders");
    assert(folderCategory("Empty", {})=="Other");
    assert(folderCategory("Docs", {{"Documents",4}})=="Documents");
    for(auto pair:std::map<std::string,std::string>{{"trophy",""},{"dogwood",""},{"carpet",""},{"headphones",""}}) assert(suggest(pair.first)==pair.second);
    std::cout << "Category and folder exclusion regression cases passed.\n";
}
