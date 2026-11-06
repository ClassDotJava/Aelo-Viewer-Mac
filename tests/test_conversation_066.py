"""Portable tests for the first conversation update; not a native viewer build."""
import subprocess,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'source';NV=SRC/'indra/newview'
class ConversationTests(unittest.TestCase):
 def test_arrival_motion_and_readable_gap(self):
  program=r'''
#include "llaurexaoverhead.h"
#include <cassert>
#include <cmath>
int main(){
 using namespace AurexaChat;
 assert(arrivalOffset(0,true)==0);
 assert(arrivalOffset(.08f,true)==0);
 assert(arrivalOffset(0,false)==10);
 assert(arrivalOffset(.32f,false)==0);
 assert(arrivalOffset(100,false)==0);
 float previous=10;
 for(int i=0;i<=320;++i){float value=arrivalOffset(float(i)/1000.f,false);assert(value<=previous&&value>=0);previous=value;}
 for(float gap:{12.f,18.f,36.f}){
  auto g=overheadLayout(130,20,210,50,gap);
  // Even at peak motion the speech panel does not touch the name badge.
  assert(g.speech_bottom-.35f*arrivalOffset(0,false)-7.f>g.name_height);
 }
}
'''
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'test.cpp').write_text(program)
   subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(NV),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
   subprocess.run([str(p/'test')],check=True)
 def test_window_controls_stay_inside_at_minimum_and_large_sizes(self):
  for filename in ['floater_aurexa_nearby.xml','floater_aurexa_people.xml']:
   root=ET.parse(NV/'skins/default/xui/en'/filename).getroot()
   w,h=int(root.get('width')),int(root.get('height'))
   for width,height in [(int(root.get('min_width')),int(root.get('min_height'))),(w,h),(960,900)]:
    for child in root:
     if child.get('left') is None:continue
     x,y,cw,ch=[int(child.get(k)) for k in ['left','top','width','height']]
     follows=child.get('follows','left|top').split('|')
     if 'all' in follows:follows=['left','right','top','bottom']
     if 'right' in follows:
      if 'left' in follows:cw+=width-w
      else:x+=width-w
     if 'bottom' in follows:
      if 'top' in follows:ch+=height-h
      else:y+=height-h
     self.assertGreaterEqual(x,0,(filename,child.get('name')));self.assertGreaterEqual(y,25)
     self.assertGreater(cw,0);self.assertGreater(ch,0)
     self.assertLessEqual(x+cw,width);self.assertLessEqual(y+ch,height)
 def test_new_settings_and_texture_files_exist(self):
  for filename in ['settings.xml','settings_per_account.xml']:
   root=ET.parse(NV/'app_settings'/filename).getroot().find('map')
   names=[e.text for e in root if e.tag=='key'];self.assertEqual(len(names),len(set(names)))
  textures=ET.parse(NV/'skins/default/textures/textures.xml')
  entries={e.get('name'):e for e in textures.iter('texture')}
  for name in ['AurexaGlassSurface','AurexaConversationBubble','AurexaConversationControl','AurexaConversationHover','AurexaConversationSelected','AurexaConversationDock']:
   self.assertTrue((NV/'skins/default/textures'/entries[name].get('file_name')).is_file())
 def test_chat_mirror_does_not_replace_delivery_or_logging(self):
  code=(NV/'llfloaterimnearbychat.cpp').read_text()
  self.assertIn('if (archive) AurexaConversation::receive(chat);',code)
  self.assertIn('appendMessage(chat, args);',code)
  self.assertIn('LLLogChat::saveHistory',code)
  code=(NV/'llaurexaworkspace.cpp').read_text()
  self.assertIn('chat->sendChatText(text,',code)
if __name__=='__main__':unittest.main()
