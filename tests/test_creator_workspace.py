"""Creator gallery and all fourteen detail-page layout contracts."""
from pathlib import Path
import xml.etree.ElementTree as E
import sys
r=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source/indra/newview';root=E.parse(r/'skins/default/xui/en/floater_aurexa_creator.xml').getroot()
gallery=root.find("panel[@name='creator_gallery']");detail=root.find("panel[@name='creator_detail']");assert gallery is not None and detail is not None
nodes={e.get('name'):e for e in detail if e.get('name')};assert nodes['report'].get('max_length')=='262144' and nodes['pattern'].get('default_text')
for i in range(14):
 card=gallery.find(".//panel[@name='tool_card_"+str(i)+"']");assert card is not None
 assert card.find("button[@name='page_"+str(i)+"']") is not None
 assert card.find("button[@name='tool_star_"+str(i)+"']") is not None
 for e in card:
  x,y,w,h=[int(e.get(k)) for k in ['left','top','width','height']];assert x>=0 and y>=0 and x+w<=212 and y+h<=140,e.attrib
for e in nodes.values():
 x,y,w,h=[int(e.get(k)) for k in ['left','top','width','height']];assert x>=0 and y>=25 and x+w<=960 and y+h<=700,e.attrib
optional={'project_name','name_label','saved_names','pattern','pattern_label','alignment','photo_guides','upload_image','upload_model','upload_bulk_mesh','upload_sound','upload_animation'}
for page in range(14):
 visible=set(nodes)-optional-{'instructions_card'}
 if page in [0,5,9]:visible|={'project_name','name_label','saved_names'}
 if page==8:visible|={'pattern','pattern_label'}
 if page==2:visible.add('alignment')
 if page==4:visible.add('photo_guides')
 if page==11:visible-={'action_'+str(i) for i in range(4)};visible|={'upload_image','upload_model','upload_bulk_mesh','upload_sound','upload_animation'}
 names=sorted(visible)
 for i,a in enumerate(names):
  x,y,w,h=[int(nodes[a].get(k)) for k in ['left','top','width','height']]
  for b in names[i+1:]:
   xx,yy,ww,hh=[int(nodes[b].get(k)) for k in ['left','top','width','height']];assert not(x<xx+ww and x+w>xx and y<yy+hh and y+h>yy),(page,a,b)
menu=''.join((r/n).read_text() for n in ['llviewermenufile.cpp','llviewermenu.cpp'] if (r/n).exists())
if not menu:menu=(Path(__file__).parent/'fixtures/native_upload_callbacks_075.txt').read_text()
for name in ['image','model','sound','animation']:
 for callback in nodes['upload_'+name]:assert callback.get('function') in menu,callback.attrib
print('PASS 14 creator cards and detail pages: bounds, non-overlap, native upload bindings, preserved actions.')
