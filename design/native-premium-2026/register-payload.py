"""Register only this theme change in source-lock; never stage a checkout."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from aelo_theme_update import digest, replace_file

files=[
    'indra/llui/llaelonativepremium.h','indra/llui/llaelonativeoriginals.h','indra/llui/llaelonativemotion.h','indra/llui/llaeloappearance.h',
    'indra/llui/llaurexaglass.h','indra/llui/llaurexapremium.h','indra/llui/llbutton.cpp','indra/llui/lltooltip.cpp',
    'indra/llwindow/llaelocursors.h','indra/llwindow/llwindowwin32.cpp',
    'indra/llwindow/llwindowmacosx.cpp','indra/llwindow/llwindowmacosx-objc.mm',
    'indra/newview/llaelonativepremium.cpp','indra/newview/llaelonativepremiumloader.h',
    'indra/newview/llaelonativepixels.h','indra/newview/llaelonativecursorpixels.h',
    'indra/newview/llaelohudpack.cpp','indra/newview/llaelohudpack.h',
    'indra/newview/llaurexashop.cpp','indra/newview/llaurexatheme.cpp',
    'indra/newview/llaurexathemepalette.cpp','indra/newview/llrptopbar.cpp',
    'indra/newview/llpanellogin.cpp','indra/newview/llaurexaloginanimation.cpp',
    'indra/newview/llaurexaworkspace.cpp','indra/newview/CMakeLists.txt',
    'indra/newview/rpcreatormode/llrpcreatormode.cpp',
    'indra/newview/llrphudlayout.h',
    'indra/newview/app_settings/settings.xml','indra/newview/app_settings/settings_per_account.xml',
    'indra/newview/app_settings/aurexa_theme_manifests.json',
    'indra/newview/skins/default/textures/textures.xml',
    'indra/newview/tools/generate_aelo_theme_cursors.py','indra/newview/res/aelo_theme_cursors.rc',
]
source=ROOT/'source'
files += [p.relative_to(source).as_posix() for p in (source/'indra/newview/skins/default/textures/aurexa/native-premium-v1').rglob('*.png')]
originals=json.loads((Path(__file__).parent/'original-art-bindings.json').read_bytes())['themes']
for art in originals:
    files += ['indra/newview/skins/default/textures/'+art[part] for part in ('compass','material','dock') if art[part]]
for id in ('chromaforge','lumen_grove','sunstone_relay'):
    files += [p.relative_to(source).as_posix() for p in (source/'indra/newview/res').glob(f'aelo_theme_{id}_*.cur')]
    files += [p.relative_to(source).as_posix() for p in (source/'indra/newview/cursors_mac').glob(f'aelo_{id}_*.png')]
files=sorted(set(files))
pin=ROOT/'source-lock.json'
manifest=json.loads(pin.read_bytes())
target=manifest['prepared_083_themes_sha256']
previous=manifest.setdefault('theme_083_previous_sha256',{})
overlay=manifest['theme_083_overlay']
for name in files:
    path=source/name
    value=digest(path)
    if value is None:raise RuntimeError('Missing payload: '+name)
    old=target.get(name)
    if old and old!=value and old not in previous.setdefault(name,[]):previous[name].append(old)
    if name not in target:overlay[name]=None
    target[name]=value
replace_file(pin,(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n').encode('utf-8'))
(Path(__file__).parent/'payload-files.json').write_text(json.dumps(files,indent=2)+'\n',encoding='utf-8')
print(f'Registered {len(files)} native-theme payloads. No checkout, build or install was changed.')
