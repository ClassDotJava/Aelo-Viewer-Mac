/** Original procedural artwork: separately drawn frame, badge, icon, fill and gloss. */
#include "llviewerprecompiledheaders.h"
#include "llaurexarphudrenderer.h"
#include "llaurexarphudpolicy.h"
#include "llaurexathemepalette.h"
#include "llrender2dutils.h"
#include "llfontgl.h"
namespace {
void quad(F32 l,F32 b,F32 r,F32 t,const LLColor4& c){gl_rect_2d(ll_round(l),ll_round(t),ll_round(r),ll_round(b),c);}
void icon(const std::string& name,F32 x,F32 y,const LLColor4& c){
 gGL.color4fv(c.mV);
 if(name=="heart"){gl_circle_2d(x-5,y+4,7,18,true);gl_circle_2d(x+5,y+4,7,18,true);gl_triangle_2d(ll_round(x-12),ll_round(y+3),ll_round(x+12),ll_round(y+3),ll_round(x),ll_round(y-13),c,true);}
 else if(name=="food"){gl_circle_2d(x,y,10,20,true);gl_line_2d(ll_round(x),ll_round(y+9),ll_round(x+4),ll_round(y+16),c);gl_triangle_2d(ll_round(x+3),ll_round(y+13),ll_round(x+11),ll_round(y+15),ll_round(x+6),ll_round(y+8),c,true);}
 else if(name=="drop"){gl_circle_2d(x,y-4,9,20,true);gl_triangle_2d(ll_round(x-8),ll_round(y),ll_round(x+8),ll_round(y),ll_round(x),ll_round(y+15),c,true);}
 else if(name=="bolt"){gl_triangle_2d(ll_round(x+4),ll_round(y+15),ll_round(x-9),ll_round(y-2),ll_round(x+4),ll_round(y-2),c,true);gl_triangle_2d(ll_round(x-4),ll_round(y-15),ll_round(x+9),ll_round(y+2),ll_round(x-4),ll_round(y+2),c,true);}
 else{quad(x-11,y-1,x+11,y+12,c);gl_triangle_2d(ll_round(x-11),ll_round(y),ll_round(x+11),ll_round(y),ll_round(x),ll_round(y-14),c,true);}
}
}
void AurexaRPHUDRenderer::draw(const AurexaRPStats::Values& shown,const AurexaRPStats::Values& raw,const std::array<F64,4>& flash,F64 now,F64 warning,F64 critical,const Options& o){
 const auto& p=AurexaThemePalette::current();const auto frame=o.frame=="auto"?p.frameStyle:o.frame,fill=o.fill=="auto"?p.fillStyle:o.fill;
 auto* font=LLFontGL::getFont(LLFontDescriptor(p.font,"Small",LLFontGL::NORMAL));if(!font)font=LLFontGL::getFontSansSerif();
 static const char* labels[]={"Health","Food","Hygiene","Sanity"};
 gGL.pushMatrix();gGL.scalef(o.scale,o.scale,1.f);gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
 for(int i=0;i<4;++i){
  const int columns=o.horizontal?std::clamp(o.columns,1,4):1,rows=(4+columns-1)/columns;
  const F32 x=12.f+F32(i%columns)*(o.compact?56.f:272.f);
  const F32 y=24.f+F32(rows-1-i/columns)*(o.compact?56.f:72.f);
  const F32 shake=!o.reduced&&raw[i]<=critical?1.5f*std::sin(F32(now)*13.f):0.f;
  const F32 alpha=o.opacity*F32(AurexaRPHUDPolicy::pulse(raw[i],warning,now,o.reduced));
  gGL.pushMatrix();gGL.translatef(x+shake,y,0);
  if(!o.compact){
   // Frame layer with separate inner bed and bevel, independent of the fill.
   quad(25,-3,268,55,p.frame%alpha);quad(28,0,265,52,p.surface%alpha);
   quad(30,48,263,51,p.accent%(alpha*.7f));quad(30,2,263,5,LLColor4(0,0,0,alpha*.35f));
   if(frame=="organic")for(int n=0;n<4;++n)gl_line_2d(35,8+n*11,258,10+n*11,p.accent%(alpha*.13f));
   const F32 end=48.f+206.f*F32(AurexaRPHUDPolicy::fraction(shown[i]));
   quad(46,10,256,31,LLColor4(0,0,0,alpha*.5f));
   if(fill=="segmented"||frame=="block"){
    const int blocks=AurexaRPHUDPolicy::segments(shown[i]);for(int n=0;n<12;++n)quad(48+n*17.1f,12,62+n*17.1f,29,(n<blocks?p.fills[i]:p.frame)%alpha);
   }else if(fill=="angled"){
    const F32 tip=llmin(8.f,llmax(0.f,end-48.f));quad(48,12,end-tip,29,p.fills[i]%alpha);gl_triangle_2d(ll_round(end-tip),12,ll_round(end),29,ll_round(end-tip),29,p.fills[i]%alpha,true);
   }else quad(48,12,end,29,p.fills[i]%alpha);
   // Gloss and bounded idle shimmer are individual layers.
   if(end>48)quad(48,23,end,29,LLColor4(1,1,1,alpha*p.gloss*.46f));
   if(!o.reduced&&end>48){const F32 sx=48+F32(std::fmod(now*.12+i*.2,1.))*206;quad(sx,12,llmin(end,sx+6),29,LLColor4(1,1,1,sx<end?alpha*.12f:0.f));}
   font->renderUTF8(std::string(labels[i])+llformat("  %.0f",shown[i]),0,48,40,p.text%alpha,LLFontGL::LEFT,LLFontGL::BASELINE,LLFontGL::NORMAL,LLFontGL::NO_SHADOW);
  }
  // Badge, icon and optional ornament layers are never baked into a flat bar.
  gGL.color4fv((p.frame%alpha).mV);gl_circle_2d(22,25,25,frame=="block"?8:32,true);
  gGL.color4fv((p.accent%alpha).mV);gl_circle_2d(22,25,22,frame=="block"?8:32,true);
  gGL.color4fv((p.surface%alpha).mV);gl_circle_2d(22,25,19,frame=="block"?8:32,true);
  icon(o.icons[i],22,25,p.fills[i]%alpha);
  if(frame=="organic"){gl_triangle_2d(0,42,8,58,15,44,p.accent%alpha,true);gl_triangle_2d(31,5,46,-2,40,15,p.accent%alpha,true);}
  if(!o.reduced&&now-std::abs(flash[i])<.45){const F32 a=alpha*F32(1.-(now-std::abs(flash[i]))/.45)*.5f;gGL.color4fv((flash[i]<0?LLColor4(1,.2f,.2f,a):LLColor4(.35f,1,.55f,a)).mV);gl_circle_2d(22,25,23,32,true);}
  if(raw[i]<=critical)font->renderUTF8("!",0,40,43,p.text%alpha,LLFontGL::LEFT,LLFontGL::BASELINE,LLFontGL::BOLD,LLFontGL::NO_SHADOW);
  gGL.popMatrix();
 }
 gGL.popMatrix();
}
