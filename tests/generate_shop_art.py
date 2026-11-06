from pathlib import Path
import math,json,random
import cairosvg
from PIL import Image,ImageDraw
r=Path(__file__).resolve().parents[1];out=r/'source/indra/newview/skins/default/textures/aurexa/decorations'
def path(d,fill='none',stroke='none',w=1,extra=''):return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" {extra}/>'
def circle(x,y,r,c,extra=''):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {extra}/>'
def rect(x,y,w,h,c,rx=0,extra=''):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c}" {extra}/>'
def star(x,y,z,c,a=1):return path(f'M{x} {y-z} Q{x+1} {y-1} {x+z} {y} Q{x+1} {y+1} {x} {y+z} Q{x-1} {y+1} {x-z} {y} Q{x-1} {y-1} {x} {y-z} Z',c,extra=f'opacity="{a}"')
def petal(x,y,s,c,rot):return f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'+path('M0 0 C-12 -8 -15 -22 -4 -25 L0 -21 L4 -25 C15 -22 12 -8 0 0',c)+'</g>'
def flower(x,y,s):return ''.join(petal(x,y,s,'#ffc8df',i*72) for i in range(5))+circle(x,y,2*s,'#fff1c5')
def render(stem,kind,f):
 W=768 if kind=='banner' else 256;t=2*math.pi*f/12;b=kind=='border';s=[]
 a,z,c={'gothic_eclipse':('#100e21','#372039','#f2daee'),'sakura_starlight':('#171b53','#674784','#e7c2ff'),'lofi_afterhours':('#342523','#795241','#f6d2a1')}[stem]
 s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="256" viewBox="0 0 {W} 256"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{z}"/></linearGradient><linearGradient id="rim"><stop stop-color="{c}"/><stop offset=".5" stop-color="#82707a"/><stop offset="1" stop-color="{c}"/></linearGradient></defs>')
 if not b:s.append(rect(0,0,W,256,'url(#bg)',18))
 else:
  s.append(rect(7,7,242,242,'none',36,f'stroke="{a}" stroke-width="13"'))
  s.append(rect(8,8,240,240,'none',36,'stroke="url(#rim)" stroke-width="3"'))
  s.append(rect(15,15,226,226,'none',29,f'stroke="{c}" stroke-opacity=".5" stroke-width="1"'))
 if stem=='gothic_eclipse':
  if not b:
   for x in range(20,760,96):
    s.append(path(f'M{x} 256 V116 Q{x} 70 {x+42} 32 Q{x+84} 70 {x+84} 116 V256','none','#a07e9b',1,'opacity=".28"'))
    s.append(path(f'M{x+10} 256 V120 Q{x+10} 80 {x+42} 48 Q{x+74} 80 {x+74} 120 V256','none','#a07e9b',.6,'opacity=".25"'))
  mx,my=(128,22) if b else (384,94)
  s.append(circle(mx,my,18 if b else 48,'#d8c9e2'));s.append(circle(mx+8,my-5,16 if b else 43,a))
  for side in [0,1]:
   x=8 if side==0 else W-8
   s.append(path(f'M{x} 240 C{x+35} 200 {x-22} 150 {x+6} 110 C{x+26} 70 {x-5} 42 {x+18} 12','none','url(#rim)',3))
   for y in [40,75,118,161,202]:
    d=1 if side==0 else -1;s.append(path(f'M{x} {y} l{d*20} -13 l{-d*9} 17 l{d*16} 12 l{-d*25} -7 Z','#bfa7bd'))
  for i in range(3 if b else 5):
   x=(36+i*91) if b else (120+i*122);y=(235 if b else 170)+3*math.sin(t+i)
   s.append(path(f'M{x} {y} q-10 -20 -23 -12 q7 5 6 11 q8 -4 17 7 q9 -11 17 -7 q-1 -6 6 -11 q-13 -8 -23 12 Z','#17101f',c,.6))
 elif stem=='sakura_starlight':
  if not b:
   for j in range(3):s.append(path(f'M0 {150+j*25} Q200 {40+j*24} 390 {140+j*15} T768 {105+j*28}','none','#ecabf3',1,'opacity=".25"'))
   s.append(circle(570,72,35,'#f3d3f0'));s.append(circle(580,63,32,'#675084'))
  for x,y,scale in ([(20,32,.8),(230,222,.8),(228,32,.55),(30,230,.5)] if b else [(50,45,1.3),(98,70,.9),(700,205,1.1),(738,150,.7),(173,211,.6)]):s.append(flower(x,y,scale))
  for i in range(9):
   x=(22 if i%2 else W-22) if b else 80+i*78;y=44+i*20 if b else 115+math.sin(i*2)*75
   s.append(petal(x+3*math.sin(t+i),y+2*math.cos(t+i),.2,'#f9c7e7',i*41+7*math.sin(t)))
 else:
  if not b:
   s.append(rect(375,18,355,196,'#302c42',12));s.append(circle(655,58,21,'#e6bf87'))
   for i in range(10):
    x=385+i*33;h=20+(i*23)%65;s.append(rect(x,188-h,30,h,'#1e2432'))
    for yy in range(192-h,183,13):s.append(rect(x+6,yy,4,6,'#c7996c',1))
   s.append(path('M552 18 V214 M375 116 H730','none','#9a7153',5))
   for i in range(24):
    x=388+(i*53)%327;y=27+(i*37)%165;s.append(path(f'M{x} {y+3*math.sin(t+i)} l-3 13','none','#acc1cc',1,'opacity=".28"'))
   s.append(rect(0,214,W,42,'#38251e'))
  x,y=(195,219) if b else (145,162);scale=.48 if b else 1.25;s.append(f'<g transform="translate({x} {y}) scale({scale})">')
  s.append(circle(-63,4,34,'#181b24'));s.append(circle(-63,4,23,'none','stroke="#5c5154" stroke-width="1"'));s.append(circle(-63,4,10,'#b2766a'))
  s.append(path('M-28 -10 H25 V20 Q25 37 0 37 Q-28 37 -28 20 Z','#e6c3a1','#f7dec0',2));s.append(path('M25 -3 C55 -7 55 26 25 23','none','#e6c3a1',7));s.append(path('M-38 40 Q0 52 40 40','none','#b38b70',5))
  for i in range(3):
   xx=-18+i*14;v=4*math.sin(t+i);s.append(path(f'M{xx} -20 C{xx-12+v} -35 {xx+12+v} -45 {xx} -62','none','#f7dbc0',2,'opacity=".6"'))
  s.append('</g>')
  if b:s.append(path('M24 15 H85 M15 25 V85','none','#c49c77',3))
 rng=random.Random(48)
 for i in range(18 if not b else 10):
  x=rng.randrange(25,W-25);y=rng.randrange(25,230)
  if b:x=14 if i%2 else 242
  s.append(star(x,y,2+rng.random()*3,c,.35+.6*(.5+.5*math.sin(t+i))))
 return ''.join(s)+'</svg>'
entries=json.loads((r/'Decoration-Shop/catalog.json').read_text())
entries=[e for e in entries if not e['id'].startswith(('gothic_eclipse_','sakura_starlight_','lofi_afterhours_'))]
for e in entries:e['theme']='cute';e['description']=e['description'].replace('Buy at an Aelo in-world vendor.','Buy in the shop near its vendor.')
sets=[('gothic_eclipse','Gothic Eclipse','gothic','Silver cathedral tracery, a crescent moon and drifting bats.'),('sakura_starlight','Sakura Starlight','anime','Original anime-inspired sakura petals and twinkling celestial stars.'),('lofi_afterhours','Lofi Afterhours','lofi','Warm coffee steam, vinyl and a rainy midnight city.')];xml=[]
for stem,name,theme,desc in sets:
 for kind in ['banner','border']:
  item=stem+'_'+kind;entries.append(dict(id=item,name=name+' '+kind.title(),kind=kind,price=150 if kind=='banner' else 100,description=desc+' Animated; supports Reduce motion. Aelo viewers only.',collection=stem,theme=theme))
  for f in range(12):
   cairosvg.svg2png(bytestring=render(stem,kind,f).encode(),write_to=str(out/f'{item}_{f}.png'))
   xml.append(f'  <texture name="AurexaDecor_{item}_{f}" file_name="aurexa/decorations/{item}_{f}.png" preload="false" />')
  (r/'Decoration-Shop'/f'{item}.svg').write_text(render(stem,kind,0))
(r/'Decoration-Shop/catalog.json').write_text(json.dumps(entries,indent=2)+'\n')
p=r/'source/indra/newview/skins/default/textures/textures.xml';p.write_text(__import__('re').sub(r'  <texture name="AurexaDecor_(?:gothic_eclipse|sakura_starlight|lofi_afterhours)_[^\n]+\n', '', p.read_text()).replace('</textures>','\n'.join(xml)+'\n</textures>'))
im=Image.new('RGB',(1050,900),'#17171d');d=ImageDraw.Draw(im)
for i,(stem,name,_,_) in enumerate(sets):
 y=20+i*295;d.text((20,y),name,fill='white')
 for kind,x in [('banner',20),('border',788)]:
  img=Image.open(out/f'{stem}_{kind}_0.png').convert('RGBA');im.paste(img,(x,y+25),img)
im.save(r/'SHOP_COLLECTIONS_0_62.png');print('Restored six decorations, 72 frames and catalog.')
