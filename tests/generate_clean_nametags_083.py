"""Author clean SVG name-tag art, rasterize native frames and make one DB import.

Extends the existing procedural vector assets. No viewer compilation, database
connection, catalogue rewrite, image recoloring or automatic payment is used.
"""
from pathlib import Path
import argparse,base64,hashlib,json,math,os,shutil,subprocess,tempfile,xml.etree.ElementTree as E
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
T=R/'source/indra/newview/skins/default/textures'
# The six newer premium collections and Moonveil already have a continuous
# background. Preserve their existing artwork; these 17 sets have the old inset.
STYLES={
 'puppy_cloud':('#655975','#8d7186','#e8cfe3','paw'),
 'ribbon_daydream':('#675276','#937398','#e9cce9','ribbon'),
 'love_letter':('#764757','#a36b7f','#f4cad9','letter'),
 'peach_paws':('#795957','#a17b70','#f3d4bc','paw'),
 'lilac_wishes':('#5e577c','#8a79a8','#e2d6fa','blossom'),
 'sugar_bows':('#765e7d','#a1849e','#f1d6e9','bow'),
 'gothic_eclipse':('#161221','#3d2945','#ddc9e7','eclipse'),
 'sakura_starlight':('#252443','#61517f','#f4c6e2','sakura'),
 'lofi_afterhours':('#34292a','#785547','#eed2a9','coffee'),
 'velvet_cathedral':('#221525','#62334e','#efc6d7','cathedral'),
 'lunar_moth':('#101d2c','#304a64','#d2e5ef','moth'),
 'crimson_reverie':('#2b1420','#743447','#e9b2ac','rose'),
 'sakura_shrine':('#302139','#825667','#ffd3dd','shrine'),
 'kitsune_twilight':('#211f3c','#5d4977','#f8d6a8','fox'),
 'wisteria_dream':('#23233e','#615b8e','#ded3fb','wisteria'),
 'rainy_day_records':('#203135','#527173','#eed2af','vinyl'),
 'midnight_matcha':('#28352e','#627451','#e8dfbd','matcha'),
}

def path(d,fill='none',stroke='none',width=1,extra=''):
 return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'
def circle(x,y,r,fill,extra=''):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'
def group(content,x,y,scale=1,rotate=0):return f'<g transform="translate({x} {y}) rotate({rotate}) scale({scale})">{content}</g>'
def sparkle(x,y,r,color,opacity=1):return path(f'M{x-r} {y}Q{x} {y} {x} {y-r}Q{x} {y} {x+r} {y}Q{x} {y} {x} {y+r}Q{x} {y} {x-r} {y}Z',color,extra=f'opacity="{opacity}"')
def flower(color):
 return ''.join(group(path('M0 0C-13-8-15-24-4-25L0-21L4-25C15-24 13-8 0 0',color),0,0,1,n*72) for n in range(5))+circle(0,0,3,'#ffdfb1')
def motif(name,c,a,t):
 if name=='paw':return circle(0,6,13,c)+''.join(circle(x,y,6,c) for x,y in [(-18,-7),(-7,-17),(8,-16),(19,-5)])
 if name in ('ribbon','bow'):
  return path('M-3 0C-49-39-48 27-5 8L-19 33L0 24L19 33L5 8C48 27 49-39 3 0Z',c)+path('M-31-6Q-16-5-6 4M31-6Q16-5 6 4','none',a,1.4)+circle(0,4,5,c)
 if name=='letter':return path('M-31-17H31V21H-31Z','none',c,2)+path('M-31-17L0 7L31-17M-31 21L-10 3M31 21L10 3','none',c,1.4)+path('M0 5C-17-6-10-19 0-9C10-19 17-6 0 5Z',c)
 if name in ('blossom','sakura'):return flower(c)
 if name in ('coffee','matcha'):
  s=path('M-24-4H22V15Q20 34 0 34Q-21 34-24 15Z',c)+path('M22 0C45-6 46 25 23 22M-31 37Q0 48 31 37','none',c,3)
  for n in range(3):
   x=-13+n*13;v=math.sin(t+n)*4;s+=path(f'M{x}-13C{x-10+v}-26 {x+10+v}-29 {x}-42','none',c,1.5,extra='opacity=".65"')
  if name=='matcha':s+=path('M-17-4Q0-11 16-4Q0 4-17-4Z','#9db77a')
  return s
 if name=='eclipse':return path('M10-31A32 32 0 1 0 10 31A25 25 0 0 1 10-31Z',c)+path('M-31-4Q-39 19-15 32','none',c,1)
 if name=='cathedral':
  s=circle(0,0,33,'none',f'stroke="{c}" stroke-width="1.6"')
  for n in range(8):s+=group(path('M0-4Q-13-19 0-29Q13-19 0-4Z','none',c,1.2),0,0,1,n*45)
  return s+circle(0,0,5,c)
 if name in ('moth','wisteria'):
  wing=path('M0 0C-26-40-61-29-48-6Q-53 9-37 13C-34 40-7 22 0 0Z',c)+path('M-5 0L-37-17M-5 4L-37 13','none',a,1.3)+circle(-30,-5,6,a)+circle(-30,-5,2.7,c)
  return group(wing,0,0,1,math.sin(t)*3)+f'<g transform="scale(-1 1)">{group(wing,0,0,1,math.sin(t)*3)}</g>'+path('M0-14Q-5 4 0 27Q5 4 0-14Z',c)+path('M-1-12Q-5-23-13-20M1-12Q5-23 13-20','none',c,1.2)
 if name=='rose':
  return ''.join(group(path('M0-3C-19-27-38-7-21 8Q-22 27 0 20Q22 27 21 8C38-7 19-27 0-3Z','none',c,1.7),0,0,1-n*.15,n*34) for n in range(4))
 if name=='shrine':return path('M-37-22Q0-10 37-22M-32-10H32M-22-10L-26 33M22-10L26 33M-29 5H29','none',c,4)+path('M-30 33Q0 14 30 33','none',c,1)
 if name=='fox':return path('M-24 14L-31-27L-9-12Q0-17 9-12L31-27L24 14Q0 38-24 14Z',c)+path('M-21 4Q-13-2-6 4M6 4Q13-2 21 4M-4 16L0 20L4 16M-6 25Q0 28 6 25','none',a,2.1)
 if name=='vinyl':
  return ''.join(circle(0,0,n,'none',f'stroke="{c}" stroke-width="{1.8 if n==32 else .8}" opacity=".8"') for n in [12,18,24,32])+circle(0,0,7,c)+path('M19-24L25-17M15-27L21-20','none',c,2)
 raise ValueError(name)

def svg(stem,frame):
 a,b,c,name=STYLES[stem];t=frame*math.tau/12
 # A single full-bleed gradient and outline. No central plate or text rectangle.
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="128" viewBox="0 0 512 128"><defs><linearGradient id="bg" x1="0" y1="0" x2="512" y2="128" gradientUnits="userSpaceOnUse"><stop stop-color="{b}"/><stop offset=".48" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><radialGradient id="glow"><stop stop-color="{c}" stop-opacity=".19"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient><clipPath id="edge"><rect x="1" y="1" width="510" height="126" rx="23"/></clipPath></defs><g clip-path="url(#edge)"><rect width="512" height="128" fill="url(#bg)"/>',circle(463,58,96,'url(#glow)')]
 # Fine flowing lines extend continuously through the canvas instead of framing
 # the name with another box. The existing viewer supplies names and portraits.
 for n in range(3):parts.append(path(f'M-20 {29+n*38}Q135 {4+n*32} 283 {47+n*30}T545 {24+n*34}','none',c,.7,extra='opacity=".09"'))
 parts.append(group(motif(name,c,a,t),463,65+1.8*math.sin(t),.64))
 parts.append(group(motif(name,c,a,t),22,102,.20,-16))
 if name=='wisteria':
  for n in range(4):
   x=418+n*23;parts.append(path(f'M{x} 0Q{x-8} 17 {x} {27+n*5}','none',c,.8,extra='opacity=".6"'))
   for j in range(3):parts.append(group(flower(c),x+3*math.sin(t+n),7+j*10,.12))
 for n in range(10):
  x=15+n*53;y=11 if n%2 else 117;parts.append(sparkle(x+math.sin(t+n)*2,y,2.1,c,.35+.22*math.sin(t+n*.7)))
 parts+=['</g>',f'<rect x="1" y="1" width="510" height="126" rx="23" fill="none" stroke="{c}" stroke-opacity=".7" stroke-width="1.5"/>',path('M25 5Q120 0 204 5M363 123Q439 127 487 119','none',c,.9,extra='opacity=".3"'),'</svg>']
 return ''.join(parts)

def font(size,bold=False):
 for name in (['segoeuib.ttf','segoeui.ttf'] if bold else ['segoeui.ttf']):
  p=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/name
  if p.exists():return ImageFont.truetype(str(p),size)
 return ImageFont.load_default(size=size)

def generate(output):
 catalog=json.loads((R/'Decoration-Shop/catalog.json').read_text());tags={i['collection']:i for i in catalog if i['kind']=='nametag'}
 assert set(STYLES)<=set(tags)
 reg={n.get('name'):n.get('file_name') for n in E.parse(T/'textures.xml').getroot()}
 executable=shutil.which('inkscape') or 'C:/Program Files/Inkscape/bin/inkscape.com'
 output=output.resolve();output.mkdir(parents=True,exist_ok=True);entries=[];first=[]
 with tempfile.TemporaryDirectory(prefix='aelo-clean-tag-') as folder:
  work=Path(folder);commands=[]
  for stem in STYLES:
   for frame in range(12):
    source=work/f'{stem}_{frame}.svg';target=work/f'{stem}_{frame}.png';source.write_text(svg(stem,frame),encoding='utf-8')
    commands.append(f'file-open:{source.as_posix()};export-filename:{target.as_posix()};export-do;file-close')
  completed=subprocess.run([executable,'--shell'],input='\n'.join(commands)+'\nquit\n',text=True,capture_output=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
  if completed.returncode:raise RuntimeError(completed.stderr[-2000:])
  for stem in STYLES:
   item=tags[stem];ident=item['id'];sheet=Image.new('RGBA',(2048,512))
   for frame in range(12):
    path_png=work/f'{stem}_{frame}.png'
    with Image.open(path_png) as image:
     assert image.size==(512,128);tile=image.convert('RGBA');sheet.paste(tile,((frame%4)*512,(frame//4)*128))
     if frame==0:first.append((item,tile.copy()))
    native=T/reg['AurexaDecor_'+ident+'_'+str(frame)];assert native.resolve().is_relative_to(T.resolve()) and native.is_file();shutil.copy2(path_png,native)
   import io
   raw=io.BytesIO();sheet.save(raw,format='PNG',optimize=True);raw=raw.getvalue()
   entries.append(dict(id=ident,frames=12,fps=8,sha256=hashlib.sha256(raw).hexdigest(),png=base64.b64encode(raw).decode()))
   shutil.copy2(work/f'{stem}_0.png',R/'Decoration-Shop/previews'/f'{ident}.png')
   vectors=output/'vector-source';vectors.mkdir(exist_ok=True);shutil.copy2(work/f'{stem}_0.svg',vectors/f'{ident}.svg')
 pack=dict(format='aelo-nametag-art-v1',items=entries);(output/'UPLOAD_NAME_TAG_REPAIRS.json').write_text(json.dumps(pack,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
 # QA contact sheet made from the newly generated vector textures. Labels are
 # illustrative; this is not an in-world viewer screenshot.
 overview=Image.new('RGB',(1600,80+math.ceil(len(first)/3)*190),'#18191e');draw=ImageDraw.Draw(overview)
 draw.text((20,15),'CLEAN NAME TAGS / ORIGINAL VECTOR ART',font=font(26,True),fill='#fafafa')
 draw.text((20,48),'17 affected sets · continuous gradients · no inner panel · sample names are illustrative',font=font(15),fill='#bbc3ce')
 for n,(item,tile) in enumerate(first):
  x=10+(n%3)*530;y=92+(n//3)*190;draw.text((x+5,y),item['name'],font=font(16,True),fill='#ecedf0');overview.paste(tile,(x,y+29),tile)
  draw.text((x+170,y+68),'Your display name',font=font(21,True),fill='white',stroke_width=1,stroke_fill='#38323d')
  draw.text((x+202,y+98),'@your.username',font=font(13),fill='#eee9ef')
 overview.save(output/'CLEAN_NAME_TAGS_PREVIEW.png')
 print('Generated',len(entries),'sets,',len(entries)*12,'native frames; import bytes:',(output/'UPLOAD_NAME_TAG_REPAIRS.json').stat().st_size,flush=True)
 return output

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=R/'NameTag-Art-Repair-0.83');args=parser.parse_args();generate(args.output)
if __name__=='__main__':main()
