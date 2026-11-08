"""Reproducible native theme assets and previews. Requires g++, Pillow, CairoSVG.
The C++ theme code supplies every shape, surface and motion path. Sample labels
and glyphs are illustrative; previews are not in-world screenshots.
"""
from pathlib import Path
import subprocess,tempfile,shutil,json,base64,io,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont

R=Path(__file__).resolve().parents[1];T=R/'source/indra/newview/skins/default/textures';OUT=R/'Premium-Previews'
STYLES={
'crimson_court':('Crimson Court','Velvet facets • gilded rails • candlelight sweep'),
'gothic_eclipse':('Gothic Eclipse','Cathedral shoulders • shield docks • lunar drift'),
'lofi_afterhours':('Lofi Afterhours','Notebook panels • vinyl dials • living equalizer'),
'sakura_daydream':('Sakura Daydream','Petal corners • asymmetric paper • falling blossoms'),
'velvet_senpai':('Velvet Senpai','Romance capsules • ribbon details • floating hearts'),
'static_hearts':('Static Hearts','Slanted zine panels • cut marks • travelling static'),
'seaside_reverie':('Seaside Reverie','Sea-glass curves • open spacing • flowing wavelets'),
'mecha_pulse':('Mecha Pulse','Titanium cockpit • energy rails • signal runners'),
'macos':('macOS Glass','Luminous ice glass • floating shelf • crisp controls')}
STUB=r'''
#pragma once
#include <string>
#include <cmath>
#include <algorithm>
#include <memory>
#include <iostream>
using F32=float;using S32=int;
template<class T>T llmin(T a,T b){return std::min(a,b);}template<class T>T llmax(T a,T b){return std::max(a,b);}template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}inline int ll_round(float f){return int(std::round(f));}
struct LLRect{int mLeft,mTop,mRight,mBottom;LLRect(int a=0,int b=0,int c=0,int d=0):mLeft(a),mTop(b),mRight(c),mBottom(d){}int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}void stretch(int d){mLeft-=d;mRight+=d;mBottom-=d;mTop+=d;}};
struct LLColor4{float mV[4];LLColor4(float r=1,float g=1,float b=1,float a=1):mV{r,g,b,a}{}LLColor4 operator%(float f)const{return {mV[0],mV[1],mV[2],mV[3]*f};}static const LLColor4 white;};inline const LLColor4 LLColor4::white{};
inline void color(const LLColor4& c){for(auto v:c.mV)std::cout<<v<<" ";}
inline void gl_rect_2d(const LLRect&r,const LLColor4&c,bool fill=true){std::cout<<(fill?"R ":"B ");color(c);std::cout<<r.mLeft<<" "<<r.mTop<<" "<<r.mRight<<" "<<r.mBottom<<"\n";}
inline void gl_line_2d(int a,int b,int c,int d,const LLColor4&v){std::cout<<"L ";color(v);std::cout<<a<<" "<<b<<" "<<c<<" "<<d<<"\n";}
inline void gl_triangle_2d(int a,int b,int c,int d,int e,int f,const LLColor4&v,bool){std::cout<<"P ";color(v);std::cout<<a<<" "<<b<<" "<<c<<" "<<d<<" "<<e<<" "<<f<<"\n";}
struct LLRectf{float mLeft,mTop,mRight,mBottom;LLRectf(float a=0,float b=1,float c=1,float d=0):mLeft(a),mTop(b),mRight(c),mBottom(d){}};
struct LLUIImage{LLUIImage* getImage(){return this;}LLRectf clip;const LLRectf& getClipRegion()const{return clip;}void setClipRegion(const LLRectf& r){clip=r;}std::string name;explicit LLUIImage(const std::string& n):name(n){}void draw(const LLRect&r,const LLColor4&c){std::cout<<"I ";color(c);std::cout<<r.mLeft<<" "<<r.mTop<<" "<<r.mRight<<" "<<r.mBottom<<" "<<name<<" "<<clip.mLeft<<" "<<clip.mTop<<" "<<clip.mRight<<" "<<clip.mBottom<<"\n";}};using LLUIImagePtr=std::shared_ptr<LLUIImage>;
inline void gl_draw_scaled_image(S32 x,S32 y,S32 w,S32 h,LLUIImage* image,const LLColor4& color,const LLRectf& uv){
 auto old=image->clip;image->clip=uv;image->draw(LLRect(x,y+h,x+w,y),color);image->clip=old;
}
struct LLUI{static LLUIImagePtr getUIImage(const std::string& n){return std::make_shared<LLUIImage>(n);}};
'''
MAIN=r'''
#include "llaurexapremium.h"
int main(int argc,char**argv){if(argc<4)return 1;std::string s=argv[1],mode=argv[2];float t=std::stof(argv[3]);bool motion=argc<5;using namespace AurexaPremium;
 if(mode!="scene"){
  LLRect b(0,128,128,0);
  if(mode=="Surface"||mode=="PanelCard"||mode=="Chat69") {b.stretch(-2);silhouette(s,b,surface(s,mode!="Surface"),true);silhouette(s,b,accent(s)%.35f,false);}
  else if(mode=="DockOutline"||mode=="FocusOutline"){b.stretch(-2);silhouette(s,b,accent(s),false);}
  else buttonSurface(s,b,1,mode=="Selected",false,mode=="Hover"?1.f:0.f,mode=="DockTile");
  return 0;
 }
 panel(s,LLRect(12,394,628,12),1);frame(s,LLRect(12,394,628,12),t,motion,1,false,false);
 panel(s,LLRect(28,318,188,90),1,true);panel(s,LLRect(202,318,612,90),1,true);
 for(int i=0;i<3;++i){LLRect b(42,278-i*51,174,240-i*51);buttonSurface(s,b,1,i==0,false,0);buttonAccent(s,b,t,motion,1);}
 for(int i=0;i<3;++i){LLRect b(222+i*122,300,334+i*122,270);buttonSurface(s,b,1,i==1,false,0);buttonAccent(s,b,t,motion,1);}
 bubble(s,LLRect(224,245,582,193),t,true,motion,.65f);bubble(s,LLRect(252,181,592,131),t,false,motion,.65f);
 AurexaAtelier::draw(s,"Cradle",LLRect(120,84,526,18),1.f);
 for(int i=0;i<7;++i){const int rise=AurexaAtelier::dockRise(s,i,7,46);LLRect b(136+i*54,72+rise,182+i*54,26+rise);buttonSurface(s,b,1,i==2,false,0,true);dockAccent(s,b,t,motion,i==2,1);}
}
'''
entries={e.get('name'):e for e in ET.parse(T/'textures.xml').getroot()}
def svg_record(records,W,H):
 v=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'];polys=[];last=None;cache={};defs=[]
 def flush():
  nonlocal polys,last
  if polys:v.append(f'<path d="{" ".join(polys)}" fill="{last[0]}" opacity="{last[1]}"/>');polys=[]
 for rec in records.splitlines():
  f=rec.split();kind=f[0];c=list(map(float,f[1:5]));x,y,z,w=map(float,f[5:9]);y=H-y;w=H-w;alpha=max(0,min(1,c[3]));rgb='rgb('+','.join(str(round(max(0,min(1,q))*255)) for q in c[:3])+')'
  if kind=='P':
   if last!=(rgb,alpha):flush();last=(rgb,alpha)
   q=float(f[9]);a=H-float(f[10]);polys.append(f'M{x} {y} L{z} {w} L{q} {a} Z');continue
  flush()
  if kind=='L':v.append(f'<path d="M{x} {y} L{z} {w}" fill="none" stroke="{rgb}" opacity="{alpha}" stroke-width="1"/>')
  elif kind in ('R','B'):v.append(f'<rect x="{x}" y="{y}" width="{max(0,z-x)}" height="{max(0,w-y)}" fill="{rgb if kind=="R" else "none"}" stroke="{rgb if kind=="B" else "none"}" opacity="{alpha}"/>')
  elif kind=='I':
   e=entries[f[9]];path=T/e.get('file_name')
   if path not in cache:
    key='asset'+str(len(cache));im=Image.open(path);cache[path]=(key,im.width,im.height);b64=base64.b64encode(path.read_bytes()).decode();defs.append(f'<image id="{key}" width="{im.width}" height="{im.height}" xlink:href="data:image/png;base64,{b64}"/>')
   key,iw,ih=cache[path];u,vt,ur,vb=map(float,f[10:14]) if len(f)>=14 else (0,1,1,0)
   v.append(f'<svg x="{x}" y="{y}" width="{z-x}" height="{w-y}" viewBox="{u*iw} {(1-vt)*ih} {(ur-u)*iw} {(vt-vb)*ih}" preserveAspectRatio="none" overflow="hidden" opacity="{alpha}"><use xlink:href="#{key}"/></svg>')
 flush();return v[0]+'<defs>'+''.join(defs)+'</defs>'+''.join(v[1:])+'</svg>'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,bold=False):return ImageFont.truetype(BOLD if bold else FONT,n)
def label(im,style):
 d=ImageDraw.Draw(im);ink='#20232d' if style in ['sakura_daydream','seaside_reverie','macos'] else '#f8f4fc';muted='#595466' if style in ['sakura_daydream','seaside_reverie','macos'] else '#c2b7c9'
 def txt(x,y,text,n=13,b=False,color=ink):d.text((x,y),text,font=font(n,b),fill=color)
 txt(28,30,STYLES[style][0],18,True);txt(28,58,STYLES[style][1],11,color=muted);txt(42,108,'WORKSPACE',11,True,color=muted)
 for i,text in enumerate(['Conversations','Inventory','Aelo Studio']):txt(51,143+i*51,text,12,color='#151b24' if style=='lofi_afterhours' else ink)
 for i,text in enumerate(['Nearby','Friends','Groups']):txt(236+i*122,119,text,12,color='#151b24' if style=='lofi_afterhours' else ink)
 txt(238,174,'Keno',11,True);txt(238,194,'This theme has its own personality.',12);txt(266,238,'Aelo',11,True);txt(266,258,'Clean controls. Room to breathe.',12)
 for i in range(7):
  x=149+i*54;y=353-round((15 if style=="gothic_eclipse" else 11 if style=="crimson_court" else 7 if style=="sakura_daydream" else 0)*(2*i/6-1)**2)
  if style=='lofi_afterhours':ink='#151b24'
  if i==0:d.rounded_rectangle((x,y,x+19,y+14),radius=3,outline=ink,width=1);d.line((x+5,y+14,x+3,y+18,x+10,y+14),fill=ink)
  elif i==1:d.rectangle((x,y+3,x+19,y+17),outline=ink);d.line((x,y+3,x,y,x+8,y,x+11,y+3),fill=ink)
  elif i==2:d.ellipse((x+6,y,x+13,y+7),outline=ink);d.arc((x+1,y+8,x+18,y+24),180,360,fill=ink)
  elif i==3:d.polygon([(x+10,y),(x+20,y+10),(x+10,y+20),(x,y+10)],outline=ink)
  elif i==4:
   for a,b in [(0,5),(9,11),(18,2)]:d.line((x+a,y,x+a,y+19),fill=ink);d.rectangle((x+a-2,y+b,x+a+2,y+b+3),fill=ink)
  elif i==5:d.ellipse((x+2,y+2,x+16,y+16),outline=ink);d.line((x+15,y+15,x+21,y+21),fill=ink)
  else:d.rectangle((x,y+2,x+20,y+17),outline=ink);d.ellipse((x+6,y+5,x+14,y+13),outline=ink)
 return im

def build(tmp):
 p=Path(tmp);(p/'stub.h').write_text(STUB)
 for n in ['llui.h','lluiimage.h','llrender2dutils.h']:(p/n).write_text('#include "stub.h"\n')
 shutil.copyfile(R/'source/indra/llui/llaelomoonveil.h',p/'llaelomoonveil.h');shutil.copyfile(R/'source/indra/llui/llaurexarpstyle.h',p/'llaurexarpstyle.h');shutil.copyfile(R/'source/indra/llui/llaelocoastal.h',p/'llaelocoastal.h');shutil.copyfile(R/'source/indra/llui/llaurexamacos.h',p/'llaurexamacos.h');shutil.copyfile(R/'source/indra/llui/llaurexapremium.h',p/'llaurexapremium.h');shutil.copyfile(R/'source/indra/llui/llaurexaatelier.h',p/'llaurexaatelier.h');(p/'main.cpp').write_text(MAIN)
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+tmp,str(p/'main.cpp'),'-o',str(p/'render')],check=True);return p/'render'
def render(exe,style,mode,t=0,motion=True):
 W,H=(640,410) if mode=='scene' else (128,128)
 rec=subprocess.check_output([str(exe),style,mode,str(t)]+([] if motion else ['still'])).decode()
 raw=svg_record(rec,W,H);return Image.open(io.BytesIO(__import__("cairosvg").svg2png(bytestring=raw.encode(),scale=3))).convert('RGBA').resize((W,H),Image.Resampling.LANCZOS)
def run():
 OUT.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as tmp:
  exe=build(tmp);cards=[]
  for style in STYLES:
   folder=T/'aurexa/premium'/style
   for part in ['Surface','PanelCard','Control','Hover','Selected','DockTile','DockOutline','FocusOutline','Chat69']:
    image_id=('AurexaChat69_'+style) if part=='Chat69' else ('AurexaPremium_'+style+'_'+('Card' if part=='PanelCard' else part))
    render(exe,style,part).save(T/entries[image_id].get('file_name'))
   for part,mode in [('Surface','Surface'),('Card','PanelCard')]:render(exe,style,mode).save(T/'aurexa/login70'/f'{style}_{part}.png')
   frames=[]
   for i in range(16):
    im=render(exe,style,'scene',i/4);bg=Image.new('RGBA',im.size,'#0b1018');bg.alpha_composite(im);frames.append(label(bg.convert('RGB'),style))
   frames[0].save(OUT/f'{style}.png');frames[0].save(OUT/f'{style}.gif',save_all=True,append_images=frames[1:],duration=250,loop=0);cards.append(frames[0]);print('Rendered',style,flush=True)
   # Dedicated wide thumbnails: readable title plus true control/dock samples.
   for index,frame in enumerate(frames[:12]):
    thumb=Image.new('RGB',(512,160),frame.getpixel((20,90)));d=ImageDraw.Draw(thumb)
    ink='#20232d' if style in ['sakura_daydream','seaside_reverie','macos'] else '#f8f4fc'
    d.text((18,10),STYLES[style][0],font=font(19,True),fill=ink)
    thumb.paste(frame.crop((214,105,585,145)),(12,44))
    thumb.paste(frame.crop((130,332,516,390)),(12,94))
    thumb.save(folder/f'theme_{index}.png')
    if index==0:
     thumb.save(R/'Decoration-Shop/previews'/f'{style}_theme.png')
     thumb.resize((488,148),Image.Resampling.LANCZOS).save(T/'aurexa/login70'/f'{style}_Studio.png')
  sheet=Image.new('RGB',(1304,1756),'#0b1018');d=ImageDraw.Draw(sheet);d.text((20,16),'AELO / PREMIUM IDENTITIES',font=font(23,True),fill='white');d.text((20,48),'Native drawing-code previews / example labels / not in-world screenshots',font=font(13),fill='#9daabd')
  for i,im in enumerate(cards):sheet.paste(im,(8+(i%2)*648,78+(i//2)*418))
  sheet.save(OUT/'Aurexa_Premium_073_Overview.png')
  html='<!doctype html><meta charset="utf-8"><title>Aelo premium identities</title><style>body{background:#0b1018;color:#edf1f7;font:16px system-ui;max-width:1340px;margin:32px auto;padding:0 16px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}img{width:100%}p{color:#b4c0d0}</style><h1>Aelo premium identities</h1><p>Rendered from the native C++ drawing routines. Component previews, not in-world screenshots. Example labels and toolbar glyphs are illustrative.</p><main>'
  for style,v in STYLES.items():html+=f'<article><h2>{v[0]}</h2><picture><source media="(prefers-reduced-motion: reduce)" srcset="{style}.png"><img src="{style}.gif" alt="{v[1]}"></picture><p>{v[1]}</p></article>'
  (OUT/'index.html').write_text(html+'</main>')
if __name__=='__main__':run()
