"""Exercise the real font emitter on dark/light surfaces; no viewer build/run."""
import ast
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT = Path(__file__).resolve().parents[1]


def glyph_fixture():
    fixture = ast.parse((ROOT/'tests/test_glyph_ink_076.py').read_text(encoding='utf-8'))
    stubs = next(ast.literal_eval(n.value) for n in fixture.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'stubs' for t in n.targets))
    header = (ROOT/'source/indra/llrender/llaurexatextfx.h').as_posix()
    stubs = stubs.replace('#include "llaurexatextfx.h"', '#include "'+header+'"')
    source = (ROOT/'source/indra/llrender/llfontgl.cpp').read_text(encoding='utf-8')
    methods = source[source.index('void LLFontGL::renderTriangle('):]
    # The pinned native triangle method keeps an unused legacy slant arg.
    return stubs+methods.replace('F32 slant_amt)', 'F32 /*slant_amt*/)')


class ChatEffectParity(unittest.TestCase):
    def test_non_effect_glyphs_keep_native_color_alpha_and_shadow_behavior(self):
        policy(glyph_fixture()+r'''
int main(){
 using namespace AurexaTextFX;
 LLFontGL font;
 std::array<LLVector4a,(MaxQuadsPerGlyph+5)*6> vertices{};
 std::array<LLVector2,(MaxQuadsPerGlyph+5)*6> uvs;
 std::array<LLColor4U,(MaxQuadsPerGlyph+5)*6> ink{};
 for(bool equipped:{false,true})for(int shadow:{0,1,2})for(int bold:{0,1}){
  Settings recipe;recipe.kind=equipped?Kind::Water:Kind::None;recipe.motion=true;
  Scope effect(recipe);GlyphScope nativeGlyph(false);int count=0;
  const LLColor4U color(LLColor4(.1f,.3f,.6f,.5f));
  font.drawGlyph(count,vertices.data(),uvs.data(),ink.data(),LLRectf(0,16,12,0),
    LLRectf(.2f,.4f,.3f,.2f),color,U8(bold),LLFontGL::ShadowType(shadow),1.f);
  assert(count==(bold?2:shadow==LLFontGL::DROP_SHADOW_SOFT?6:shadow==LLFontGL::DROP_SHADOW?2:1));
  for(int c=0;c<4;++c)assert(ink[(count-1)*6].mV[c]==color.mV[c]);
  if(shadow&&!bold)assert(ink[0].mV[0]==0&&ink[0].mV[1]==0&&ink[0].mV[2]==0);
 }
}
''')

    def test_actual_emitter_keeps_clean_edges_and_identical_geometry_on_both_surfaces(self):
        policy(glyph_fixture()+r'''
int main(){
 using namespace AurexaTextFX;
 LLFontGL font;
 std::array<LLVector4a,(MaxQuadsPerGlyph+5)*6> darkVertices{},lightVertices{};
 std::array<LLVector2,(MaxQuadsPerGlyph+5)*6> uvs;
 std::array<LLColor4U,(MaxQuadsPerGlyph+5)*6> darkInk,lightInk;
 for(int effect=1;effect<=int(Kind::KittyHotline);++effect)
 for(bool moving:{false,true})for(bool bold:{false,true})for(float alpha:{0.f,.5f,1.f}){
  Settings base;base.kind=Kind(effect);base.time=1.7f;base.motion=moving;base.strength=.9f;
  auto dark=glyphSettings(chatSettings(base,true),'a',16.f);
  auto light=glyphSettings(chatSettings(base,false),'a',16.f);
  assert(dark.dark&&!light.dark&&dark.phase==light.phase&&dark.time==light.time);
  int darkCount=0,lightCount=0;
  {
   Scope scope(dark);GlyphScope glyphs(true);
   font.drawGlyph(darkCount,darkVertices.data(),uvs.data(),darkInk.data(),LLRectf(0,16,12,0),
    LLRectf(.2f,.4f,.3f,.2f),LLColor4U(LLColor4(.9f,.9f,.9f,alpha)),bold?1:0,LLFontGL::NO_SHADOW,1.f);
  }
  {
   Scope scope(light);GlyphScope glyphs(true);
   font.drawGlyph(lightCount,lightVertices.data(),uvs.data(),lightInk.data(),LLRectf(0,16,12,0),
    LLRectf(.2f,.4f,.3f,.2f),LLColor4U(LLColor4(.9f,.9f,.9f,alpha)),bold?1:0,LLFontGL::DROP_SHADOW_SOFT,1.f);
  }
  const int expected=(moving?Columns*Rows:1)*(bold?2:1);
  assert(lightCount==expected&&darkCount==expected&&lightCount<=MaxQuadsPerGlyph);
  for(int n=0;n<expected*6;++n){
   assert(darkVertices[n].x==lightVertices[n].x&&darkVertices[n].y==lightVertices[n].y);
   assert(lightInk[n].mV[3]==darkInk[n].mV[3]);
  }
  assert(!active());
 }
}
''', standard='c++17')

    def test_actual_emitted_frames_animate_fill_without_moving_letters_and_pause_cleanly(self):
        policy(glyph_fixture()+r'''
int main(){
 using namespace AurexaTextFX;
 LLFontGL font;
 std::array<LLVector4a,(MaxQuadsPerGlyph+5)*6> vertices{},firstVertices{};
 std::array<LLVector2,(MaxQuadsPerGlyph+5)*6> uv;
 std::array<LLColor4U,(MaxQuadsPerGlyph+5)*6> colors{},firstColors{};
 for(int k=1;k<=int(Kind::KittyHotline);++k)for(bool dark:{false,true})for(bool moving:{false,true}){
  Settings recipe;recipe.kind=Kind(k);recipe.motion=moving;recipe.strength=.9f;
  int colorChange=0;float travel=0.f;
  for(int frame=0;frame<61;++frame){
   recipe.time=float(frame)*.1f;auto cfg=glyphSettings(chatSettings(recipe,dark),'A',16.f);
   Scope scope(cfg);GlyphScope useInk(true);int count=0;
   font.drawGlyph(count,vertices.data(),uv.data(),colors.data(),LLRectf(0,16,12,0),
    LLRectf(.2f,.4f,.3f,.2f),LLColor4U(LLColor4(.9f,.9f,.9f,.5f)),0,LLFontGL::NO_SHADOW,1.f);
   assert(count<=MaxQuadsPerGlyph+5);
   if(frame==0){firstVertices=vertices;firstColors=colors;continue;}
   for(int n=0;n<count*6;++n){
    for(int c=0;c<3;++c)colorChange=std::max(colorChange,std::abs(int(colors[n].mV[c])-int(firstColors[n].mV[c])));
    travel=std::max(travel,std::abs(vertices[n].y-firstVertices[n].y));
    assert(vertices[n].x>=-2.f&&vertices[n].x<=14.f&&vertices[n].y>=-2.f&&vertices[n].y<=18.f);
    assert(colors[n].mV[3]==128);
   }
  }
  assert(travel==0.f);
  if(moving)assert(colorChange>=20);
  else assert(colorChange==0);
 }
}
''', standard='c++17')

    def test_animation_switch_defaults_on_and_is_independent_of_theme_art(self):
        import xml.etree.ElementTree as ET
        settings = ET.parse(ROOT/'source/indra/newview/app_settings/settings.xml').getroot().find('map')
        mapping = dict(zip((e.text for e in list(settings)[::2]), list(settings)[1::2]))
        values = list(mapping['AeloChatTextAnimation'])
        self.assertEqual(dict(zip((e.text for e in values[::2]), values[1::2]))['Value'].text, '1')
        panel = ET.parse(ROOT/'source/indra/newview/skins/default/xui/en/panel_aelo_preferences_chat_media.xml').getroot()
        control = panel.find(".//check_box[@control_name='AeloChatTextAnimation']")
        self.assertIsNotNone(control)
        self.assertLessEqual(int(control.get('top'))+int(control.get('height')), int(panel.get('height')))
        source = (ROOT/'source/indra/newview/llaurexashop.cpp').read_text(encoding='utf-8')
        recipe = source[source.index('AurexaTextFX::Settings makeInk('):source.index('AurexaTextFX::Settings ownInk(')]
        self.assertIn('AeloChatTextAnimation', recipe)
        self.assertNotIn('AurexaPremiumMotion', recipe)
        self.assertIn('!reduce && !AeloAppearance::tokens.reduceMotion', recipe)

    def test_retained_ui_keeps_repainting_only_while_visible_text_animates(self):
        header = (ROOT/'source/indra/llrender/llaurexatextfx.h').as_posix()
        policy('#include "'+header+'"\n'+r'''
#include <cassert>
int main(){
 using namespace AurexaTextFX;
 assert(!consumeUIAnimation());
 Settings ink;ink.kind=Kind::Moonveil;ink.motion=true;
 {
  Scope recipe(ink);GlyphScope enabled(true);
  for(int frame=0;frame<100;++frame){markUIAnimation();assert(consumeUIAnimation());assert(!consumeUIAnimation());}
  {GlyphScope selection(false);markUIAnimation();assert(!consumeUIAnimation());}
 }
 ink.motion=false;
 {Scope reduced(ink);GlyphScope enabled(true);markUIAnimation();assert(!consumeUIAnimation());}
 markUIAnimation();assert(!consumeUIAnimation());
}
''')
        native = (ROOT/'source/indra/newview/llviewerdisplay.cpp').read_text(encoding='utf-8')
        self.assertIn('LLView::sIsRectDirty || animatedText', native)
        self.assertIn('sDirtyRect=gViewerWindow->getWindowRectScaled()', native)

    def test_all_seventeen_accents_remain_bounded_around_stationary_glyphs(self):
        header = (ROOT/'source/indra/llrender/llaurexatextfx.h').as_posix()
        policy('#include "'+header+'"\n'+r'''
#include <cassert>
int main(){using namespace AurexaTextFX;
 for(int k=1;k<=int(Kind::KittyHotline);++k){
  Settings s;s.kind=Kind(k);s.motion=true;s.strength=.9f;
  bool outside=false,animated=false;AuraMesh previous;
  for(int frame=0;frame<40;++frame){
   s.time=float(frame)*.17f;AuraMesh mesh;
   for(int i=0;i<600;++i)appendAura(mesh,s,0,16,12,0,.5f,i);
   assert(mesh.count<=MaxAuraVertices&&mesh.particles<=MaxAuraParticles);
   if(frame) animated|=mesh.count!=previous.count;
   for(int i=0;i<mesh.count;++i){
    const auto& v=mesh.vertices[i];
    assert(std::isfinite(v.x)&&std::isfinite(v.y)&&v.x>=-6&&v.x<=18&&v.y>=-6&&v.y<=22);
    assert(v.alpha>=0&&v.alpha<=.5f);outside|=v.y<0||v.y>16;
    if(frame&&i<previous.count){const auto& p=previous.vertices[i];animated|=v.x!=p.x||v.y!=p.y||v.alpha!=p.alpha||v.rgb!=p.rgb;}
   }
   previous=mesh;
  }
  assert(outside&&animated);
  for(int mode=0;mode<4;++mode){
   AuraMesh mesh;auto cfg=s;float alpha=.5f;
   if(mode==0)cfg.motion=false;
   if(mode==1)cfg.strength=0;
   if(mode==2)cfg.kind=Kind::None;
   if(mode==3)alpha=0;
   appendAura(mesh,cfg,0,16,12,0,alpha,0);assert(mesh.count==0);
  }
 }
}
''')

    def test_composer_history_and_speech_use_the_same_equipped_recipe(self):
        shop = (ROOT/'source/indra/newview/llaurexashop.cpp').read_text(encoding='utf-8')
        recipe = shop[shop.index('AurexaTextFX::Settings makeInk('):shop.index('void updatePresence()')]
        self.assertIn('AurexaTextFX::chatSettings(', recipe)
        self.assertIn('return makeInk(localInk,dark);', recipe)
        self.assertIn('return preview?ownInk(dark)', shop)
        history = (ROOT/'source/indra/newview/llchathistory.cpp').read_text(encoding='utf-8')
        speech = (ROOT/'source/indra/newview/llhudnametag.cpp').read_text(encoding='utf-8')
        self.assertIn('AurexaShop::chatGlyphEffect(mSender,', history)
        self.assertIn('AurexaShop::chatGlyphEffect(decorated_speech?', speech)
        nearby = (ROOT/'source/indra/newview/llfloaterimnearbychat.cpp').read_text(encoding='utf-8')
        avatar = (ROOT/'source/indra/newview/llvoavatar.cpp').read_text(encoding='utf-8')
        self.assertIn('conversationFont = AurexaChat::font();', nearby)
        self.assertIn('mNameText->setFont(AurexaChat::font());', avatar)


if __name__ == '__main__':
    unittest.main()
