"""Compile actual immediate/deferred viewer callbacks against audio boundaries."""
from pathlib import Path
import subprocess,sys,tempfile,re
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
s=(repo/'indra/newview/llappviewer.cpp').read_text()
body='\n'.join(re.search(r'static void '+name+r'\(const LLUUID& uuid\)\n\{.*?\n\}',s,re.S).group() for name in ['ui_audio_callback','deferred_ui_audio_callback'])
pre=r'''
#include <cassert>
#include <iostream>
using LLUUID=int;
struct SoundData{LLUUID id,owner;float gain;int type;SoundData(LLUUID i,LLUUID o,float g,int t):id(i),owner(o),gain(g),type(t){}};
struct Agent{LLUUID getID(){return 5;}}gAgent;
int prepared=0,triggered=0,queued=0;bool available=true;
namespace AurexaAudio {bool prepareClick(LLUUID id){assert(id==7);++prepared;return available;}}
struct LLAudioEngine {enum{AUDIO_TYPE_UI=3};void triggerSound(const SoundData&d){assert(d.id==7 && d.type==3 && d.gain==1.f);++triggered;}}engine;
LLAudioEngine*gAudiop=&engine;
struct LLDeferredSounds{static LLDeferredSounds&instance(){static LLDeferredSounds s;return s;}void deferSound(const SoundData&d){assert(d.id==7 && d.type==3);++queued;}};
'''
post=r'''
int main(){
 gAudiop=nullptr;ui_audio_callback(7);deferred_ui_audio_callback(7);assert(prepared==0);
 gAudiop=&engine;available=false;ui_audio_callback(7);deferred_ui_audio_callback(7);assert(prepared==2 && triggered==0 && queued==0);
 available=true;ui_audio_callback(7);deferred_ui_audio_callback(7);assert(prepared==4 && triggered==1 && queued==1);
 std::cout<<"PASS actual immediate/deferred UI callbacks prepare local clicks and reject unavailable audio.\n";
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(pre+body+post)
 subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
