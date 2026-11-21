"""Actual compact overhead/frame policies. No viewer build or launch."""
from pathlib import Path
import unittest
from test_contact_ui_083 import compile_run

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


def fixture():
    shop=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
    start=shop.index('std::array<S32,4> AurexaShop::nameTagInsets(')
    padding=shop[start:shop.index('bool AurexaShop::nameTagEquipped(',start)]
    return r'''
#include "llaelodecorationgeometry.h"
#include "llaurexaoverhead.h"
#include <cassert>
#include <string>
#include <string_view>
#include <cmath>
using S32=int;
struct LLUUID {bool null=false;bool isNull()const{return null;}};
struct LLRect {int mLeft,mTop,mRight,mBottom;};
template<class T>T llmax(T a,T b){return std::max(a,b);}
std::string selectedTag;bool decorations=true;
struct Value {std::string asString()const{return selectedTag;}};
struct Profile {Value operator[](const char*)const{return {};}};
Profile profileItems(const LLUUID&){return {};}
namespace AeloDecorationArt {
bool known(std::string_view id){return AeloDecorationData::find(id)!=nullptr;}
LLRect readingRect(std::string_view id,LLRect r){
 const auto box=AeloDecorationGeometry::reading(*AeloDecorationData::find(id),{r.mLeft,r.mTop,r.mRight,r.mBottom});
 return {box.left,box.top,box.right,box.bottom};
}
}
namespace AurexaShop {
bool nameTagsEnabled(){return decorations;}
std::array<S32,4> nameTagInsets(const LLUUID&);
}
'''+padding


class NameTagFit(unittest.TestCase):
    def test_all_authored_tags_keep_text_portrait_and_badges_inside_their_frame(self):
        compile_run(fixture()+r'''
int main(){using namespace AurexaChat;int checked=0;
 for(const auto& art:AeloDecorationData::entries){
  if(std::string_view(art.kind)!="nametag")continue;++checked;selectedTag=art.id;
  const auto padding=AurexaShop::nameTagInsets({});
  for(float textWidth:{8.f,54.f,144.f,298.f})for(float textHeight:{14.f,28.f,46.f,70.f})for(bool portrait:{false,true}){
   const float width=textWidth+(portrait?float(namePortraitAdvance):0.f);
   const float height=std::max(textHeight,portrait?float(namePortraitPixels+2*namePortraitBorder):0.f);
   const auto layout=overheadLayout(width,height,210.f,44.f,18.f,padding);
   assert(layout.name_width<=std::max(80.f,width+48.f));
   assert(layout.name_height<=height+48.f);
   assert(layout.speech_bottom-7.f>layout.name_height);
   const auto content=nameTagContent(-layout.name_width*.5f,0.f,layout.name_width,layout.name_height,padding,portrait);
   const float textLeft=content.text_center-textWidth*.5f,textRight=content.text_center+textWidth*.5f;
   assert(textLeft>=content.left&&textRight<=content.right);
   assert(content.top-content.bottom>=textHeight);
   if(portrait){
    assert(content.portrait_left-namePortraitBorder>=content.left);
    assert(content.portrait_left+namePortraitPixels+namePortraitBorder+namePortraitGap<=textLeft+.001f);
    assert(content.portrait_bottom-namePortraitBorder>=content.bottom);
    assert(content.portrait_bottom+namePortraitPixels+namePortraitBorder<=content.top);
   }
   const auto reading=AeloDecorationGeometry::reading(art,{0,int(std::ceil(layout.name_height)),int(std::ceil(layout.name_width)),0});
   assert(padding[0]>=reading.left+2);
   assert(padding[1]>=int(std::ceil(layout.name_height))-reading.top+2);
  }
 }
 assert(checked==33);
 // The screenshot's Moonveil tag: three rows and a portrait must not become
 // the old 110px-tall card (46px text + 48px decoration + 16px base padding).
 selectedTag="moonveil_nametag";
 const auto compact=overheadLayout(144.f+namePortraitAdvance,46.f,0.f,0.f,18.f,AurexaShop::nameTagInsets({}));
 assert(compact.name_height<=84.f&&compact.name_width<=240.f);
}
''',standard='c++20')

    def test_nameplate_bezels_do_not_repeat_mirror_or_cover_the_reading_well(self):
        compile_run(fixture()+r'''
int main(){using namespace AeloDecorationGeometry;
 for(const auto& art:AeloDecorationData::entries){
  if(std::string_view(art.kind)!="nametag")continue;selectedTag=art.id;
  const auto padding=AurexaShop::nameTagInsets({});
  for(const auto size:{std::array{80,54},std::array{230,72},std::array{384,104}}){
   Rect outer{0,size[1],size[0],0};int count=0;
   const Rect text{padding[0],outer.top-padding[1],outer.right-padding[2],padding[3]};
   compose(art,outer,true,true,[&](Rect r,float u0,float v0,float u1,float v1){
    ++count;assert(r.width()>0&&r.height()>0);
    assert(u0>=0.f&&u1<=1.f&&u1>=u0&&v0>=0.f&&v1<=1.f&&v1>=v0);
    assert(r.left>=outer.left&&r.right<=outer.right&&r.bottom>=outer.bottom&&r.top<=outer.top);
    assert(!(r.left<text.right&&r.right>text.left&&r.bottom<text.top&&r.top>text.bottom));
   });assert(count>0&&count<=16);
  }
 }
}
''',standard='c++20')

    def test_plain_disabled_and_unloaded_tags_keep_stable_padding(self):
        compile_run(fixture()+r'''
int main(){
 const std::array<int,4> plain{12,8,12,8};
 for(const auto* id:{"","unknown_creator_tag"}){selectedTag=id;assert(AurexaShop::nameTagInsets({})==plain);}
 selectedTag="moonveil_nametag";const auto equipped=AurexaShop::nameTagInsets({});
 assert(equipped!=plain);assert(AurexaShop::nameTagInsets({true})==plain);
 decorations=false;assert(AurexaShop::nameTagInsets({})==plain);decorations=true;
 assert(AurexaShop::nameTagInsets({})==equipped);
 // No texture-load state is consulted: the layout remains stable during decode.
 const auto normal=AurexaChat::overheadLayout(130.f,20.f,0.f,0.f,18.f);
 assert(normal.name_width==154.f&&normal.name_height==36.f);
}
''',standard='c++20')

    def test_native_sizing_text_and_portrait_use_the_shared_layout(self):
        hud=(NV/'llhudnametag.cpp').read_text(encoding='utf-8')
        shop=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
        size=hud[hud.index('void LLHUDNameTag::updateSize()'):hud.index('void LLHUDNameTag::updateAll()')]
        self.assertNotIn('name_height+=48.f',size)
        self.assertNotIn('name_width+=48.f',size)
        self.assertIn('F32(gap),name_padding',size)
        self.assertIn('namePortraitAdvance',size)
        self.assertIn('name_content.text_center-line_width*.5f',hud)
        portrait=shop[shop.index('bool AurexaShop::drawNameTag('):shop.index('return native||image.notNull();')]
        self.assertIn('AurexaChat::nameTagContent(',portrait)
        self.assertIn('namePortraitPixels',portrait)
        optical=(NV/'llaelodecorationart.cpp').read_text(encoding='utf-8')
        self.assertIn('kind=="nametag"?512:128',optical)


if __name__=='__main__':unittest.main()
