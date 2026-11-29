"""Mock-backed checks of the actual ray/filter functions; no OpenAL device needed."""
from pathlib import Path
import subprocess,tempfile
r=Path(__file__).resolve().parents[1]/'source'
h=(r/'indra/newview/llaeloocclusion.h').read_text();h='\n'.join(x for x in h.splitlines() if not x.startswith('#include "') and x!='#pragma once')
prefix=r'''
#include <algorithm>
#include <cmath>
#include <cassert>
#include <string>
#include <map>
#include <array>
using F32=float;using F64=double;using S32=int;using LLUUID=int;
template<class T>T llclamp(T v,T a,T b){return std::clamp(v,a,b);}
struct LLVector3{float mV[3];LLVector3(float x=0,float y=0,float z=0):mV{x,y,z}{} float normalize(){float n=std::sqrt((*this)*(*this));if(n)for(auto&v:mV)v/=n;return n;} LLVector3 operator-(LLVector3 b)const{return {mV[0]-b.mV[0],mV[1]-b.mV[1],mV[2]-b.mV[2]};} LLVector3 operator+(LLVector3 b)const{return{mV[0]+b.mV[0],mV[1]+b.mV[1],mV[2]+b.mV[2]};} LLVector3 operator*(float f)const{return{mV[0]*f,mV[1]*f,mV[2]*f};} float operator*(LLVector3 b)const{return mV[0]*b.mV[0]+mV[1]*b.mV[1]+mV[2]*b.mV[2];} void setVec(const float*p){std::copy(p,p+3,mV);} void operator+=(LLVector3 b){*this=*this+b;} LLVector3 operator%(LLVector3 b)const{return{mV[1]*b.mV[2]-mV[2]*b.mV[1],mV[2]*b.mV[0]-mV[0]*b.mV[2],mV[0]*b.mV[1]-mV[1]*b.mV[0]};} static const LLVector3 z_axis,x_axis;};
const LLVector3 LLVector3::z_axis(0,0,1),LLVector3::x_axis(1,0,0);
struct LLVector4a{float v[4]{};void load3(const float*p){std::copy(p,p+3,v);} const float*getF32ptr(){return v;}};
float clockNow=0;
struct LLFrameTimer{static double getElapsedSeconds(){return clockNow;}};
struct Obj{bool avatar=false,attachment=false;int id=999;bool isAvatar(){return avatar;}bool isAttachment(){return attachment;}int getID(){return id;}LLVector3 getPositionAgent(){return{10,0,0};}LLVector3 getScale(){return{3,.2f,3};}Obj*getRootEdit(){return this;}} wall,person{true,false,123};
namespace AurexaTools{inline bool hideObject(Obj*){return false;}}
struct Pipeline{int calls=0;bool blocked=false,skipAvatar=false;Obj*lineSegmentIntersectInWorld(const LLVector4a&,const LLVector4a&,bool,bool,bool,bool,int*,void*,void*,LLVector4a*hit){++calls;float p[3]={2,0,0};hit->load3(p);if(skipAvatar){skipAvatar=false;return &person;}return blocked?&wall:nullptr;}}gPipeline;
struct Agent{bool getRegion(){return true;}}gAgent;
struct Settings{bool enabled=true;float strength=.7f;bool getBOOL(const char*){return enabled;}float getF32(const char*){return strength;}}gSavedSettings;
struct Objects{Obj*findObject(int){return &person;}}gObjectList;
'''
tests=r'''
int main(){
 LLVector3 ear(0,0,0),source(10,0,0);
 assert(AeloOcclusion::amount(1,source,ear)==0);
 gPipeline.blocked=true;
 for(int i=0;i<30;i++){clockNow+=.1f;AeloOcclusion::amount(1,source,ear);}
 // One wall muffles part of the way; it is not a sealed room.
 {const float one=AeloOcclusion::amount(1,source,ear);assert(one>.5f&&one<.65f);}
 gPipeline.blocked=false;
 for(int i=0;i<30;i++){clockNow+=.1f;AeloOcclusion::amount(1,source,ear);}
 assert(AeloOcclusion::amount(1,source,ear)<.01f);
 gPipeline.blocked=true;gPipeline.skipAvatar=true;clockNow+=.3f;
 assert(AeloOcclusion::amount(2,source,ear)>0);
 clockNow+=.3f;int before=gPipeline.calls;
 for(int i=10;i<100;i++)AeloOcclusion::amount(i,source,ear);
 assert(gPipeline.calls-before<=24);
 gSavedSettings.enabled=false;assert(AeloOcclusion::voiceFactor(123,ear)==1.f);
 gSavedSettings.enabled=true;gSavedSettings.strength=0;assert(AeloOcclusion::voiceFactor(123,ear)==1.f);
 clockNow+=1;before=gPipeline.calls;assert(AeloOcclusion::amount(1000,{200,0,0},ear)==0);assert(gPipeline.calls==before);
}
'''
s=(r/'indra/llaudio/llaudioengine_openal.cpp').read_text();method=s[s.index('void LLAudioChannelOpenAL::updateOcclusion()'):s.index('bool LLAudioChannelOpenAL::updateBuffer()')]
filtercpp=r'''
#include <cassert>
#include <algorithm>
#include <cmath>
using F32=float;using ALuint=unsigned;using ALint=int;
constexpr int AL_NONE=0,AL_NO_ERROR=0,AL_DIRECT_FILTER=1,AL_FILTER_NULL=0,AL_FILTER_TYPE=2,AL_FILTER_LOWPASS=3,AL_LOWPASS_GAIN=4,AL_LOWPASS_GAINHF=5;
template<class T>T llclamp(T v,T a,T b){return std::clamp(v,a,b);}
template<class T>T llmax(T a,T b){return std::max(a,b);}
int attached=0;float hf=1;int alGetError(){return 0;}void alSourcei(int,int,int filter){attached=filter;}
struct API{bool available=true;bool ready(){return available;}void gen(int,unsigned*f){*f=7;}void del(int,unsigned*){}void integer(unsigned,int,int){}void scalar(unsigned,int k,float v){if(k==AL_LOWPASS_GAINHF)hf=v;}}api;
API&aeloEFX(){return api;}
struct Source{float amount=0;float getOcclusion(){return amount;}};
struct LLAudioChannelOpenAL{Source*mCurrentSourcep=nullptr;float mOcclusionGain=1;unsigned mOcclusionFilter=0;int mALSource=1;void updateOcclusion();};
'''+method+r'''
int main(){Source source;LLAudioChannelOpenAL c;c.mCurrentSourcep=&source;
 c.updateOcclusion();assert(c.mOcclusionFilter==0&&c.mOcclusionGain==1);
 source.amount=1;c.updateOcclusion();assert(attached==7&&hf<.11f&&c.mOcclusionGain>.61f&&c.mOcclusionGain<.63f);
 source.amount=0;c.updateOcclusion();assert(attached==0&&hf==1&&c.mOcclusionGain==1);
 c.mCurrentSourcep=nullptr;c.updateOcclusion();assert(attached==0&&c.mOcclusionGain==1);
 LLAudioChannelOpenAL fallback;source.amount=1;fallback.mCurrentSourcep=&source;api.available=false;fallback.updateOcclusion();assert(fallback.mOcclusionFilter==0&&fallback.mOcclusionGain<1);
}
'''
with tempfile.TemporaryDirectory() as t:
 for name,code in [('ray',prefix+h+tests),('filter',filtercpp)]:
  p=Path(t);(p/(name+'.cpp')).write_text(code);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/(name+'.cpp')),'-o',str(p/name)],check=True);subprocess.run([str(p/name)],check=True)
print('PASS simulated wall/open path smoothing, avatar skip, ray budget, distance, voice disable/zero strength; OpenAL filtering/reset/fallback')
