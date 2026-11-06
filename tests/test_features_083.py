"""Run with Python and g++; structural/policy checks, not a native viewer test."""
from pathlib import Path
import xml.etree.ElementTree as E,subprocess,tempfile
r=Path(__file__).resolve().parents[1]/'source'
old=E.parse(Path(__file__).parent/'fixtures/lighting_before_083.xml').getroot()
new=E.parse(r/'indra/newview/skins/default/xui/en/floater_adjust_environment.xml').getroot()
controls={'slider','color_swatch','texture_picker','sun_moon_trackball','check_box','button'}
a={x.get('name'):x for x in old.iter() if x.tag in controls};b={x.get('name'):x for x in new.iter() if x.tag in controls};assert a.keys()==b.keys()
ignore={'left','right','top','bottom','left_delta','right_delta','top_delta','bottom_delta','top_pad','left_pad','follows','width','height','layout'}
for name,x in a.items():
 for k,v in x.attrib.items():
  if k not in ignore and not(name=='btn_reset' and k=='label'):assert b[name].get(k)==v,(name,k)
for parent in new.iter():
 for x in parent:
  if x.get('left') and x.get('width') and parent.get('width'):assert int(x.get('left'))+int(x.get('width'))<=int(parent.get('width'))
  if x.get('top') and x.get('height') and parent.get('height'):assert int(x.get('top'))+int(x.get('height'))<=int(parent.get('height'))
root=E.parse(r/'indra/newview/app_settings/settings.xml').getroot();keys=[e.text for e in root.find('map').findall('key')];assert len(keys)==len(set(keys))
for name in ['floater_aelo_acoustics.xml','menu_viewer.xml']:E.parse(r/'indra/newview/skins/default/xui/en'/name)
policy=r/'indra/newview/llaurexaaopolicy.h'
cpp=f'''#include "{policy.as_posix()}"
#include <cassert>
int main(){{
 for(auto state:{{"Standing","Walking","Running","Flying","Hovering"}}){{
  assert(AurexaAO::recover(state,true,0,3.f));assert(AurexaAO::recover(state,true,2,3.f));
  assert(!AurexaAO::recover(state,true,3,100.f));assert(!AurexaAO::recover(state,false,0,100.f));
  assert(!AurexaAO::recover(state,true,0,2.f));
 }}
 for(auto state:{{"Sitting","Ground sitting","Landing","Jumping","Pre-jump","Unknown"}})assert(!AurexaAO::recover(state,true,0,100.f));
 assert(AurexaAO::chooseState({{"Walking"}},true,false,false).empty());
 assert(AurexaAO::chooseState({{"Standing"}},false,false,true).empty());
 assert(AurexaAO::chooseState({{}},false,false,false).empty());
}}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'test.cpp').write_text(cpp);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
print('PASS AO recovery bounds/ownership/state exclusions;',len(a),'lighting controls, ranges and bounds; settings/XML')
