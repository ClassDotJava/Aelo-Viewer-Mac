"""Update native text resources only. Does not prepare or build a viewer."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'source/indra/newview'
PROJECT = Path(__file__).resolve().parent
roster = json.loads((PROJECT / 'roster.json').read_text(encoding='utf-8'))['themes']

def setting(file, name, kind, value, comment):
    text = file.read_text(encoding='utf-8')
    if f'<key>{name}</key>' in text:
        return
    block = (f'    <key>{name}</key>\n    <map>\n'
             f'      <key>Comment</key><string>{comment}</string>\n'
             f'      <key>Persist</key><integer>1</integer>\n'
             f'      <key>Type</key><string>{kind}</string>\n'
             f'      <key>Value</key>{value}\n    </map>\n')
    file.write_text(text.replace('  <map>\n', '  <map>\n'+block, 1), encoding='utf-8')

setting(SRC/'app_settings/settings.xml', 'AeloArchivedHudPack', 'String', '<string />',
        'Previous online theme selection. Pack files remain archived locally.')
setting(SRC/'app_settings/settings_per_account.xml', 'AeloNativeThemeSelection', 'String', '<string />',
        'Built-in theme selected using an original verified shop purchase. Local per account.')
setting(SRC/'app_settings/settings_per_account.xml', 'AeloNativeThemeMigrated', 'Boolean', '<integer>0</integer>',
        'Whether this account selected a native theme or restored a former uploaded theme.')

manifest_file = SRC/'app_settings/aurexa_theme_manifests.json'
manifest = json.loads(manifest_file.read_bytes())
appearance = (ROOT/'source/indra/llui/llaeloappearance.h').read_text(encoding='utf-8')
patterns = {match[0]: [int(color, 16) for color in match[1:]] for match in re.findall(
    r'Theme\{"([a-z_0-9]+)", "[^"]+", 0x([A-F0-9]+), 0x([A-F0-9]+), 0x([A-F0-9]+), 0x([A-F0-9]+), 0x([A-F0-9]+), 0x([A-F0-9]+)', appearance)}
def rgb(value):
    return [round(((value>>shift)&255)/255, 5) for shift in (16, 8, 0)] + [1]
poster = dict(zip(('arcade_cabinet','paper_district','sample_room','night_service','kitty_hotline'),
                 ('AeloArcadeLoginBackdrop','AeloPaperDistrictLoginBackdrop','AeloSampleRoomLoginBackdrop',
                  'AeloNightServiceLoginBackdrop','AeloKittyHotlineLoginBackdrop')))
for theme in roster:
    id = theme['id']
    light = id in ('contact_sheet','cozy_breeze','dreem','sakura_daydream','seaside_reverie')
    colors = patterns[id]
    surface, ink, accent = map(rgb, colors[:3] if light else colors[3:])
    entry = manifest['themes'].setdefault(id, {})
    entry.update(schema_version=1, id=id, premium=True)
    entry.setdefault('button_style', {'family':'arcane','shape':'bevel','detail':3})
    palette = entry.setdefault('palette', {})
    palette.update(surface=surface, text=ink, accent=accent,
                   frame=[round(surface[i]*.6+accent[i]*.4,5) for i in range(3)]+[1],
                   muted=[round(surface[i]*.25+ink[i]*.75,5) for i in range(3)]+[1])
    palette.setdefault('font','SansSerif')
    entry.setdefault('hud', {'frame_style':'organic','fill_style':'smooth'})
    login = entry.setdefault('login', {})
    login['poster'] = poster.get(id, f'AeloNative_{id}_Backdrop' if id in ('chromaforge','lumen_grove','sunstone_relay')
                                else f'AurexaLogin70_{id}_Backdrop')
    login.update(max_fps=15, pause_unfocused=True, static_fallback=True)
manifest_file.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

textures_file = SRC/'skins/default/textures/textures.xml'
textures = textures_file.read_text(encoding='utf-8')
for id in ('chromaforge','lumen_grove','sunstone_relay'):
    name = f'AeloNative_{id}_Backdrop'
    if f'name="{name}"' not in textures:
        textures = textures.replace('<textures version="101">', '<textures version="101">\n'+
            f'  <texture name="{name}" file_name="aurexa/native-premium-v1/{id}-backdrop.png" preload="false" />', 1)
textures_file.write_text(textures, encoding='utf-8')

# Recover records from the parallel batch's append log without throwing away a
# valid record that shares a line with another write. Originals are unchanged.
original_log = PROJECT/'generation.jsonl'
text = original_log.read_text(encoding='utf-8')
decoder = json.JSONDecoder()
recovered = {}
for match in re.finditer(r'\{"id":', text):
    try:
        record, _ = decoder.raw_decode(text[match.start():])
        recovered[record['id']] = record
    except (ValueError, KeyError):
        pass
common = next(iter(recovered.values()))['prompt'].split(' Use case: stylized-concept.',1)[1]
originals = Path.home()/'.codex/generated_images/01a1ae9b-18c8-7a81-ba56-6f9860997904'
sources = {}
for file in originals.glob('exec-*.png'):
    sources.setdefault(hashlib.sha256(file.read_bytes()).hexdigest(), file)
records = []
for theme in roster:
    file = SRC/f'skins/default/textures/aurexa/native-premium-v1/{theme["id"]}.png'
    checksum = hashlib.sha256(file.read_bytes()).hexdigest()
    record = recovered.get(theme['id'])
    if not record:
        record = {'id':theme['id'], 'name':theme['name'], 'tool':'built-in image_gen',
                  'prompt':f'Theme {theme["name"]}. {theme["direction"]} Use case: stylized-concept.'+common,
                  'prompt_note':'Reconstructed from the saved batch spec; original prompt log was incomplete.'}
    record.update(destination=str(file), source=str(sources.get(checksum, record.get('source',''))),
                  sha256=checksum, status='generated')
    records.append(record)
(PROJECT/'artwork-provenance.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(f'Registered {len(roster)} native themes; preserved original generation log and images.')
