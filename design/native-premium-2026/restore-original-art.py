"""Bundle exact original artwork and describe its native crops. No image editing."""
from pathlib import Path
import hashlib
import io
import json
import re
import zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
NV=ROOT/'source/indra/newview'
TEXTURES=NV/'skins/default/textures'
BASE=TEXTURES/'aurexa'
HERE=Path(__file__).parent
roster=json.loads((HERE/'roster.json').read_bytes())['themes']
atlas=json.loads((BASE/'atelier74/atlas.json').read_bytes())
style=(NV/'llrpcompassstyle.h').read_text(encoding='utf-8')
shapes={id:(list(map(int,roof.split(','))),list(map(int,floor.split(','))),curved=='true')
        for id,roof,floor,curved in re.findall(r'Design\{"([a-z_]+)",\s*\{([^}]+)\},\s*\{([^}]+)\},[^\n}]*?(?:, (true|false))?(?:, \d+)?\}',style)}
out=BASE/'native-premium-v1/originals';out.mkdir(exist_ok=True)
records=[];copies=[]
refresh={'crimson_court','gothic_eclipse','deep_current','velvet_hour','velvet_senpai'}
packs={'arcade_cabinet','paper_district','sample_room','night_service','kitty_hotline','chromaforge','lumen_grove','sunstone_relay'}

def packed(id,name):
    path=ROOT/'design/premium-hud-packs'/id/name
    origin=str(path.relative_to(ROOT))
    if path.is_file():data=path.read_bytes()
    else:
        archive=ROOT/'design/premium-hud-packs'/('Kitty-Hotline.zip' if id=='kitty_hotline' else '')
        with zipfile.ZipFile(archive) as bundle:
            candidates=[n for n in bundle.namelist() if n.rsplit('/',1)[-1]==name]
            if len(candidates)!=1:raise RuntimeError((id,name,candidates))
            data=bundle.read(candidates[0]);origin=str(archive.relative_to(ROOT))+'!'+candidates[0]
    image=Image.open(io.BytesIO(data));image.verify()
    target=out/(id+'-'+name);target.write_bytes(data)
    copies.append(dict(source=origin,target=target.relative_to(ROOT/'source').as_posix(),sha256=hashlib.sha256(data).hexdigest()))
    return target

def rel(path):return path.relative_to(TEXTURES).as_posix()
def crop(path,box=None):
    w,h=Image.open(path).size
    return list(box or (0,0,w,h))

for theme in roster:
    id=theme['id'];compass=None;dock=None;dock_box=None
    if id in refresh:
        compass=BASE/'premium-refresh'/id/'compass.png'
        dock=BASE/'premium-refresh'/id/'dock.png'
    elif id in packs:
        compass=packed(id,'compass.png');dock=packed(id,'dock.png')
    if id in atlas:
        material=BASE/'atelier74'/(id+'.png')
        l,t,r,b=atlas[id]['parts']['Tile'];dx=round((r-l)*.16);dy=round((b-t)*.16)
        material_box=[l+dx,t+dy,r-dx,b-dy]
        if dock is None:dock=material;dock_box=atlas[id]['parts']['Cradle']
    elif id=='deep_current':material=BASE/id/'Water.png';material_box=crop(material)
    elif id=='velvet_hour':material=BASE/id/'Velvet.png';material_box=crop(material)
    elif id in packs:
        material=packed(id,'status.png');w,h=Image.open(material).size
        material_box=[round(w*.22),round(h*.22),round(w*.78),round(h*.78)]
    elif id in ('cozy_breeze','dreem'):
        material=BASE/'coastal'/id/'Tile.png';material_box=crop(material)
        dock=BASE/'coastal'/id/'Cradle.png'
    else:
        material=BASE/id/('Backdrop.png' if id=='glasshouse' else 'ThemeTile.png' if id=='contact_sheet' else 'Card.png')
        material_box=[242,4,480,104] if id=='contact_sheet' else [430,200,1200,780] if id=='glasshouse' else crop(material)
        dock=BASE/id/'DockTile.png'
    if not material.is_file() or not dock.is_file():raise RuntimeError('Missing original '+id)
    profile=shapes.get(id)
    if id in packs:
        config=ROOT/'design/premium-hud-packs'/id/'theme.json'
        if config.is_file():entry=json.loads(config.read_bytes())
        else:
            with zipfile.ZipFile(ROOT/'design/premium-hud-packs/Kitty-Hotline.zip') as z:
                entry=json.loads(z.read(next(n for n in z.namelist() if n.endswith('theme.json'))))
        c=entry['compass'];profile=(c['roof'],c['floor'],c.get('curved',False))
    if profile is None:raise RuntimeError('Missing original compass shape '+id)
    # These archive files are simple preview outlines, not the final illustrated
    # panels. Keep their original profiles and fit the native artwork to them.
    if id in packs and id!='arcade_cabinet':compass=None
    replacement=BASE/'native-premium-v1'/(id+'-compass-v2.png')
    if replacement.is_file():compass=replacement
    compass_box=crop(compass) if compass else [0,0,0,0]
    if compass==replacement:
        with Image.open(compass) as image:
            bounds=image.getchannel('A').point(lambda a:255 if a>=16 else 0).getbbox()
            if bounds:compass_box=[max(0,bounds[0]-2),max(0,bounds[1]-2),min(image.width,bounds[2]+2),min(image.height,bounds[3]+2)]
    cw,ch=(compass_box[2]-compass_box[0],compass_box[3]-compass_box[1]) if compass else (0,1)
    with Image.open(material) as image:
        pixels=image.load();l,t,r,b=material_box;sums=[0.,0.,0.];total=0.;patches=[[0.,0.,0.,0.] for _ in range(64)]
        for y in range(t,b):
            for x in range(l,r):
                pixel=pixels[x,y];alpha=pixel[3] if len(pixel)==4 else 255
                total+=alpha
                patch=patches[(y-t)*8//(b-t)*8+(x-l)*8//(r-l)]
                patch[3]+=alpha
                for channel in range(3):sums[channel]+=pixel[channel]*alpha;patch[channel]+=pixel[channel]*alpha
        average=[v/(total*255) if total else 0. for v in sums]
        patch_colors=[[v/(p[3]*255) for v in p[:3]] for p in patches if p[3]]
        brightness=lambda c:sum(v*k for v,k in zip(c,(.2126,.7152,.0722)))
        dark_patch=min(patch_colors,key=brightness);light_patch=max(patch_colors,key=brightness)
    integrated_dock=BASE/'native-premium-v1'/(id+'-dock-v3.png')
    integrated=integrated_dock.is_file()
    if integrated:
        dock=integrated_dock
        with Image.open(dock) as image:
            bounds=image.getchannel('A').point(lambda a:255 if a>=16 else 0).getbbox()
            if not bounds:raise RuntimeError('Empty integrated dock '+id)
            dock_box=[max(0,bounds[0]-2),max(0,bounds[1]-2),min(image.width,bounds[2]+2),min(image.height,bounds[3]+2)]
    native_ends=not integrated and id not in refresh|set(atlas)|{'arcade_cabinet'}
    end_ratio={'deep_current':.65,'crimson_court':.68,'gothic_eclipse':.80,'velvet_hour':.70,
               'mecha_pulse':.75,'lofi_afterhours':.85,'sakura_daydream':.70,'velvet_senpai':.80,
               'static_hearts':.65,'seaside_reverie':.80,'arcade_cabinet':.75}.get(id,.85)
    if native_ends:
        with Image.open(BASE/'native-premium-v1'/(id+'.png')) as master:
            ratios=[]
            for cell in (4,5):
                x=cell%4;y=cell//4
                sprite=master.crop((x*master.width//4,y*master.height//4,(x+1)*master.width//4,(y+1)*master.height//4))
                bound=sprite.getchannel('A').point(lambda a:255 if a>=(222 if id=='paper_district' else 96) else 0).getbbox()
                if bound:ratios.append((bound[2]-bound[0])/(bound[3]-bound[1]))
            end_ratio=max(.65,min(1.1,max(ratios,default=.85)))
    if integrated:
        end_ratio=max(.65,min(1.1,(dock_box[2]-dock_box[0])/(dock_box[3]-dock_box[1])*.12))
    records.append(dict(id=id,compass=rel(compass) if compass else '',compass_aspect=cw/ch,compass_crop=compass_box,
                        material=rel(material),material_crop=material_box,
                        material_average=average,
                        dark_patch=dark_patch,light_patch=light_patch,
                        dock_illustrated=integrated or id in refresh|packs|set(atlas),integrated_dock=integrated,
                        dock_end_art=native_ends,dock_end_ratio=end_ratio,
                        dock=rel(dock),dock_crop=crop(dock,dock_box),
                        roof=profile[0],floor=profile[1],curved=profile[2]))

lines=['/** Original theme artwork bindings. Generated by restore-original-art.py. LGPL-2.1-only. */',
       '#pragma once','#include <array>','#include <string_view>','namespace AeloNativeOriginals {',
       'struct Art { const char* id;const char* compass;float compassAspect;std::array<int,4> compassCrop;const char* material;std::array<int,4> materialCrop;const char* dock;std::array<int,4> dockCrop;std::array<int,11> roof,floor;bool curved,dockIllustrated,nativeDockEnds,integratedDock;float dockEndRatio; };',
       'inline constexpr std::array originals{']
for row in records:
    integers=lambda values:'{'+','.join(map(str,values))+'}'
    lines.append('    Art{'+','.join((json.dumps(row['id']),json.dumps(row['compass']),f'{row["compass_aspect"]:.8f}f',
                 integers(row['compass_crop']),json.dumps(row['material']),integers(row['material_crop']),json.dumps(row['dock']),integers(row['dock_crop']),
                 integers(row['roof']),integers(row['floor']),'true' if row['curved'] else 'false',
                 'true' if row['dock_illustrated'] else 'false',
                 'true' if row['dock_end_art'] else 'false',
                 'true' if row['integrated_dock'] else 'false',f'{row["dock_end_ratio"]:.8f}f'))+'},')
lines+=['};','inline const Art* find(std::string_view id) { for(const auto& art:originals)if(id==art.id)return &art;return nullptr; }','}']
(ROOT/'source/indra/llui/llaelonativeoriginals.h').write_text('\n'.join(lines)+'\n',encoding='utf-8')
(HERE/'original-art-bindings.json').write_text(json.dumps(dict(themes=records,copies=copies),indent=2)+'\n',encoding='utf-8')
print(f'Bound {len(records)} original themes; copied {len(copies)} exact PNGs. No build or image edit.')
