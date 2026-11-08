"""Original vector sticker packs: compact atlases, no per-frame HTTP or viewer build."""
from pathlib import Path
import json,math,subprocess,shutil,xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1];T=ROOT/'source/indra/newview/skins/default/textures';OUT=T/'aurexa/stickers';PRE=ROOT/'Decoration-Shop/previews'
PREMIUM={'crimson_court','gothic_eclipse','lofi_afterhours','sakura_daydream','velvet_senpai','static_hearts','seaside_reverie','mecha_pulse','cozy_breeze','dreem','moonveil'}
STANDARD={'modern','glass','dashboard','white_matte','kitty','y2k','kuromi','chrome_hearts','sims','macos','lofi','windows11','pupcore','cutecore','roleplay_survival'}
PALETTES={'moonveil':('#101010','#eeeeee','#9e9e9e'),'crimson_court':('#4c1726','#e8c57f','#fff0d5'),'gothic_eclipse':('#21182f','#c6b3ef','#ebecff'),'lofi_afterhours':('#47342b','#dfb782','#fff0d1'),'sakura_daydream':('#703c61','#efb7cb','#fff4e8'),'velvet_senpai':('#511f47','#e3a3d0','#fff0f6'),'static_hearts':('#171d22','#b9ee79','#fff'),'seaside_reverie':('#175765','#a8e6dc','#fff6d3'),'mecha_pulse':('#163b43','#71f0cc','#e5fffd'),'cozy_breeze':('#5b725b','#dbecc3','#fff8db'),'dreem':('#493d7e','#c1b1f0','#fff7d9'),'roleplay_survival':('#203526','#a7c985','#eaf2df')}

for key,value in {'modern': ('#192631', '#adc8dc', '#f1f8ff'), 'glass': ('#293840', '#91daca', '#f6ffff'), 'dashboard': ('#1c302a', '#75d9b5', '#f5fffa'), 'white_matte': ('#393d43', '#d1d4da', '#ffffff'), 'kitty': ('#57213e', '#f5b6d8', '#fff7fb'), 'y2k': ('#263849', '#8be5f4', '#effeff'), 'kuromi': ('#31203f', '#b9a0df', '#f5ebff'), 'chrome_hearts': ('#16181b', '#bfc4cf', '#ffffff'), 'sims': ('#285027', '#82d44d', '#efffdc'), 'macos': ('#284661', '#9bc9ef', '#ffffff'), 'lofi': ('#503a2b', '#d7b887', '#fff5df'), 'windows11': ('#173f6a', '#6eb6fa', '#eaf7ff'), 'pupcore': ('#633c45', '#e5abb9', '#fff1e1'), 'cutecore': ('#503b59', '#d4b1de', '#fff4fc'), 'puppy_cloud': ('#613947', '#edbdce', '#fff5e9'), 'ribbon_daydream': ('#613947', '#edbdce', '#fff5e9'), 'love_letter': ('#613947', '#edbdce', '#fff5e9'), 'peach_paws': ('#613947', '#edbdce', '#fff5e9'), 'lilac_wishes': ('#613947', '#edbdce', '#fff5e9'), 'sugar_bows': ('#613947', '#edbdce', '#fff5e9'), 'gothic_eclipse': ('#29202f', '#c7b6d9', '#f4edff'), 'sakura_starlight': ('#453462', '#bdb5f0', '#fff4fd'), 'lofi_afterhours': ('#523d2e', '#d4b58b', '#fff2dc'), 'velvet_cathedral': ('#29202f', '#c7b6d9', '#f4edff'), 'lunar_moth': ('#29202f', '#c7b6d9', '#f4edff'), 'crimson_reverie': ('#29202f', '#c7b6d9', '#f4edff'), 'sakura_shrine': ('#453462', '#bdb5f0', '#fff4fd'), 'kitsune_twilight': ('#453462', '#bdb5f0', '#fff4fd'), 'wisteria_dream': ('#453462', '#bdb5f0', '#fff4fd'), 'rainy_day_records': ('#523d2e', '#d4b58b', '#fff2dc'), 'midnight_matcha': ('#523d2e', '#d4b58b', '#fff2dc'), 'crimson_court': ('#29202f', '#c7b6d9', '#f4edff'), 'sakura_daydream': ('#453462', '#bdb5f0', '#fff4fd'), 'velvet_senpai': ('#453462', '#bdb5f0', '#fff4fd'), 'static_hearts': ('#29202f', '#c7b6d9', '#f4edff'), 'seaside_reverie': ('#453462', '#bdb5f0', '#fff4fd'), 'mecha_pulse': ('#453462', '#bdb5f0', '#fff4fd'), 'cozy_breeze': ('#523d2e', '#d4b58b', '#fff2dc'), 'dreem': ('#613947', '#edbdce', '#fff5e9'), 'moonveil': ('#29202f', '#c7b6d9', '#f4edff'), 'roleplay_survival': ('#613947', '#edbdce', '#fff5e9')}.items():PALETTES.setdefault(key,value)

def svg(w,h,body):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def motif(style,v,palette):
 dark,light,white=palette;stroke=f'stroke="{dark}" stroke-width="7" stroke-linejoin="round"';base=f'<circle cx="128" cy="128" r="100" fill="{dark}" fill-opacity=".08"/>'
 star=lambda x,y,r:f'<path d="M{x} {y-r}L{x+r*.28} {y-r*.28}L{x+r} {y}L{x+r*.28} {y+r*.28}L{x} {y+r}L{x-r*.28} {y+r*.28}L{x-r} {y}L{x-r*.28} {y-r*.28}Z" fill="{white}" stroke="{dark}" stroke-width="3"/>'
 if v==2:return base+star(128,125,70)+star(53,63,18)+star(205,195,15)
 if any(x in style for x in ['paw','puppy','pupcore']):
  body=f'<ellipse cx="128" cy="155" rx="58" ry="48" fill="{light}" {stroke}/>'
  for x,y,rx,ry in [(65,99,22,29),(104,64,22,30),(151,64,22,30),(190,99,22,29)]:body+=f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{light}" {stroke}/>'
 elif any(x in style for x in ['cat','kitty','dreem','kuromi']):body=f'<path d="M53 103L42 35L100 70Q128 58 156 70L214 35L203 103Q229 192 128 206Q27 192 53 103Z" fill="{light}" {stroke}/><path d="M75 133q17 14 34 0M147 133q17 14 34 0M119 156l9 8l9-8" fill="none" {stroke}/>'
 elif any(x in style for x in ['moon','lunar','gothic','cathedral','chrome']):body=f'<path d="M175 37A96 96 0 1 0 211 174A87 87 0 0 1 175 37Z" fill="{light}" {stroke}/>'+star(183,107,25)
 elif any(x in style for x in ['sakura','wisteria','cozy','lilac']):
  body=''.join(f'<ellipse cx="128" cy="77" rx="35" ry="55" transform="rotate({i*72} 128 128)" fill="{light}" {stroke}/>' for i in range(5))+f'<circle cx="128" cy="128" r="25" fill="{white}" {stroke}/>'
 elif any(x in style for x in ['lofi','record','matcha','midnight']):body=f'<circle cx="128" cy="128" r="91" fill="{dark}" stroke="{light}" stroke-width="9"/><circle cx="128" cy="128" r="62" fill="none" stroke="{light}" stroke-width="3"/><circle cx="128" cy="128" r="27" fill="{light}"/><circle cx="128" cy="128" r="7" fill="{white}"/><path d="M83 50Q46 64 43 105" fill="none" stroke="{white}" stroke-width="6"/>'
 elif 'sims' in style or 'mecha' in style:body=f'<path d="M128 25L201 128L128 231L55 128Z" fill="{light}" {stroke}/><path d="M128 25L128 231L102 128Z" fill="{white}" opacity=".5"/>'
 elif 'seaside' in style:body=f'<path d="M35 173Q65 80 127 76Q181 70 210 131Q153 91 131 133Q111 183 184 192Q80 226 35 173Z" fill="{light}" {stroke}/>'
 elif 'windows' in style:body=''.join(f'<rect x="{x}" y="{y}" width="72" height="72" rx="10" fill="{light}" {stroke}/>' for x,y in [(42,42),(142,42),(42,142),(142,142)])
 elif any(x in style for x in ['bow','ribbon','love','heart','cutecore']):body=f'<path d="M128 92C45 7 8 121 70 168L128 217L186 168C248 121 211 7 128 92Z" fill="{light}" {stroke}/>'
 elif 'kitsune' in style:body=f'<path d="M45 43L103 79L128 65L153 79L211 43L196 168L128 217L60 168Z" fill="{white}" {stroke}/><path d="M60 115L104 139M196 115L152 139M116 170l12 10l12-10" fill="none" stroke="{light}" stroke-width="12"/>'
 else:body=f'<path d="M58 173Q16 165 40 120Q36 60 101 68Q142 20 181 80Q237 85 220 144Q238 192 179 194L72 194Z" fill="{light}" {stroke}/>'
 if v==1:body=f'<g transform="translate(128 128) rotate(-14) scale(.76) translate(-128 -128)">{body}</g><path d="M71 200Q133 240 198 178" fill="none" stroke="{dark}" stroke-width="6"/>'+star(194,78,24)
 return base+body+star(211,43,14)+star(39,207,12)

def generate():
 items=json.loads((ROOT/'Decoration-Shop/catalog.json').read_text(encoding='utf-8'));groups=sorted({i['collection'] for i in items if i.get('collection')}|STANDARD);OUT.mkdir(parents=True,exist_ok=True);PRE.mkdir(exist_ok=True);jobs=[];metadata=[]
 for index,style in enumerate(groups):
  existing=next((i for i in items if i.get('collection')==style and i.get('kind')!='sticker'),{});title=style.replace('_',' ').title();palette=PALETTES.get(style,[('#34314c','#c9b1f0','#fff2fb'),('#4d3346','#ffc9dc','#fff4ec'),('#234a42','#bce6cd','#f4fff5')][index%3]);frames=8 if style in PREMIUM else 1;cols,rows=(4,6) if frames>1 else (1,3);bodies=[]
  for variant in range(3):
   body=motif(style,variant,palette)
   for frame in range(frames):
    n=variant*frames+frame;x=(n%cols)*256;y=(n//cols)*256;t=frame*math.pi/4;angle=math.sin(t)*3;scale=1+math.sin(t)*.025
    bodies.append(f'<g transform="translate({x} {y})"><g transform="translate(128 128) rotate({angle}) scale({scale}) translate(-128 -128)">{body}</g></g>')
  ident=style+'_stickers';source=OUT/(ident+'.svg');source.write_text(svg(256*cols,256*rows,''.join(bodies)),encoding='utf-8',newline='\n');preview=OUT/(ident+'_preview.svg');preview.write_text(svg(256,256,motif(style,0,palette)),encoding='utf-8',newline='\n');jobs.extend([(source,source.with_suffix('.png')),(preview,PRE/(ident+'.png'))])
  item=dict(id=ident,name=title+' sticker pack',kind='sticker',theme=existing.get('theme','gothic' if style in ['chrome_hearts','kuromi'] else 'cute'),collection=style,description='Three matching '+title+' profile stickers. '+('Animated, with a reduced-motion poster frame.' if frames>1 else 'Crisp static vector artwork.')+' Place, resize, rotate and layer them in Decorate.',price=150 if frames>1 else 100,frames=frames,fps=8,variants=3,atlas_cols=cols,atlas_rows=rows,native_sticker=True,premium=frames>1)
  metadata.append(item)
  if not any(i['id']==ident for i in items):items.append(item)
 inkscape=shutil.which('inkscape') or 'C:/Program Files/Inkscape/bin/inkscape.com';actions=''.join(f'file-open:{a.resolve().as_posix()};export-filename:{b.resolve().as_posix()};export-do;file-close;\n' for a,b in jobs)+'quit\n';result=subprocess.run([inkscape,'--batch-process','--shell'],input=actions,text=True,capture_output=True,timeout=240,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));assert result.returncode==0,result.stderr
 assert all(b.is_file() and b.stat().st_size<=1024*1024 for a,b in jobs),'Sticker file-size budget exceeded'
 (ROOT/'Decoration-Shop/catalog.json').write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n');(ROOT/'source/indra/newview/app_settings/aurexa_stickers.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8',newline='\n')
 p=T/'textures.xml';tree=E.parse(p);registry=tree.getroot();existing={e.get('name') for e in registry}
 for item in metadata:
  name='AurexaSticker_'+item['id']
  if name not in existing:E.SubElement(registry,'texture',name=name,file_name='aurexa/stickers/'+item['id']+'.png',preload='false')
 E.indent(tree,space='  ');tree.write(p,encoding='utf-8',xml_declaration=True)
 print('Generated',len(metadata),'sticker packs, three designs each;',sum(i['premium'] for i in metadata),'animated packs. Largest atlas:',max(b.stat().st_size for a,b in jobs),'bytes.')
if __name__=='__main__':generate()
