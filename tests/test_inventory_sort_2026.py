"""Inventory sorter rules on real-looking Second Life delivery names. Never builds a viewer."""
import unittest
from test_contact_ui_083 import compile_run


class InventorySort(unittest.TestCase):
    def test_names_and_contents_pick_the_right_folder(self):
        compile_run(r'''
#include "llaeloinventorysortpolicy.h"
#include <cassert>
#include <cstring>
using namespace AeloInventorySort;
Counts kind(int clothing,int bodypart,int object,int animation=0,int notecard=0,int landmark=0,int texture=0,int gesture=0){
 Counts c;c.clothing=clothing;c.bodypart=bodypart;c.object=object;c.animation=animation;c.notecard=notecard;c.landmark=landmark;c.texture=texture;c.gesture=gesture;return c;}
int main(){
 // Words in the name come first.
 assert(classify("[ROSEVIL] Kayla Dress - Maitreya, Legacy, Reborn",kind(0,0,12,0,1))==Bucket::Clothing);
 assert(classify("Fameshed DEMO Lina Heels",kind(0,0,4))==Bucket::Demos);
 assert(classify("Lina Heels (Maitreya)",kind(0,0,6,0,1))==Bucket::Shoes);
 assert(classify("doux - Nikki hairstyle",kind(0,0,8))==Bucket::Hair);
 assert(classify("LeLUTKA Head EvoX Avalon 3.1",kind(0,2,3,0,2))==Bucket::Avatar);
 assert(classify("Maitreya Lara Body 5.3",kind(0,1,4,0,1))==Bucket::Avatar);
 assert(classify("Glam Affair Skin - Aria",kind(0,3,0,0,1))==Bucket::Avatar);
 assert(classify("[Kunglers] Sasha Necklace",kind(0,0,2))==Bucket::Accessories);
 assert(classify("Tableau Vivant - Bento poses pack",kind(0,0,1,20))==Bucket::Animations);
 assert(classify("Apple Fall Living Room Sofa",kind(0,0,3))==Bucket::Home);
 // A box to unpack: a box-like name holding just the box.
 assert(classify("[ROSEVIL] Kayla Dress (unpack me)",kind(0,0,1))==Bucket::Boxes);
 assert(classify("Delivery box",kind(0,0,1))==Bucket::Boxes);
 // The same word in a big folder is a product, not a box.
 assert(classify("Collector box set",kind(0,0,20))!=Bucket::Boxes);
 // Otherwise the most common kind inside.
 assert(classify("Things from the mall",kind(0,0,0,0,0,6))==Bucket::Landmarks);
 assert(classify("snapshots",kind(0,0,0,0,0,0,9))==Bucket::Pictures);
 assert(classify("Read me first",kind(0,0,0,0,1))==Bucket::Notes);
 assert(classify("Waves",kind(0,0,0,0,0,0,0,3))==Bucket::Gestures);
 assert(classify("Untitled",kind(4,0,0))==Bucket::Clothing);
 assert(classify("Mystery object",kind(0,0,1))==Bucket::Other);
 assert(classify("",Counts{})==Bucket::Other);
 // Every bucket has a folder name.
 for(int i=0;i<bucketCount;++i)assert(std::strlen(folderName(Bucket(i)))>0);
 // Whole words only: "top" in "Laptop" is not clothing.
 assert(classify("Laptop",kind(0,0,1))==Bucket::Other);
}
''')

    def test_shoes_hair_outfits_and_your_rules(self):
        compile_run(r'''
#include "llaeloinventorysortpolicy.h"
#include <cassert>
#include <string>
#include <vector>
using namespace AeloInventorySort;
Counts objects(int n){Counts c;c.object=n;return c;}
int main(){
 // Shoes by their many names.
 for(const char* n:{"Mila Mules","Rhea Wedges - Maitreya","Kiki Platforms","Nora Slingbacks","Mary-Janes (Legacy)","Flip-Flops summer",
   "Ava Booties","Zoe Kicks","Peeptoe pumps","Tara Espadrilles","Lux footwear"})
  assert(classify(n,objects(6))==Bucket::Shoes);
 // Store names alone.
 assert(decide("[Phedora] Luna",objects(5)).bucket==Bucket::Shoes);
 assert(decide("Stealthic - Moonlight",objects(8)).bucket==Bucket::Hair);
 assert(decide("DOUX - Nikki",objects(8)).bucket==Bucket::Hair);
 assert(decide("Sintiklia - Mia",objects(8)).sure);
 // An unlabelled folder: the items inside decide, and they beat the store guess.
 assert(decide("[Rosevil] Kayla",objects(6),{"Kayla Dress - Maitreya","Kayla Dress - Legacy","Kayla Dress - Reborn","Kayla HUD"}).bucket==Bucket::Clothing);
 assert(decide("Nikki",objects(4),{"Nikki hair - black","Nikki hair - brown","Nikki HUD"}).bucket==Bucket::Hair);
 assert(decide("Belle",objects(3),{"Belle heels - Maitreya","Belle heels - Legacy","Belle color HUD"}).bucket==Bucket::Shoes);
 assert(decide("Trip",objects(4),{"Trip top","Trip skirt","Trip boots","Trip necklace"}).bucket==Bucket::Clothing);
 // Mixed with no clear winner and no other clue: not sure.
 const Decision mixed=decide("Gift pack",objects(4),{"Thing top","Thing boots","Thing hair","Thing rug"});
 assert(!mixed.sure&&mixed.bucket==Bucket::Other);
 assert(!decide("Mystery object",objects(1)).sure);
 assert(decide("Lina Heels",objects(4)).sure);
 // Your rules: whole words for plain words, anywhere for tags.
 assert(ruleMatches("doux, stealthic","DOUX - Nikki hairstyle"));
 assert(!ruleMatches("doux","Douxie bag"));
 assert(ruleMatches("[AV]","[AV] Kayla top"));
 assert(ruleMatches("[av]","Kayla [AV]-top"));
 assert(ruleMatches("little bones","Little-Bones :: Sasha"));
 assert(!ruleMatches("  ,  ","anything"));
 assert(!ruleMatches("","anything"));
 const std::vector<Rule> rules{{"doux, stealthic","Hair"},{"[AV]","Avatar stuff"},{"skip",""}};
 assert(firstRule(rules,"Stealthic - Moonlight")->folder=="Hair");
 assert(firstRule(rules,"[AV] Kayla")->folder=="Avatar stuff");
 assert(firstRule(rules,"skip me")==nullptr);
 assert(firstRule(rules,"Blueberry dress")==nullptr);
}
''')


if __name__ == '__main__':
    unittest.main()
