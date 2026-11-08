"""Compile production motion/lease routines with small UI/data stubs."""
from pathlib import Path
import unittest,tempfile,subprocess,shutil,time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
R=Path(__file__).resolve().parents[1]/'source/indra'
class NativeChecks(unittest.TestCase):
 def test_looping_native_draws_and_reduced_motion(self):
  stub=r'''
#pragma once
#include <string>
#include <cmath>
#include <algorithm>
#include <memory>
using F32=float;using S32=int;
template<class T>T llmin(T a,T b){return std::min(a,b);}template<class T>T llmax(T a,T b){return std::max(a,b);}template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}inline int ll_round(float f){return int(std::round(f));}
struct LLRect{int mLeft,mTop,mRight,mBottom;LLRect(int a=0,int b=0,int c=0,int d=0):mLeft(a),mTop(b),mRight(c),mBottom(d){}int getWidth()const{return mRight-mLeft;}int getHeight()const{return mTop-mBottom;}void stretch(int d){mLeft-=d;mRight+=d;mBottom-=d;mTop+=d;}};
struct LLColor4{float mV[4];LLColor4(float r=1,float g=1,float b=1,float a=1):mV{r,g,b,a}{}LLColor4 operator%(float f)const{return {mV[0],mV[1],mV[2],mV[3]*f};}static const LLColor4 white;};inline const LLColor4 LLColor4::white{};
inline double signature=0;inline int calls=0;
inline void record(const LLRect&r,const LLColor4&c){++calls;signature=std::fmod(signature*1.17+r.mLeft*.13+r.mTop*.31+r.mRight*.47+r.mBottom*.73+c.mV[3],10000000.);}
struct LLRectf{float mLeft,mTop,mRight,mBottom;LLRectf(float a=0,float b=1,float c=1,float d=0):mLeft(a),mTop(b),mRight(c),mBottom(d){}};
struct LLUIImage{LLRectf clip;const LLRectf& getClipRegion()const{return clip;}void setClipRegion(const LLRectf& r){clip=r;}void draw(const LLRect&r,const LLColor4&c){record(r,c);}};using LLUIImagePtr=std::shared_ptr<LLUIImage>;
struct LLUI{static LLUIImagePtr getUIImage(const std::string&){static auto p=std::make_shared<LLUIImage>();return p;}};
inline void gl_rect_2d(const LLRect&r,const LLColor4&c,bool=true){record(r,c);}
inline void gl_line_2d(int a,int b,int c,int d,const LLColor4&v){record(LLRect(a,b,c,d),v);}
inline void gl_triangle_2d(int a,int b,int c,int d,int e,int f,const LLColor4&v,bool){record(LLRect(a,b,c,d),v);record(LLRect(c,d,e,f),v);}
'''
  main=r'''
#include "llaurexapremium.h"
#include <cassert>
int main(){for(const std::string s:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse"}){
 auto sample=[&](float t,bool motion){signature=0;calls=0;AurexaPremium::buttonAccent(s,LLRect(0,32,140,0),t,motion,1);AurexaPremium::dockAccent(s,LLRect(0,48,48,0),t,motion,true,1);AurexaPremium::frame(s,LLRect(0,820,800,0),t,motion,1);assert(calls<300);return signature;};
 const double a=sample(1,true),b=sample(2,true),c=sample(8,true);assert(a!=b&&b!=c);assert(sample(1,false)==sample(8,false));
}}
'''
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'stub.h').write_text(stub)
   for n in ['llui.h','lluiimage.h','llrender2dutils.h']:(p/n).write_text('#include "stub.h"\n')
   shutil.copyfile(R/'llui/llaurexapremium.h',p/'llaurexapremium.h');shutil.copyfile(R/'llui/llaurexaatelier.h',p/'llaurexaatelier.h');shutil.copyfile(R/'llui/llaelomoonveil.h',p/'llaelomoonveil.h');shutil.copyfile(R/'llui/llaurexarpstyle.h',p/'llaurexarpstyle.h');shutil.copyfile(R/'llui/llaelocoastal.h',p/'llaelocoastal.h');shutil.copyfile(R/'llui/llaurexamacos.h',p/'llaurexamacos.h');(p/'test.cpp').write_text(main)
   subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+d,str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_signed_offline_lease_actual_verifier(self):
  code=(R/'newview/llaurexaalpha.cpp').read_text();unhex=code[code.index('bool unhex('):code.index('void save()')];verify=code[code.index('bool validLease('):code.index('void request(')]
  stub=r'''
#include <openssl/evp.h>
#include <array>
#include <string>
#include <vector>
#include <map>
#include <sstream>
#include <fstream>
#include <iostream>
using F64=double;
struct Value{std::string s;std::string asString()const{return s;}double asReal()const{return s.empty()?0:std::stod(s);}};
struct LLSD{std::map<std::string,Value> m;const Value&operator[](const std::string&k)const{return m.at(k);}Value&operator[](const std::string&k){return m[k];}};
static double now;struct LLDate{static LLDate now(){return {};}double secondsSinceEpoch(){return ::now;}};
static std::string device;static LLSD cache;
'''
  main=r'''
int main(int argc,char**argv){if(argc!=8)return 2;std::ifstream f(argv[1]);std::stringstream b;b<<f.rdbuf();LLSD lease;lease["payload"].s=b.str();lease["public_key"].s=argv[2];lease["signature"].s=argv[3];device=argv[4];now=std::stod(argv[5]);cache["last_seen"].s=argv[6];return validLease(lease)==(std::string(argv[7])=="1")?0:1;}
'''
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'test.cpp').write_text(stub+unhex+verify+main);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-lcrypto','-o',str(p/'test')],check=True)
   key=Ed25519PrivateKey.generate();pub=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex();now=int(time.time());dev='d'*64
   def check(payload,expected,device=dev,clock=now,last=now,tamper=False):
    sig=key.sign(payload.encode()).hex();(p/'lease').write_text(payload+'x' if tamper else payload);subprocess.run([str(p/'test'),str(p/'lease'),pub,sig,device,str(clock),str(last),'1' if expected else '0'],check=True)
   payload=f'aurexa-alpha-v1\n{dev}\nkeyid\n{now}\n{now+172800}\nlicensed\n'
   check(payload,True);check(payload,False,tamper=True);check(payload,False,device='e'*64);check(payload,False,clock=now+172800);check(payload,False,last=now+500);check(payload.replace(str(now+172800),str(now+172801)),False)
 def test_idle_animation_draw_order_and_login_gates(self):
  code=(R/'llui/llbutton.cpp').read_text();start=code.index('AurexaPremium::buttonAccent');self.assertLess(start,code.index('// let overlay image and text play well together'));self.assertNotIn('(mNeedsHighlight || selected)',code[code.rfind('if (',0,start):start])
  self.assertIn('if (!AurexaAlpha::allowLogin())',(R/'newview/llstartup.cpp').read_text());self.assertIn('if (!AurexaAlpha::allowLogin())',(R/'newview/llpanellogin.cpp').read_text())
if __name__=='__main__':unittest.main()
