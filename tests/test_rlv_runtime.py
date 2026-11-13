"""Execute the production RLV dispatcher with deterministic viewer boundary stubs."""
from pathlib import Path
import os,sys,tempfile,subprocess
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
s=(repo/'indra/newview/llaurexarlv.cpp').read_text();body=s[s.index('namespace {'):s.index('bool LLFloaterAurexaRLV::postBuild()')]
pre=r'''
#include "llaurexarlvpolicy.h"
#include <cassert>
#include <functional>
#include <sstream>
#include <iostream>
using S32=int;using U32=unsigned;using F64=double;
struct LLSD
{
 std::map<std::string, LLSD> fields;
 bool flag=false;
 LLSD()=default;
 LLSD(bool value):flag(value){}
 LLSD(const std::string&){}
 bool has(const std::string& key)const{return fields.count(key)!=0;}
 LLSD& operator[](const std::string& key){return fields[key];}
 LLSD operator[](const std::string& key)const{auto it=fields.find(key);return it==fields.end()?LLSD{}:it->second;}
 bool asBoolean()const{return flag;}
 size_t size()const{return fields.size();}
};
namespace boost { namespace signals2 { struct connection { bool live=false; bool connected(){return live;} }; } }
struct LLUUID {
 std::string v; LLUUID(std::string s=""):v(s){} bool isNull()const{return v.empty();}
 std::string asString()const{return v;} bool operator!=(const LLUUID& other)const{return v!=other.v;}
 bool operator<(const LLUUID& other)const{return v<other.v;}
 static bool validate(const std::string& s){return s.size()==36;}
};
namespace LLStringUtil { void stripNonprintable(std::string&){} void trim(std::string&){} }
std::string utf8str_truncate(const std::string& s,size_t length){return s.substr(0,length);}
struct LLControlVariable;
struct Signal { std::function<void(LLControlVariable*,const LLSD&,const LLSD&)> f; template<class F> auto connect(F fn){f=fn;return boost::signals2::connection{true};} };
struct LLControlVariable { Signal signal;Signal* getSignal(){return &signal;} };
struct Settings {
 bool on=false,present=true,safety=true,trust=false;LLControlVariable control;
 LLControlVariable* getControl(const char*){return present?&control:nullptr;}
 bool getBOOL(const std::string& key){return key=="AeloRLVSafety"?safety:key=="AeloRLVTrustControls"?trust:on;}
 std::string getString(const char*){return "/rlv-release";}
 void set(bool v){bool old=on;on=v;if(old!=v&&control.signal.f) control.signal.f(&control,v,old);}
 void setBOOL(const char*,bool v){set(v);}
} gSavedSettings;
struct AccountSettings {
 LLSD trusted;bool consent=false;
 bool getBOOL(const char*)const{return consent;}
 void setBOOL(const char*,bool value){consent=value;}
 LLSD getLLSD(const char*)const{return trusted;}
 void setLLSD(const char*,const LLSD& value){trusted=value;}
} gSavedPerAccountSettings;
struct Agent { LLUUID id{"resident"},session{"session1"};bool flying=true;int region=1;const LLUUID& getID(){return id;} const LLUUID& getSessionID(){return session;} int* getRegion(){return region?&region:nullptr;} void setFlying(bool f){flying=f;} } gAgent;
struct LLFrameTimer { static double now;static double getElapsedSeconds(){return now;} };double LLFrameTimer::now=100;
enum EChatType { CHAT_TYPE_NORMAL };
std::vector<std::pair<int,std::string>> sent;
void send_chat_from_viewer(const std::string& s,EChatType,int c){sent.emplace_back(c,s);}
namespace AurexaRLV {
 void reset();bool enabled();bool blocked(const char*);bool active();bool release();
 void requestEnabled(bool);
 bool consumeSafeword(const std::string&);void forget(const LLUUID&);
 bool receive(const LLUUID&,const LLUUID&,const std::string&,const std::string& name="Fixture object");
}
namespace LLNotificationsUtil {
 using Response=std::function<bool(const LLSD&,const LLSD&)>;
 std::vector<Response> prompts;
 int option=0;
 void add(const char*,const LLSD&,const LLSD&,Response callback){prompts.push_back(std::move(callback));}
 int getSelectedOption(const LLSD&,const LLSD&){return option;}
 void choose(int value)
 {
  option=value;
  const auto callback=prompts.back();
  prompts.pop_back();
  callback(LLSD(), LLSD());
 }
}
'''
post=r'''
int main(){
 using namespace AurexaRLV;LLUUID a{"a"},b{"b"};
 gSavedSettings.present=false;assert(!enabled());gSavedSettings.present=true;
 assert(!receive(a,gAgent.id,"@unsit=n"));gSavedSettings.set(true);
 assert(!receive(a,LLUUID("stranger"),"@unsit=n"));assert(!receive(LLUUID{},gAgent.id,"@unsit=n"));
 assert(!receive(a,gAgent.id,"normal message"));assert(!blocked("unsit"));
 using AurexaRLVPolicy::Effect;
 assert(AurexaRLVPolicy::effect(AurexaRLVPolicy::parse("unsit=add"))==Effect::Restrict);
 assert(AurexaRLVPolicy::effect(AurexaRLVPolicy::parse("clear=unsit"))==Effect::Release);
 assert(AurexaRLVPolicy::effect(AurexaRLVPolicy::parse("getstatus=123"))==Effect::None);
 assert(AurexaRLVPolicy::effect(AurexaRLVPolicy::parse("unknown=n"))==Effect::None);
 receive(a,gAgent.id,"@unsit=n,fly=n");assert(blocked("unsit")&&!gAgent.flying);
 receive(b,gAgent.id,"@unsit=n");receive(a,gAgent.id,"@clear");assert(blocked("unsit"));assert(!blocked("fly"));
 receive(b,gAgent.id,"@getstatus=45");assert(sent.back()==std::make_pair(45,std::string("/unsit")));
 receive(a,gAgent.id,"@getstatusall:unsit;#=-45");assert(sent.back()==std::make_pair(-45,std::string("#unsit")));
 forget(b);assert(!blocked("unsit"));
 receive(a,gAgent.id,"@tploc=n,badcommand=n,fly=n");assert(blocked("tploc")&&blocked("fly"));assert(context().result.find("Unsupported")!=std::string::npos);
 receive(a,gAgent.id,"@clear=tp");assert(!blocked("tploc")&&blocked("fly"));
 gSavedSettings.set(false);gSavedSettings.set(true);assert(!blocked("fly"));
 receive(a,gAgent.id,"@unsit=n");gAgent.session=LLUUID("session2");assert(!blocked("unsit"));
 size_t n=sent.size();receive(a,gAgent.id,"@versionnum=0");assert(sent.size()==n);
 receive(a,gAgent.id,"@versionnum=44");assert(sent.back().second=="0");
 receive(a,gAgent.id,"@versionnew=44");assert(sent.back().second.find("not full")!=std::string::npos);
 receive(a,gAgent.id,"@getcommand:tpl;add;|=-45");assert(sent.back()==std::make_pair(-45,std::string("tplm|tploc|tplure")));
 receive(a,gAgent.id,"@getcommand:version;reply=44");assert(sent.back().second=="version;versionnew;versionnum");
 receive(a,gAgent.id,"@getcommand:fly;force=44");assert(sent.back().second.empty());
 n=sent.size();receive(a,gAgent.id,"@getcommand:fly;invalid=44");assert(sent.size()==n);
 receive(a,gAgent.id,"@"+std::string(5000,'a'));assert(!blocked("fly"));
 sent.clear();LLFrameTimer::now+=2;
 for(int i=0;i<200;i++) { receive(a,gAgent.id,"@getstatus=45"); }
 assert(sent.size()==16);
 gSavedSettings.set(false);assert(!receive(a,gAgent.id,"@getstatus=45"));assert(sent.size()==16);
 gSavedSettings.set(true);
 receive(a,gAgent.id,"@sendchat=n","Fixture restraint");
 assert(active()&&context().names.at("a")=="Fixture restraint");
 assert(!consumeSafeword("please /rlv-release")&&blocked("sendchat"));
 gSavedSettings.safety=false;assert(!consumeSafeword("/rlv-release")&&blocked("sendchat"));
 gSavedSettings.safety=true;assert(consumeSafeword("/rlv-release"));
 assert(!enabled()&&!active()&&context().names.empty());
 assert(!receive(a,gAgent.id,"@sendchat=n")&&sent.size()==16);
 gSavedSettings.trust=true;
 requestEnabled(true);
 assert(!enabled()&&LLNotificationsUtil::prompts.size()==1);
 LLNotificationsUtil::choose(1);
 assert(!enabled()&&!gSavedPerAccountSettings.consent);
 requestEnabled(true);LLNotificationsUtil::choose(0);
 assert(enabled()&&gSavedPerAccountSettings.consent);
 receive(a,gAgent.id,"@fly=n");
 assert(!blocked("fly")&&LLNotificationsUtil::prompts.size()==1);
 LLNotificationsUtil::choose(0);
 assert(blocked("fly"));
 forget(a);assert(!blocked("fly"));
 LLFrameTimer::now+=3;
 receive(a,gAgent.id,"@fly=n");
 receive(a,gAgent.id,"@clear");
 LLNotificationsUtil::choose(1);
 assert(!blocked("fly")&&!gSavedPerAccountSettings.trusted.has("a"));
 LLFrameTimer::now+=3;
 receive(a,gAgent.id,"@fly=n");
 LLNotificationsUtil::choose(2);
 assert(!blocked("fly")&&gSavedPerAccountSettings.trusted.has("a"));
 receive(a,gAgent.id,"@fly=n");assert(!blocked("fly")&&LLNotificationsUtil::prompts.empty());
 LLFrameTimer::now+=3;
 receive(b,gAgent.id,"@unsit=n");
 gAgent.session=LLUUID("session3");LLNotificationsUtil::choose(1);
 assert(!blocked("unsit")&&!gSavedPerAccountSettings.trusted.has("b"));
 std::cout<<"PASS actual dispatcher: off switch, sender authorization, multiple sources, clear/filter, queries, negative channels, destruction, session reset, honest capabilities and reply limiting.\n";
}
'''
if os.name == 'nt':
 from test_contact_ui_083 import compile_run
 compile_run((pre+body+post).replace('"llaurexarlvpolicy.h"', '"'+(repo/'indra/newview/llaurexarlvpolicy.h').as_posix()+'"'))
else:
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'test.cpp';p.write_text(pre+body+post);exe=Path(td)/'test'
  subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-I'+str(repo/'indra/newview'),str(p),'-o',str(exe)],check=True)
  subprocess.run([str(exe)],check=True)
