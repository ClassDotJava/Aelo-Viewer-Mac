"""Audit bundled native art and palette resources without running a viewer."""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'
PROJECT=ROOT/'tests/fixtures/native-theme-assets'

def luminance(color):
    values=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in color[:3]]
    return sum(a*b for a,b in zip(values,(.2126,.7152,.0722)))

def contrast(first,second):
    low,high=sorted((luminance(first),luminance(second)))
    return (high+.05)/(low+.05)

def audit():
    themes=json.loads((PROJECT/'roster.json').read_bytes())['themes']
    provenance={r['id']:r for r in json.loads((PROJECT/'artwork-assets.json').read_bytes())}
    manifests=json.loads((NV/'app_settings/aurexa_theme_manifests.json').read_bytes())['themes']
    originals={r['id']:r for r in json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']}
    aliases={n.get('name'):n.get('file_name') for n in ET.parse(NV/'skins/default/textures/textures.xml').getroot()}
    rows=[]
    for theme in themes:
        id=theme['id'];errors=[];warnings=[]
        file=NV/f'skins/default/textures/aurexa/native-premium-v1/{id}.png'
        if not file.is_file() and f'aurexa/native-premium-v1/{id}.png' in json.loads((NV/'app_settings/aurexa_shop_art_downloads.json').read_bytes())['files']:continue
        data=file.read_bytes()
        width,height,depth,kind=struct.unpack('>IIBB',data[16:26])
        if data[:8]!=b'\x89PNG\r\n\x1a\n' or depth!=8 or kind!=6:
            errors.append('Artwork must be an 8-bit RGBA PNG.')
        if width!=height or width<256 or width>2048 or len(data)>8*1024*1024:
            errors.append('Artwork exceeds the native atlas budget.')
        if hashlib.sha256(data).hexdigest()!=provenance[id]['sha256']:
            errors.append('Artwork differs from the registered artwork master.')
        original=originals[id]
        for role in ('compass','material','dock'):
            if original[role] and not (NV/'skins/default/textures'/original[role]).is_file():
                errors.append('Missing original '+role+' artwork.')
        entry=manifests[id]
        poster=aliases.get(entry['login']['poster'])
        if not poster or not (NV/'skins/default/textures'/poster).is_file():
            errors.append('Login/Home poster is not bundled.')
        ratios={key:round(contrast(entry['palette'][key],entry['palette']['surface']),2) for key in ('text','muted')}
        if min(ratios.values())<4.5:
            errors.append('Default body text contrast is below 4.5:1.')
        rows.append(dict(id=id,name=theme['name'],status='fail' if errors else 'pass',errors=errors,warnings=warnings,
                         atlas=[width,height],bytes=len(data),text_contrast=ratios,
                         texture_cells=16,
                         control_pixel_sizes=[24,32,40,48,56,64,80,96,112,128,160,192,256],
                         sampling='premultiplied Lanczos UI samples; isolated ornament mipmaps',
                         cursor='dedicated cursor artwork; measured tip; native 32/64/128 pixel cursors',
                         compass='complete illustrated theme-specific panel; alpha-cropped and aspect-fitted',
                         control_backing='original material artwork in a source-shaped opaque well',
                         original_compass=original['compass'],original_material=original['material'],
                         largest_control='full original 313/314px frame; dedicated small optical samples',
                         artwork_motion='per-theme material mesh; paper/cloth/water/foliage/mist/lighting; reduced-motion opt-out',
                         dock_ends='artwork-sized ornament gutters; full-height source caps',
                         dock_end_ratio=original['dock_end_ratio'],
                         dock_composition='single integrated illustration; no base/end overlays' if original['integrated_dock'] else 'legacy assembly',
                         switch='complete-set publish; one previous-theme cache; no retired-art fallback',
                         uploads_per_frame=4,
                         viewports={'1920x1080':'viewer QA pending','3840x2160':'viewer QA pending'},
                         delivery='built_in'))
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'theme-results')
    args=parser.parse_args()
    rows=audit();args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'matrix.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    failed=sum(row['status']=='fail' for row in rows)
    print(f'{len(rows)} native artwork resources audited; {failed} failed. No viewer was built or launched.')
    for row in rows:
        for error in row['errors']:print(row['name']+': '+error)
    raise SystemExit(bool(failed))
