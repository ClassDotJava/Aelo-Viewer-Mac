from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math,hashlib,re
r=Path(__file__).resolve().parents[1];d=r/'source/indra/newview/skins/default/textures/aurexa/decorations';cat=json.loads((r/'Decoration-Shop/catalog.json').read_text());cat=[i for i in cat if i['kind']!='nametag'];bases=[i for i in cat if i['kind']=='banner'];xml=[]
for item in bases:
 stem=item['id'][:-7];ident=stem+'_nametag';title=item['name'].removesuffix(' Banner')
 cat.append(dict(id=ident,name=title+' Name Tag',kind='nametag',price=125,theme=item.get('theme','cute'),collection=stem,description='Animated '+title+' overhead name decoration. Your profile picture and equipped avatar border appear beside your name. Supports Reduce motion.'))
 for f in range(12):
  banner=Image.open(d/f'{stem}_banner_{f}.png').convert('RGBA').resize((512,128),Image.Resampling.LANCZOS)
  # Quiet central ink plate, with animated original ornament art at the ends.
  overlay=Image.new('RGBA',(512,128));draw=ImageDraw.Draw(overlay)
  draw.rounded_rectangle((0,0,511,127),24,fill=(20,16,29,75),outline=(255,225,246,170),width=2)
  draw.rounded_rectangle((75,19,439,109),18,fill=(17,15,25,205))
  for x in [22,53,460,489]:
   y=18+3*math.sin(f/12*math.tau+x);alpha=int(115+100*(.5+.5*math.sin(f/12*math.tau+x)))
   draw.line((x-3,y,x+3,y),fill=(255,233,245,alpha),width=1);draw.line((x,y-3,x,y+3),fill=(255,233,245,alpha),width=1)
  banner.alpha_composite(overlay);mask=Image.new('L',(512,128));ImageDraw.Draw(mask).rounded_rectangle((0,0,511,127),24,fill=255);banner.putalpha(mask)
  banner.save(d/f'{ident}_{f}.png');xml.append(f'  <texture name="AurexaDecor_{ident}_{f}" file_name="aurexa/decorations/{ident}_{f}.png" preload="false" />')
(r/'Decoration-Shop/catalog.json').write_text(json.dumps(cat,indent=2)+'\n');p=r/'source/indra/newview/skins/default/textures/textures.xml';p.write_text(re.sub(r'  <texture name="AurexaDecor_[^\n]+_nametag_[^\n]+\n','',p.read_text()).replace('</textures>','\n'.join(xml)+'\n</textures>'))
frames=[];font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
for f in range(12):
 canvas=Image.new('RGB',(1200,920),'#15131d');draw=ImageDraw.Draw(canvas);draw.text((24,18),'AELO / ANIMATED NAME TAG COLLECTIONS',font=font,fill='#f3d4e7');draw.text((24,47),'Actual decoration artwork with illustrative names and portraits • profile photos load from SL',font=small,fill='#c3b7cb')
 for n,item in enumerate(bases):
  stem=item['id'][:-7];x=20+(n%3)*395;y=89+(n//3)*136
  draw.text((x,y),item['name'].removesuffix(' Banner'),font=small,fill='#e9d0e3')
  tag=Image.open(d/f'{stem}_nametag_{f}.png').resize((366,92));canvas.paste(tag,(x,y+24),tag)
  portrait=Image.new('RGBA',(56,56),'#b9a0b7');pd=ImageDraw.Draw(portrait);pd.ellipse((18,9,38,29),fill='#f9e0dc');pd.rounded_rectangle((9,31,47,58),15,fill='#f9e0dc');canvas.paste(portrait,(x+12,y+42),portrait)
  border=Image.open(d/f'{stem}_border_{f}.png').convert('RGBA').resize((62,62));canvas.paste(border,(x+9,y+39),border)
  draw.text((x+96,y+51),'Your display name',font=font,fill='#fff5fb');draw.text((x+96,y+73),'@your.username',font=small,fill='#dfd4e7')
 frames.append(canvas)
frames[0].save(r/'NAMETAG_COLLECTIONS_0_64.png');frames[0].save(r/'NAMETAG_COLLECTIONS_0_64.gif',save_all=True,append_images=frames[1:],duration=125,loop=0)
print('Added',len(bases),'name-tag collections;',len(cat),'catalog items')
