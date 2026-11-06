"""Run the actual alpha response branch against LLCore's dual-code semantics."""
from pathlib import Path
import tempfile,subprocess
R=Path(__file__).resolve().parents[1]
s=(R/'source/indra/newview/llaurexaalpha.cpp').read_text();start=s.index('  checking=false;',s.index('void request('));end=s.index('\n });',start);branch=s[start:end]
stub=r'''
#include <map>
#include <string>
#include <cassert>
struct LLSD{std::map<std::string,LLSD> m;std::string text;bool flag=false;LLSD&operator[](const std::string&k){return m[k];}const LLSD&operator[](const std::string&k)const{static LLSD empty;auto i=m.find(k);return i==m.end()?empty:i->second;}bool asBoolean()const{return flag;}std::string asString()const{return text;}bool has(const std::string&k)const{return m.count(k);}void erase(const std::string&k){m.erase(k);}LLSD&operator=(double){return *this;}};
// HttpStatus(int http_status) stores the HTTP number in mType and HE_SUCCESS=0
// or HE_REPLY_ERROR in mStatus. Transport errors use a non-HTTP type.
struct Status{int type,status;int getType()const{return type;}int getStatus()const{return status;}explicit operator bool()const{return status==0;}};
bool checking=true,allowed=false,prompted=false;std::string message;LLSD cache;int saves=0,prompts=0;
bool validLease(const LLSD&x){return x["valid"].asBoolean();}void save(){++saves;}
struct LLDate{static LLDate now(){return {};}double secondsSinceEpoch(){return 1000.;}};
struct LLFloaterReg{static void showInstance(const char*){++prompts;}};
void response(Status code,LLSD result){
'''
main=r'''
}
void reset(){checking=true;allowed=false;prompted=false;message.clear();cache=LLSD();saves=0;prompts=0;}
int main(){
 LLSD good;good["lease"]["valid"].flag=true;
 reset();response({200,0},good);assert(allowed&&!checking&&saves==1&&prompts==0&&message.find("not required")!=std::string::npos);
 reset();good["required"].flag=true;good["session"].text="refresh";response({200,0},good);assert(allowed&&cache["session"].asString()=="refresh");
 reset();LLSD needs;needs["needs_key"].flag=true;response({200,0},needs);assert(!allowed&&prompts==1);
 reset();response({200,0},LLSD());assert(!allowed&&message.find("verified")!=std::string::npos);
 for(int status:{401,403,409}){reset();cache["lease"]["valid"].flag=true;cache["session"].text="old";response({status,1},LLSD());assert(!allowed&&!cache.has("lease")&&!cache.has("session")&&prompts==1);}
 reset();cache["lease"]["valid"].flag=true;response({503,1},LLSD());assert(allowed&&prompts==0);
 reset();response({503,1},LLSD());assert(!allowed&&prompts==1);
 reset();response({1,28},LLSD());assert(!allowed&&prompts==1);
 reset();cache["lease"]["valid"].flag=true;response({1,28},LLSD());assert(allowed);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(stub+branch+main);subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 # Ensure this regression would have caught the shipped 0.71 bug.
 (p/'old.cpp').write_text(stub+branch.replace('code.getType()','code.getStatus()')+main);subprocess.run(['g++','-std=c++17',str(p/'old.cpp'),'-o',str(p/'old')],check=True)
 old=subprocess.run([str(p/'old')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);assert old.returncode!=0
print('PASS actual response branch: alpha off/on, missing key, bad lease, 401/403/409, server/transport failure and offline grace. Old code fails this regression.')
