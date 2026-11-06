"""Original vector ornaments rendered to bounded native UI texture frames."""
from pathlib import Path
import math,json,random,re
import cairosvg
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'source/indra/newview/skins/default/textures/aurexa/decorations'
SETS=[
('velvet_cathedral','Velvet Cathedral','gothic','#100d1b','#51233e','#e9bfd1','Rose windows, silver arches and falling rose petals.'),
('lunar_moth','Lunar Moth','gothic','#0b1524','#283c5c','#c7e5ef','Moonlit moth wings, orbiting stars and fine silver chains.'),
('crimson_reverie','Crimson Reverie','gothic','#180d14','#611d35','#eab0ae','Ruby roses, thorn scrollwork and drifting crimson embers.'),
('sakura_shrine','Sakura Shrine','anime','#211834','#784357','#ffccdf','A twilight torii shrine, layered mountains and sakura petals.'),
('kitsune_twilight','Kitsune Twilight','anime','#171932','#4b3366','#ffce8f','An original fox mask, gold talismans and softly dancing spirit flames.'),
('wisteria_dream','Wisteria Dream','anime','#181930','#454878','#e4c8ff','Cascading wisteria, delicate butterflies and violet starlight.'),
('rainy_day_records','Rainy Day Records','lofi','#1c292c','#3d6465','#f1cfaa','Rainy city windows, vinyl grooves and warm coffee steam.'),
('midnight_matcha','Midnight Matcha','lofi','#202d27','#536346','#e7ddb3','Matcha ceramics, bamboo leaves and floating lantern lights.')]
OLD=[('gothic_eclipse','Gothic Eclipse','gothic','#100e21','#372039','#f2daee','Cathedral shadows, thorns and crescent-moon glimmers.'),('sakura_starlight','Sakura Starlight','anime','#171b53','#674784','#e7c2ff','Sakura petals and softly twinkling celestial stars.'),('lofi_afterhours','Lofi Afterhours','lofi','#342523','#795241','#f6d2a1','Warm café tones, coffee steam and a quiet midnight city.')]
def P(d,fill='none',stroke='none',w=1,ext=''):return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" {ext}/>'
def C(x,y,r,c,ext=''):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {ext}/>'
def Q(x,y,w,h,c,rx=0,ext=''):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c}" {ext}/>'
def G(s,x,y,scale=1,rotate=0):return f'<g transform="translate({x} {y}) rotate({rotate}) scale({scale})">{s}</g>'
def star(x,y,s,c,a=1):return P(f'M{x} {y-s} Q{x+1} {y-1} {x+s} {y} Q{x+1} {y+1} {x} {y+s} Q{x-1} {y+1} {x-s} {y} Q{x-1} {y-1} {x} {y-s} Z',c,ext=f'opacity="{a}"')
def blossom(c='#ffbdd6'):
 return ''.join(G(P('M0 0 C-10 -6 -16 -20 -4 -23 L0 -19 L4 -23 C16 -20 10 -6 0 0',c),0,0,1,i*72) for i in range(5))+C(0,0,3,'#ffe5ac')
def rose(c):
 s=C(0,0,22,c)
 for i in range(5):s+=G(P('M-17 8 C-28 -10 -8 -29 9 -18 C-1 -17 -8 -8 -5 4 C-4 11 3 16 12 12','none','#46182c',2),0,0,1,i*72)
 return s+C(0,0,4,'#6e2347')
def moon(c,b):return C(0,0,30,c)+C(11,-7,26,b)
def moth(c,t):
 wing=P('M0 0 C-35 -43 -67 -33 -58 -8 Q-62 4 -49 11 C-56 35 -14 34 0 0',c,'#8fadc7',1)
 vein=P('M-5 0 L-45 -18 M-5 1 L-43 9 M-4 3 L-28 24','none','#314660',1)
 one=wing+vein+C(-37,-8,7,'#344967')+C(-37,-8,3,'#d7d4ac')
 return G(one,0,0,1,-3*math.sin(t))+f'<g transform="scale(-1 1)">{G(one,0,0,1,-3*math.sin(t))}</g>'+P('M0 -13 Q-5 0 0 26 Q5 0 0 -13', '#f1dfc9')+P('M-1 -12 Q-8 -23 -14 -21 M1 -12 Q8 -23 14 -21','none',c,1)
def fox(c):
 return P('M-33 25 L-42 -40 Q-17 -29 -12 -14 Q0 -19 12 -14 Q17 -29 42 -40 L33 25 Q0 56 -33 25 Z','#f5ebdd',c,1.5)+P('M-28 12 Q-19 0 -7 9 M7 9 Q19 0 28 12','none','#7e304a',4)+P('M-33 -21 L-24 -8 L-34 -4 M33 -21 L24 -8 L34 -4','none','#ac465e',3)+P('M-5 20 L0 25 L5 20 Z','#342038')+P('M-8 34 Q0 39 8 34','none','#a54a5f',2)
def cup(c,t,matcha=False):
 s=P('M-34 -5 H29 V17 Q25 43 -2 43 Q-30 40 -34 17 Z',c,'#f7e7c9',2)+P('M30 1 C58 -5 58 30 29 26','none',c,7)+P('M-45 45 Q0 59 46 45','none',c,4)
 s+=f'<ellipse cx="-2" cy="-5" rx="31" ry="8" fill="'+('#92aa68' if matcha else '#503932')+'"/>'
 for i in range(3):
  x=-20+i*17;v=math.sin(t+i)*5;s+=P(f'M{x} -20 C{x-10+v} -35 {x+12+v} -45 {x} -65','none',c,2,'opacity=".6"')
 return s
def motif(stem,c,b,t):
 if stem=='velvet_cathedral':
  s=C(0,0,42,'#33223b',f'stroke="{c}" stroke-width="2"')
  for i in range(12):s+=G(P('M0 -4 Q-12 -22 0 -37 Q12 -22 0 -4 Z','#935072',c,.6),0,0,1,i*30)
  return s+C(0,0,10,c)+C(0,0,5,'#502e4c')
 if stem=='lunar_moth':return moth(c,t)
 if stem=='crimson_reverie':return rose('#bb4969')
 if stem in ['sakura_shrine','sakura_starlight']:return blossom()
 if stem=='kitsune_twilight':return fox(c)
 if stem=='wisteria_dream':return G(moth(c,t),0,0,.62)
 if stem=='gothic_eclipse':return moon(c,b)
 if stem in ['rainy_day_records','lofi_afterhours']:
  vinyl=C(-58,2,39,'#171b26')
  for radius in [16,22,28,34]:vinyl+=C(-58,2,radius,'none','stroke="#657078" stroke-width=".7"')
  vinyl+=C(-58,2,10,'#b5877d')+C(-58,2,2,'#e9d6ae')
  return vinyl+cup(c,t)
 return cup(c,t,stem=='midnight_matcha')
def render(info,kind,f):
 stem,name,theme,a,b,c,desc=info;t=2*math.pi*f/12
 wide=kind=='banner';border=kind in ['border','frame'];W=768 if wide else 512;H=256 if wide else (704 if kind in ['card','frame'] else 512)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="metal"><stop stop-color="{c}"/><stop offset=".4" stop-color="{b}"/><stop offset=".7" stop-color="{c}"/><stop offset="1" stop-color="#fff4db"/></linearGradient><radialGradient id="halo"><stop stop-color="{c}" stop-opacity=".24"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient></defs>']
 if not border:
  s+=[Q(0,0,W,H,'url(#bg)',22),C(W*.7,H*.3,150,'url(#halo)')]
  # Quiet fine-line pattern across the card; natural theme colors cover text fields.
  if kind=='card':
   for j in range(12):s.append(P(f'M0 {j*70} Q200 {j*70-100} {W} {j*70+70}','none',c,.6,'opacity=".12"'))
 else:
  s+=[Q(9,9,W-18,H-18,'none',38,f'stroke="{a}" stroke-width="15"'),Q(10,10,W-20,H-20,'none',37,'stroke="url(#metal)" stroke-width="4"'),Q(20,20,W-40,H-40,'none',28,f'stroke="{c}" stroke-opacity=".55" stroke-width="1"')]
 # Composition-specific imagery, distinct silhouettes in each collection.
 if not border:
  if stem in ['velvet_cathedral','gothic_eclipse']:
   for x in range(12,W,88):
    s.append(P(f'M{x} {H} V94 Q{x} 53 {x+40} 20 Q{x+80} 53 {x+80} 94 V{H}','none',c,1,'opacity=".25"'))
    s.append(P(f'M{x+40} 95 V{H}','none',c,.7,'opacity=".15"'))
  if stem in ['sakura_shrine','kitsune_twilight']:
   for j in range(3):s.append(P(f'M0 {H-20-j*14} Q100 {H-110+j*12} 240 {H-40} T{W} {H-70+j*20} V{H} H0 Z',a,ext=f'opacity="{.3+j*.15}"'))
   if wide:
    s.append(G(P('M-65 -50 Q0 -35 65 -50 M-57 -35 H57 M-38 -35 L-43 65 M38 -35 L43 65 M-48 -8 H48','none','#dc8c83',8),W*.7,H*.57))
  if stem in ['rainy_day_records','lofi_afterhours']:
   x=W*.48;y=H*.10;ww=W*.46;hh=H*.73
   s.append(Q(x,y,ww,hh,'#172d36',9,f'stroke="{c}" stroke-opacity=".3" stroke-width="2"'))
   s.append(C(x+ww*.7,y+35,19,'#eac897'))
   for i in range(9):
    xx=x+8+i*ww/9;h=18+(i*19)%45;s.append(Q(xx,y+hh-h,ww/9-4,h,'#15212a'))
    for yy in range(int(y+hh-h+7),int(y+hh-5),12):s.append(Q(xx+5,yy,4,5,'#cbab80'))
   for i in range(19):
    xx=x+12+(i*41)%(int(ww)-24);yy=y+10+(i*31)%(int(hh)-24);s.append(P(f'M{xx} {yy+3*math.sin(t+i)} l-4 14','none','#b5d5d9',1,'opacity=".3"'))
   s.append(P(f'M{x+ww/2} {y} V{y+hh} M{x} {y+hh*.6} H{x+ww}','none','#997e68',3))
  if stem=='lunar_moth':
   for rad in [42,62,82]:s.append(C(W*.72,H*.35,rad,'none',f'stroke="{c}" stroke-width=".8" opacity=".35"'))
   s.append(G(moon(c,b),W*.72,H*.35,.75))
  if stem=='crimson_reverie':
   for i in range(6):s.append(G(rose('#9d3c60'),i*W/5,H-15,1.1+i%2*.3,i*20))
  if stem=='midnight_matcha':
   for i in range(5):
    x=W*.58+i*25;s.append(P(f'M{x} {H} Q{x+25} 90 {x+5} 0','none','#95aa78',3,'opacity=".45"'))
    for y in [35,90,140,190]:s.append(G(P('M0 0 Q-36 -28 -48 -10 Q-19 5 0 0 M0 0 Q30 -34 45 -28 Q28 1 0 0','#91a46e'),x,y,.7))
 if stem=='wisteria_dream':
  for i in range(12 if wide else 7):
   x=20+i*(W-40)/(11 if wide else 6);length=45+(i*37)%80
   s.append(P(f'M{x} 0 Q{x-14} {length/2} {x} {length}','none','#8b9e9a',1))
   for j in range(int(length/9)):
    yy=10+j*9;dx=(-1 if j%2 else 1)*7
    s.append(G(P('M0 0 C-10 -8 -13 13 0 18 C13 13 10 -8 0 0','#bca0eb'),x+dx+2*math.sin(t+i),yy,.38))
 # Border decorations stay in margin; large focal ornament only on banners.
 if border:
  radius=24 if kind=='border' else 18
  for x,y,rot in [(25,25,-20),(W-25,25,20),(25,H-25,160),(W-25,H-25,200)]:
   s.append(G(motif(stem,c,a,t),x,y,radius/45,rot))
  if stem in ['velvet_cathedral','crimson_reverie','gothic_eclipse']:
   for side in [14,W-14]:
    s.append(P(f'M{side} 65 Q{side+14} {H/2} {side} {H-65}','none',c,1.4))
    for y in range(90,H-70,65):s.append(G(P('M0 0 L12 -8 L4 6 L-8 14 Z',c),side,y,.65))
  if stem=='lunar_moth':
   for y in range(70,H-70,22):
    for x in [13,W-13]:s.append(C(x,y,3,'none',f'stroke="{c}" stroke-width="1"'))
 else:
  if wide:s.append(G(motif(stem,c,b,t),W*.25,H*.48,1.45 if stem not in ['rainy_day_records','midnight_matcha'] else 1.0))
  else:
   s.append(G(motif(stem,c,b,t),W-50,90,.7))
   s.append(G(motif(stem,c,b,t),45,H-70,.6))
 # Delicate moving particles. No random time flicker; loop uses periodic offsets.
 rng=random.Random(sum(map(ord,stem)))
 for i in range(18 if wide else 20):
  x=rng.uniform(22,W-22);y=rng.uniform(20,H-20)
  if border:x=13 if i%2 else W-13
  x+=2*math.sin(t+i);y+=3*math.cos(t+i)
  alpha=.25+.55*(.5+.5*math.sin(t+i*.9))
  if 'sakura' in stem and not border:s.append(G(P('M0 0 C-7 -5 -9 6 0 11 C9 6 7 -5 0 0','#ffbdd6',ext=f'opacity="{alpha}"'),x,y,.5,i*24+8*math.sin(t)))
  elif stem=='kitsune_twilight' and not border:s.append(G(P('M0 -12 Q14 4 0 14 Q-14 4 0 -12','#f7c778',ext=f'opacity="{alpha}"'),x,y,.4))
  else:s.append(star(x,y,rng.uniform(2,4),c,alpha))
 s.append('</svg>');return ''.join(s)
entries=json.loads((R/'Decoration-Shop/catalog.json').read_text());xml=[]
newstems={x[0] for x in SETS};oldstems={x[0] for x in OLD}
entries=[i for i in entries if i['collection'] not in newstems and not (i['collection'] in oldstems and i['kind'] in ['card','frame'])]
for info in SETS+OLD:
 stem,name,theme,a,b,c,desc=info
 for kind in (['banner','border','card','frame'] if info in SETS else ['card','frame']):
  label={'banner':'Banner','border':'Avatar Border','card':'Card Background','frame':'Card Frame'}[kind]
  ident=stem+'_'+kind
  entries.append(dict(id=ident,name=name+' '+label,kind=kind,price={'banner':150,'border':100,'card':200,'frame':125}[kind],description=desc+' '+('Subtle animated wash behind your profile; adapts to your UI theme.' if kind=='card' else 'Animated outer profile frame; keeps text and buttons clear.' if kind=='frame' else 'Looping original artwork. Supports Reduce motion.'),collection=stem,theme=theme))
  for f in range(12):
   svg=render(info,kind,f);dest=O/f'{ident}_{f}.png'
   # Native display-sized textures; no preloading of the full catalog.
   scale=1 if kind=='banner' else .5
   cairosvg.svg2png(bytestring=svg.encode(),write_to=str(dest),scale=scale)
   xml.append(f'  <texture name="AurexaDecor_{ident}_{f}" file_name="aurexa/decorations/{ident}_{f}.png" preload="false" />')
(R/'Decoration-Shop/catalog.json').write_text(json.dumps(entries,indent=2)+'\n')
p=R/'source/indra/newview/skins/default/textures/textures.xml';p.write_text(re.sub(r'  <texture name="AurexaDecor_(?:'+ '|'.join(x[0] for x in SETS) +r')_[^\n]+\n|  <texture name="AurexaDecor_(?:'+ '|'.join(x[0] for x in OLD) +r')_(?:card|frame)_[^\n]+\n','',p.read_text()).replace('</textures>','\n'.join(xml)+'\n</textures>'))
# Actual asset preview sheet, including composed cards with safe text surfaces.
W,H=1600,1200;sheet=Image.new('RGB',(W,H),'#11131c');d=ImageDraw.Draw(sheet)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fnt=ImageFont.truetype(font,19);small=ImageFont.truetype(font,12)
for i,info in enumerate(SETS):
 stem,name,theme,a,b,c,desc=info;x=18+(i%4)*400;y=14+(i//4)*590
 d.text((x,y),name,font=fnt,fill=c);d.text((x,y+28),theme.upper(),font=small,fill='#adaebe')
 banner=Image.open(O/f'{stem}_banner_0.png').convert('RGBA').resize((366,122));sheet.paste(banner,(x,y+54),banner)
 base='#f3edde' if theme=='lofi' else '#252634';fg='#302e29' if theme=='lofi' else '#f0edf5'
 card=Image.new('RGBA',(256,352),base);bg=Image.open(O/f'{stem}_card_0.png').convert('RGBA');bg.putalpha(bg.getchannel('A').point(lambda v:round(v*.24)));card.alpha_composite(bg)
 cd=ImageDraw.Draw(card);cd.rounded_rectangle((16,16,240,85),12,fill=b);thumb=Image.open(O/f'{stem}_banner_0.png').convert('RGBA').resize((224,75));card.alpha_composite(thumb,(16,16))
 cd.rounded_rectangle((20,72,78,130),10,fill=a);cd.ellipse((39,83,60,104),fill=c);cd.rounded_rectangle((31,106,68,127),12,fill=c)
 border=Image.open(O/f'{stem}_border_0.png').convert('RGBA').resize((64,64));card.alpha_composite(border,(17,69))
 cd.text((22,145),'Your profile',font=fnt,fill=fg);cd.text((22,173),'Your story. Your style.',font=small,fill=fg)
 for yy,label in [(205,'ABOUT ME'),(267,'GROUPS & COMMUNITIES')]:
  cd.rounded_rectangle((18,yy,238,yy+49),8,fill=base);cd.text((29,yy+10),label,font=small,fill=fg);cd.line((29,yy+32,186,yy+32),fill=c,width=2)
 frame=Image.open(O/f'{stem}_frame_0.png').convert('RGBA');card.alpha_composite(frame)
 sheet.paste(card,(x+54,y+194),card)
 d.text((x,y+558),'Banner  /  Avatar border  /  Card + frame',font=small,fill='#adaebe')
sheet.save(R/'PROFILE_COLLECTIONS_0_63.png')
# An animation preview of all eight cards' actual rim and banner assets.
frames=[]
for f in range(12):
 frame=Image.new('RGB',(1024,512),'#181923')
 for i,info in enumerate(SETS):
  stem=info[0];x=(i%4)*256;y=(i//4)*256
  banner=Image.open(O/f'{stem}_banner_{f}.png').convert('RGBA').resize((244,82));frame.paste(banner,(x+6,y+10),banner)
  border=Image.open(O/f'{stem}_border_{f}.png').convert('RGBA').resize((140,140));frame.paste(border,(x+58,y+101),border)
 frames.append(frame)
frames[0].save(R/'PROFILE_COLLECTIONS_0_63.gif',save_all=True,append_images=frames[1:],duration=125,loop=0)
print('38 new items / 456 frames; total catalog',len(entries),flush=True)
