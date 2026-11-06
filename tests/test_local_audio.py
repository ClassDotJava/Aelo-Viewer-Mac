"""Exercise production login-audio state transitions without a live audio device."""
from pathlib import Path
import sys, subprocess, tempfile, wave
import numpy as np

repo = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
source = (repo/'indra/newview/llaurexaaudio.cpp').read_text()
body = source[source.index('namespace\n{'):]
pre = r'''
#include "llaurexathemeclicks.h"
#include <string>
#include <map>
#include <set>
#include <algorithm>
#include <cmath>
#include <cassert>
#include <limits>
#include <iostream>
using F32=float; using F64=double;
template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}
struct LLUUID {std::string s;LLUUID(std::string x=""):s(x){}std::string asString()const{return s;}bool operator==(const LLUUID&)const=default;static const LLUUID null;};const LLUUID LLUUID::null{};
enum {STATE_LOGIN_SHOW,STATE_LOGIN_WAIT,STATE_LOGIN_CLEANUP,STATE_STARTED};
struct LLStartUp {static int state;static int getStartupState(){return state;}};int LLStartUp::state=STATE_LOGIN_WAIT;
struct LLFrameTimer {static double now;static double getElapsedSeconds(){return now;}static float getFrameDeltaTimeF32(){return 1.f/60.f;}};double LLFrameTimer::now=100.;
struct Settings {std::map<std::string,bool>b{{"AurexaLoginMusic",true}};std::map<std::string,float>f{{"AurexaLoginMusicVolume",.28f},{"AudioLevelMusic",.5f},{"AudioLevelMaster",.8f},{"AudioLevelUI",.4f}};bool getBOOL(const char*s){return b[s];}float getF32(const char*s){return f[s];}}gSavedSettings;
struct Window {bool active=true;bool getActive(){return active;}}window;Window*gViewerWindow=&window;
enum {LL_PATH_CACHE,LL_PATH_APP_SETTINGS};
std::set<std::string> files{"app/aurexa_audio/aurexa-dawn.wav","app/aurexa_audio/soft-pop.wav"};int copies=0;
struct Dir {std::string getExpandedFilename(int p,const std::string&a,const std::string&b=""){return std::string(p==LL_PATH_CACHE?"cache/":"app/")+a+(b.empty()?"":"/"+b);}bool fileExists(const std::string&p){return files.count(p);}}dir;Dir*gDirUtilp=&dir;
struct LLFile {static bool copy(const std::string&from,const std::string&to){++copies;if(!files.count(from))return false;files.insert(to);return true;}};
struct Data {bool local=false,decoded=false,completed=false;void setHasLocalData(bool b){local=b;}void setHasDecodedData(bool b){decoded=b;}void setHasCompletedDecode(bool b){completed=b;}};
struct LLAudioSource {LLUUID id;float gain;bool loop=false,relative=false,played=false;LLAudioSource(LLUUID i,LLUUID,float g,int):id(i),gain(g){}void setForcedPriority(bool b){relative=b;}void setLoop(bool b){loop=b;}void play(LLUUID){played=true;}float getGain(){return gain;}void setGain(float g){gain=g;}};
struct LLAudioEngine {enum{AUDIO_TYPE_NONE,AUDIO_TYPE_UI};std::map<std::string,LLAudioSource*> sources;Data data;bool muted=true;float master=0,ui=0;int idles=0;LLAudioSource*findAudioSource(const LLUUID&i){auto x=sources.find(i.s);return x==sources.end()?nullptr:x->second;}Data*getAudioData(const LLUUID&){return &data;}void cleanupAudioSource(LLAudioSource*s){sources.erase(s->id.s);delete s;}void addAudioSource(LLAudioSource*s){sources[s->id.s]=s;}void setMasterGain(float g){master=g;}void setSecondaryGain(int,float g){ui=g;}void setMuted(bool b){muted=b;}void idle(){++idles;}}engine;LLAudioEngine*gAudiop=&engine;
namespace AurexaAudio {bool prepareClick(const LLUUID&);void updateLogin();}
'''
post=r'''
int main(){
 using AurexaAudio::updateLogin;
 updateLogin();assert(engine.sources.size()==1);auto*s=engine.sources.begin()->second;
 assert(s->loop&&s->relative&&s->played&&s->gain>0&&s->gain<.14f);
 for(int i=0;i<300;i++){LLFrameTimer::now+=1./60.;updateLogin();}
 assert(engine.sources.size()==1&&std::abs(s->gain-.14f)<.00001f&&copies==1&&!engine.muted);
 gSavedSettings.b["MuteMusic"]=true;updateLogin();assert(engine.sources.empty());
 gSavedSettings.b["MuteMusic"]=false;updateLogin();assert(engine.sources.size()==1);
 gSavedSettings.b["AurexaLoginMusic"]=false;updateLogin();assert(engine.sources.empty());
 gSavedSettings.b["AurexaLoginMusic"]=true;updateLogin();assert(engine.sources.size()==1);
 gSavedSettings.b["MuteWhenMinimized"]=true;window.active=false;updateLogin();assert(engine.sources.empty()&&engine.muted);
 window.active=true;updateLogin();assert(engine.sources.size()==1);
 gSavedSettings.b["MuteAudio"]=true;updateLogin();assert(engine.sources.empty()&&engine.muted);
 gSavedSettings.b["MuteAudio"]=false;updateLogin();assert(engine.sources.size()==1);
 LLStartUp::state=STATE_LOGIN_CLEANUP;updateLogin();assert(engine.sources.empty());
 LLStartUp::state=STATE_STARTED;int n=engine.idles;updateLogin();assert(engine.idles==n&&engine.sources.empty());
 LLStartUp::state=STATE_LOGIN_WAIT;updateLogin();assert(engine.sources.size()==1);
 gSavedSettings.f["AurexaLoginMusicVolume"]=std::numeric_limits<float>::quiet_NaN();updateLogin();assert(engine.sources.empty());
 assert(AurexaAudio::prepareClick(LLUUID("grid-sound")));assert(copies==1);
 assert(AurexaAudio::prepareClick(clickID));assert(copies==2);assert(AurexaAudio::prepareClick(clickID));assert(copies==2);
 files.erase("cache/"+clickID.s+".dsf");files.erase("app/aurexa_audio/soft-pop.wav");assert(!AurexaAudio::prepareClick(clickID));
 for(const auto& sound:AurexaThemeClicks::sounds){
  LLUUID id(sound.uuid);files.insert(std::string("app/aurexa_audio/")+sound.file);
  int before=copies;assert(AurexaAudio::prepareClick(id)&&copies==before+1);
  engine.data={};assert(AurexaAudio::prepareClick(id)&&copies==before+1);
  assert(engine.data.local&&engine.data.decoded&&engine.data.completed);
  files.erase("cache/"+id.s+".dsf");files.erase(std::string("app/aurexa_audio/")+sound.file);
  assert(!AurexaAudio::prepareClick(id));
 }
 files.erase("cache/"+musicID.s+".dsf");files.erase("app/aurexa_audio/aurexa-dawn.wav");gSavedSettings.f["AurexaLoginMusicVolume"]=.28f;
 updateLogin();assert(engine.sources.empty());
 gAudiop=nullptr;updateLogin();assert(!AurexaAudio::prepareClick(clickID));
 std::cout<<"PASS production audio lifecycle: one loop, fade-in, mute, volume, minimize, login exit, retry and missing local files.\n";
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'audio.cpp';p.write_text(pre+body+post)
    exe=Path(d)/'audio'
    subprocess.run(['g++','-std=c++20','-Werror=float-conversion','-I'+str(repo/'indra/llui'),str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
for name,length,peak in [('aurexa-dawn.wav',48,.49),('soft-pop.wav',.115,.23)]:
    with wave.open(str(repo/'indra/newview/app_settings/aurexa_audio'/name)) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,44100)
        data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768
        assert abs(len(data)/44100-length)<.0001
        assert np.max(np.abs(data))<peak
        assert abs(data[0]-data[-1]) <= np.max(np.abs(np.diff(data))), 'Loop boundary exceeds within-track sample steps'
        boundary_curvature=abs((data[1]-data[0])-(data[0]-data[-1]))
        assert boundary_curvature <= 1.1*np.max(np.abs(np.diff(data,n=2))), 'Abrupt slope at loop boundary'
        assert np.max(np.abs(np.diff(data)))<.08, 'Impulse or discontinuity'
print('PASS PCM formats, durations, peak headroom, no discontinuities at loop/click boundaries.')
