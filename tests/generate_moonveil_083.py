"""Author original SVG controls/decorations and convert them to viewer textures.

The imagegen background is copied unchanged and is never edited by this script.
Run from the main source kit; requires CairoSVG. No viewer compilation or build.
"""
from pathlib import Path
import copy,json,math,shutil,struct,uuid,wave
import xml.etree.ElementTree as E
import subprocess
try:import cairosvg
except ImportError:cairosvg=None
exports=[]

ROOT=Path(__file__).resolve().parents[1]
T=ROOT/'source/indra/newview/skins/default/textures'
OUT=T/'aurexa/moonveil'
ILLUSTRATED={'border':'AvatarBorder.png','frame':'ProfileFrame.png','nametag':'NameTag.png'}
BASE='#101010';PALE='#242424';INK='#eeeeee';SILVER='#b8b8b8'

def svg(w,h,body):
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'

def moon(x,y,r=20,opacity=1):
 return f'<g opacity="{opacity}"><path d="M{x+r*.4},{y-r*.92} A{r},{r} 0 1 0 {x+r*.4},{y+r*.92} A{r*.78},{r*.78} 0 0 1 {x+r*.4},{y-r*.92}" fill="{SILVER}"/><path d="M{x-r*.8},{y-r*.3}q{-r*.2},{r*.8} {r*.6},{r*1.1}" fill="none" stroke="{INK}" stroke-width="1.5"/></g>'

def bat(x,y,size=10,phase=0,color=INK):
 lift=3+2*math.sin(phase)
 return f'<path d="M{x-size},{y-lift}Q{x-size*.55},{y+size*.55} {x},{y+2}Q{x+size*.55},{y+size*.55} {x+size},{y-lift}L{x+3},{y-2}L{x},{y-5}L{x-3},{y-2}Z" fill="{color}"/>'

def write(name,text):
 OUT.mkdir(parents=True,exist_ok=True)
 (OUT/(name+'.svg')).write_text(text,encoding='utf-8',newline='\n')
 if cairosvg:cairosvg.svg2png(bytestring=text.encode(),write_to=str(OUT/(name+'.png')))
 else:exports.append(name)

def generate():
 for part in ['Surface','Card','Control','Hover','Selected','DockTile','DockOutline','FocusOutline','CheckOff','CheckOn','RadioOff','RadioOn','SpeechPointer','Emblem','Effect','Ornament','Studio']:
  stops=("#444444","#2b2b2b","#151515") if part=="Hover" else ("#484848","#303030","#181818") if part=="Selected" else ("#303030","#191919","#080808")
  body=f'<defs><linearGradient id="surface" x2=".65" y2="1"><stop stop-color="{stops[0]}"/><stop offset=".5" stop-color="{stops[1]}"/><stop offset="1" stop-color="{stops[2]}"/></linearGradient></defs><rect x="2" y="2" width="124" height="124" rx="22" fill="url(#surface)" stroke="#666666"/>'
  if part in ['DockOutline','FocusOutline']:body=f'<rect x="3" y="3" width="122" height="122" rx="22" fill="none" stroke="{INK}" stroke-width="2"/>'
  if part in ['CheckOff','CheckOn','RadioOff','RadioOn']:
   body=f'<rect x="30" y="30" width="68" height="68" rx="{34 if part.startswith("Radio") else 18}" fill="{PALE}" stroke="{INK}" stroke-width="5"/>'
   if part.endswith('On'):body+=f'<path d="M44 64L58 78L85 48" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
  elif part=='SpeechPointer':body=f'<path d="M10 15L116 15L64 111Z" fill="{PALE}" stroke="{INK}" stroke-width="2"/>'
  elif part in ['Emblem','Effect','Ornament']:body=moon(64,64,42)+bat(84,93,16)
  elif part in ['DockTile','Selected']:body+=f'<path d="M18 32Q64 4 110 32" fill="none" stroke="{INK}" stroke-width="2"/>'+moon(104,103,9)
  elif part=='Studio':
   write(part,svg(512,160,f'<rect width="512" height="160" rx="24" fill="{BASE}"/><rect x="14" y="14" width="484" height="132" rx="20" fill="{PALE}"/>'+moon(433,80,48)+bat(370,49,20)+f'<text x="32" y="78" font-family="Segoe UI,sans-serif" font-size="33" fill="{INK}">Moonveil</text><text x="34" y="108" font-family="Segoe UI,sans-serif" font-size="13" letter-spacing="3" fill="{INK}">LUNAR ATELIER</text>'));continue
  write(part,svg(128,128,body))
 for kind in ['border','frame','card','nametag','font_effect','chat','theme','bundle','text_effect']:
  if kind in ILLUSTRATED:continue
  w,h=(512,512) if kind=='border' else (512,768) if kind in ['frame','card'] else (512,160)
  for frame in range(12):
   t=frame*math.pi/6;phase=math.sin(t)*4
   if kind=='border':
    body=f'<circle cx="256" cy="256" r="235" fill="none" stroke="{INK}" stroke-width="18" stroke-dasharray="370 18 390 20"/><circle cx="256" cy="256" r="248" fill="none" stroke="{BASE}" stroke-width="4" stroke-dasharray="510 90"/>'+moon(96,88,39)+bat(415,370+phase,37,t)+bat(354,453,18,t+1)
   elif kind=='frame':
    body=f'<rect x="7" y="7" width="498" height="754" rx="35" fill="none" stroke="{BASE}" stroke-width="9"/><path d="M36 4H180M329 764H476M4 110V657M508 113V656" fill="none" stroke="{INK}" stroke-width="5"/>'+moon(458,48,29)+bat(60,711+phase,30,t)
   elif kind=='card':
    body=f'<rect x="2" y="2" width="508" height="764" rx="32" fill="{BASE}" fill-opacity=".10" stroke="{BASE}" stroke-opacity=".35" stroke-width="3"/>'+moon(450,60,34,.22)+f'<path d="M18 731Q160 {720+phase} 275 741T492 735" fill="none" stroke="{SILVER}" stroke-opacity=".28" stroke-width="5"/>'+bat(72,705+phase,22,t)
   else:
    body=f'<rect x="2" y="2" width="508" height="156" rx="32" fill="#181818" stroke="{BASE}" stroke-width="4"/><path d="M24 14H380M100 146H482" stroke="{SILVER}" stroke-opacity=".6"/>'+moon(459,43,26,.65)+bat(449,130+phase,16,t)
    if kind not in ['nametag','chat']:
     label={'font_effect':'Pearl dusk','text_effect':'Crescent ink','theme':'Moonveil','bundle':'Moonveil collection'}[kind]
     body+=f'<text x="30" y="95" font-family="Segoe UI,sans-serif" font-size="30" fill="{PALE}">{label}</text>'
   write(f'{kind}_{frame}',svg(w,h,body))
 if exports:
  inkscape=shutil.which('inkscape') or 'C:/Program Files/Inkscape/bin/inkscape.com'
  actions=''.join('file-open:'+str((OUT/(name+'.svg')).resolve()).replace('\\','/')+';export-filename:'+str((OUT/(name+'.png')).resolve()).replace('\\','/')+';export-do;file-close;' for name in exports)
  result=subprocess.run([inkscape,'--batch-process','--shell'],input=actions.replace('file-close;','file-close;\n')+'quit\n',capture_output=True,text=True,timeout=240,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  if result.returncode:raise RuntimeError(result.stdout+result.stderr)
  if any(not (OUT/(name+'.png')).is_file() for name in exports):raise RuntimeError('SVG texture export incomplete')
 # Register local image names, using one physical background for all static aliases.
 p=T/'textures.xml';tree=E.parse(p);registry=tree.getroot();existing={e.get('name') for e in registry}
 def entry(name,file,attrs=None):
  node=next((e for e in registry if e.get('name')==name),None)
  data={'name':name,'file_name':'aurexa/moonveil/'+file,'preload':'false',**(attrs or {})}
  if node is None:E.SubElement(registry,'texture',data)
  else:node.attrib.update(data)
  existing.add(name)
 entry('AeloMoonveilArt','moonveil.png')
 entry('AeloMoonveilFrame','ProfileFrame.png')
 for original in list(registry):
  name=original.get('name','')
  if 'cozy_breeze' not in name or name.startswith(('AeloCoastal','AurexaDecor')):continue
  new=name.replace('cozy_breeze','moonveil');base=Path(original.get('file_name')).name
  file='moonveil.png' if base=='Backdrop.png' else base
  entry(new,file,{k:v for k,v in original.attrib.items() if k not in ['name','file_name','preload']})
 for kind in ['banner','border','card','frame','nametag','font_effect','chat','theme','bundle','text_effect']:
  for frame in range(12):entry(f'AurexaDecor_moonveil_{kind}_{frame}','moonveil.png' if kind=='banner' else ILLUSTRATED[kind] if kind in ILLUSTRATED else f'{kind}_{frame}.png')
 E.indent(tree,space='  ');tree.write(p,encoding='utf-8',xml_declaration=True)
 # Catalog inherits the existing tier prices; all licenses remain server verified.
 p=ROOT/'Decoration-Shop/catalog.json';items=json.loads(p.read_text(encoding='utf-8'))
 if not any(i['id']=='moonveil_theme' for i in items):
  for old in [i for i in items if i['id'].startswith('gothic_eclipse_')]:
   item=copy.deepcopy(old);item['id']=item['id'].replace('gothic_eclipse','moonveil');item['name']=item['name'].replace('Gothic Eclipse','Moonveil').replace('Moonlit Sigil','Crescent Ink');item['collection']='moonveil'
   item['description']='Moonveil: black graphite gradients, white moonlight, silver crescent arcs and drifting bats. Original matched artwork; reduced motion supported. '+('Complete native windows, orbit dock, controls, login and bundled sounds.' if item['kind']=='theme' else 'Text and interface remain clear; no native backing under shop name tags.' if item['kind']=='nametag' else 'Equip this slot independently or mix it with your other owned decorations.')
   if 'components' in item:item['components']={k:v.replace('gothic_eclipse','moonveil') for k,v in item['components'].items()}
   if item['kind']=='text_effect':item['effects']=['Silver-white and charcoal letter ink','Subtle crescent aura','Independent text slot','Reduced motion supported']
   items.append(item)
  p.write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
 previews=ROOT/'Decoration-Shop/previews';previews.mkdir(exist_ok=True)
 for kind in ['banner','border','card','frame','nametag','font_effect','chat','theme','bundle','text_effect']:
  shutil.copy2(OUT/('moonveil.png' if kind=='banner' else ILLUSTRATED[kind] if kind in ILLUSTRATED else 'Studio.png' if kind=='theme' else kind+'_0.png'),previews/f'moonveil_{kind}.png')
 # Unique, quiet stereo-free click/message chimes, generated as original audio.
 for label,seconds,frequencies in [('click',.10,(540.,810.)),('message',.28,(430.,645.,860.))]:
  name=f'premium_moonveil_{label}.wav';folder=ROOT/'source/indra/newview/app_settings/aurexa_audio';folder.mkdir(exist_ok=True)
  samples=[]
  for n in range(int(44100*seconds)):
   t=n/44100.;envelope=min(1.,t/.004)*math.exp(-t*(40 if label=='click' else 15))
   value=sum(math.sin(2*math.pi*f*t)*math.exp(-t*i*4) for i,f in enumerate(frequencies))/len(frequencies)
   samples.append(struct.pack('<h',round(value*envelope*5000)))
  with wave.open(str(folder/name),'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(44100);wav.writeframes(b''.join(samples))
 print('Moonveil assets, previews, sounds and catalog generated; original imagegen background unchanged.')

if __name__=='__main__':generate()
