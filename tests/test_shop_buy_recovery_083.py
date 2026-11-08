"""Production purchase callbacks with queued HTTP, clock and payment stubs; no grid access."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'

SD=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <functional>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using U64=unsigned long long;using F64=double;
struct LLSD{
 enum Kind{Undefined,Map,String,Integer,Real,Boolean}kind=Undefined;std::map<std::string,LLSD> values;std::string text;double number=0;bool flag=false;
 LLSD()=default;LLSD(const char* s):kind(String),text(s){}LLSD(std::string s):kind(String),text(s){}LLSD(int n):kind(Integer),number(n){}LLSD(bool b):kind(Boolean),flag(b){}
 LLSD& operator[](const std::string& key){kind=Map;return values[key];}const LLSD& operator[](const std::string& key)const{static LLSD empty;auto i=values.find(key);return i==values.end()?empty:i->second;}
 bool has(const std::string& key)const{return values.count(key)!=0;}void erase(const std::string& key){values.erase(key);}bool isUndefined()const{return kind==Undefined;}bool isMap()const{return kind==Map;}bool isInteger()const{return kind==Integer;}
 std::string asString()const{return text;}int asInteger()const{return int(number);}double asReal()const{return number;}bool asBoolean()const{return flag;}
};
'''

class PurchaseRecovery(unittest.TestCase):
 def test_preflight_timeout_late_reply_and_confirmation_lifecycle(self):
  text=(N/'llaurexashopaccount.cpp').read_text(encoding='utf-8')
  a=text.index('struct PurchaseQuote ');helpers=text[a:text.index('std::string key()',a)]
  a=text.index('void AurexaShopAccount::buy(');purchase=text[a:text.index('void AurexaShopAccount::shutdown()',a)]
  a=text.index('void AurexaShopAccount::update(');tick=text[a:text.index(' if(!capsBusy',a)]+'}\n'
  policy(SD+r'''
double clockTime=10,wall=1000;bool region=true,affordable=true,vaultWorks=true,templatePresent=true;int alerts=0,payments=0,connected=0,refreshed=0;
std::string message,origin="https://shop.example",sessionToken="fixture-token";LLSD caps;U64 generation=1;double capAt=0;
struct LLUUID{std::string value;explicit LLUUID(std::string s=""):value(s){}std::string asString()const{return value;}bool isNull()const{return value.empty()||value=="bad";}static LLUUID generateNewID(){return LLUUID("55555555-5555-4555-8555-555555555555");}}avatar("22222222-2222-4222-8222-222222222222");
struct Agent{void* getRegion(){return region?this:nullptr;}}gAgent;
struct Settings{bool getBOOL(const char*){return true;}}gSavedSettings;
struct LLFrameTimer{static double getElapsedSeconds(){return clockTime;}};
struct LLDate{static LLDate now(){return {};}double secondsSinceEpoch()const{return wall;}};
bool identity(U64 revision){return generation==revision;}void ensure(){}
struct Watched{std::string id;std::function<void(LLSD)> done;F64 next=0;bool pending=false;};std::vector<Watched> orders;std::set<std::string> confirming;
std::string key(){return origin+"/"+avatar.asString();}
std::vector<std::function<bool(const LLSD&,const LLSD&)>> dialogs;int choice=1;
namespace LLNotificationsUtil{void add(const char*,const LLSD&){++alerts;}template<class F>void add(const char*,const LLSD&,const LLSD&,F f){dialogs.emplace_back(f);}int getSelectedOption(const LLSD&,const LLSD&){return choice;}}
struct LLNotifications{static LLNotifications& instance(){static LLNotifications n;return n;}bool templateExists(const char*){return templatePresent;}};
namespace LLFloaterReg{void showInstance(const char*){}}
namespace AurexaShopCredentials{std::map<std::string,std::string> saved;std::string get(const std::string& k){return saved[k];}bool put(const std::string& k,const std::string& v){if(!vaultWorks)return false;saved[k]=v;return true;}}
bool can_afford_transaction(int){return affordable;}enum{TRANS_GIFT};void give_money(LLUUID,void*,int,bool,int,const std::string&){++payments;}
struct LLStatusBar{static void sendMoneyBalanceRequest(){}};
namespace AurexaShopAPI{using Done=std::function<void(LLSD)>;struct Request{std::string path;LLSD body;Done done;};std::vector<Request> requests;void request(const std::string&,const std::string& path,const std::string&,LLSD body,Done done){requests.push_back({path,body,done});}}
void reply(int index,LLSD value){auto callback=AurexaShopAPI::requests[index].done;callback(value);}
namespace AurexaShopAccount{void connect(bool){++connected;}void refresh(){++refreshed;}void buy(const std::string&);void payOrder(const LLSD&,bool,std::function<void(LLSD)> done={});void update();}
'''+helpers+purchase+tick+r'''
const std::string item="moonveil_border",service="33333333-3333-4333-8333-333333333333";
LLSD availability(bool available=true){LLSD v;v["version"]=1;v["service_avatar"]=service;v["payments_available"]=available;return v;}
LLSD order(){LLSD v;v["status"]="pending";v["id"]="44444444-4444-4444-8444-444444444444";v["avatar"]=avatar.asString();v["item"]=item;v["payee"]=service;v["amount"]=100;v["reference"]="AELO-"+std::string(24,'a');v["expires_at"]=2000;return v;}
void reset(){++generation;quote=PurchaseQuote();clockTime=10;wall=1000;region=affordable=vaultWorks=templatePresent=true;alerts=payments=connected=refreshed=0;message.clear();sessionToken="fixture-token";orders.clear();confirming.clear();dialogs.clear();AurexaShopAPI::requests.clear();AurexaShopCredentials::saved.clear();}
void start(){AurexaShopAccount::buy(item);assert(AurexaShopAPI::requests.size()==1&&AurexaShopAPI::requests[0].path=="/v1/capabilities");reply(0,availability());assert(AurexaShopAPI::requests.size()==2&&AurexaShopAPI::requests[1].path=="/v1/orders");}
int main(){using namespace AurexaShopAccount;
 reset();buy(item);LLSD selfService=availability();selfService["service_avatar"]=avatar.asString();reply(0,selfService);assert(!quote.busy&&alerts==1&&payments==0&&dialogs.empty()&&AurexaShopAPI::requests.size()==1&&message.find("different buyer avatar")!=std::string::npos);
 reset();caps=availability();caps["service_avatar"]=avatar.asString();LLSD selfOrder=order();selfOrder["payee"]=avatar.asString();payOrder(selfOrder,true);assert(alerts==1&&payments==0&&dialogs.empty()&&orders.empty()&&AurexaShopCredentials::saved.empty());
 const auto selfMarker=key()+"/payment/"+selfOrder["id"].asString();AurexaShopCredentials::saved[selfMarker]="submitted";payOrder(selfOrder,true);assert(payments==0&&AurexaShopCredentials::saved[selfMarker]=="submitted"&&orders.empty());
 reset();buy(item);buy(item);assert(AurexaShopAPI::requests.size()==1);reply(0,availability(false));assert(!quote.busy&&alerts==1&&payments==0&&message.find("offline")!=std::string::npos);
 reset();start();reply(1,order());assert(!quote.busy&&dialogs.size()==1&&payments==0&&confirming.size()==1&&message.find("Review")!=std::string::npos);buy(item);assert(AurexaShopAPI::requests.size()==2);choice=1;dialogs[0]({},{});assert(confirming.empty()&&payments==0&&message.find("canceled")!=std::string::npos);
 reset();start();reply(1,order());choice=0;dialogs[0]({},{});assert(payments==1&&orders.size()==1);payOrder(order(),true);assert(payments==1&&orders.size()==1); // Recovery marker prevents a second transfer.
 reset();buy(item);clockTime=56;region=false;update();assert(!quote.busy&&alerts==1&&message.find("timed out")!=std::string::npos);reply(0,availability());assert(AurexaShopAPI::requests.size()==1&&dialogs.empty());
 region=true;buy(item);reply(0,availability());assert(AurexaShopAPI::requests.size()==2);reply(1,availability());assert(AurexaShopAPI::requests.size()==3); // Only the new attempt can request an order.
 reset();start();clockTime=56;update();reply(1,order());assert(dialogs.empty()&&payments==0&&alerts==1);
 reset();start();LLSD error;error["error"]="Service unavailable";error["http_status"]=503;reply(1,error);assert(!quote.busy&&alerts==1&&message.find("offline")!=std::string::npos);
 reset();start();error["http_status"]=401;reply(1,error);assert(!quote.busy&&message.find("Reconnect")!=std::string::npos);
 reset();start();LLSD malformed=order();malformed["status"]="expired";reply(1,malformed);assert(!quote.busy&&alerts==1&&dialogs.empty());
 reset();start();malformed=order();malformed["avatar"]="another-avatar";reply(1,malformed);assert(!quote.busy&&alerts==1&&dialogs.empty());
 reset();start();templatePresent=false;reply(1,order());assert(dialogs.empty()&&alerts==1&&payments==0&&message.find("matching current viewer")!=std::string::npos);
 reset();start();malformed=order();malformed["expires_at"]=999;reply(1,malformed);assert(dialogs.empty()&&alerts==1&&payments==0);
 reset();start();reply(1,order());affordable=false;choice=0;dialogs[0]({},{});assert(payments==0&&message.find("Insufficient")!=std::string::npos);
 reset();start();reply(1,order());vaultWorks=false;dialogs[0]({},{});assert(payments==0&&message.find("recovery")!=std::string::npos);
 reset();start();++generation;reply(1,order());assert(dialogs.empty()&&payments==0);
 reset();start();malformed=order();malformed["status"]="fulfilled";reply(1,malformed);assert(!quote.busy&&refreshed==1&&dialogs.empty()&&message.find("Already owned")!=std::string::npos);
}
''')

 def test_transport_is_bounded_and_delivers_errors_without_losing_success(self):
  text=(N/'llaurexashopapi.cpp').read_text(encoding='utf-8')
  a=text.index('std::shared_ptr<LLCore::HttpOptions> options()');options=text[a:text.index('std::string cachePath()',a)]
  a=text.index('void AurexaShopAPI::request(');request=text[a:text.index('void AurexaShopAPI::image(',a)]
  policy(SD+r'''
namespace LLCore{
struct HttpOptions{unsigned retries=5,timeout=0,transfer=0;bool retryAfter=true,peer=false,host=false,redirect=true;void setRetries(unsigned v){retries=v;}void setTimeout(unsigned v){timeout=v;}void setTransferTimeout(unsigned v){transfer=v;}void setUseRetryAfter(bool v){retryAfter=v;}void setSSLVerifyPeer(bool v){peer=v;}void setSSLVerifyHost(bool v){host=v;}void setFollowRedirects(bool v){redirect=v;}};
struct HttpHeaders{std::map<std::string,std::string> values;void append(std::string k,std::string v){values[k]=v;}};
struct HttpRequest{enum{DEFAULT_POLICY_ID};};
struct HttpStatus{int code;explicit operator bool()const{return code>=200&&code<300;}bool isHttpStatus()const{return code>=100&&code<=999;}int getType()const{return code;}};
}
LLSD wire,jsonResult;bool failTransport=false,stopTransport=false;int dispatched=0;std::shared_ptr<LLCore::HttpHeaders> sentHeaders;
struct LLCoros{struct Stop:std::exception{};static LLCoros& instance(){static LLCoros c;return c;}template<class F>void launch(const char*,F f){f();}};
namespace boost{namespace system{struct error_code{bool bad=false;explicit operator bool()const{return bad;}};}namespace json{struct Value{bool is_object()const{return true;}};Value parse(const std::string& s,system::error_code& e){e.bad=s=="invalid";return {};}}}
LLSD LlsdFromJson(boost::json::Value){return jsonResult;}
namespace LLCoreHttpUtil{struct HttpCoroutineAdapter{
 static constexpr const char* HTTP_RESULTS="http_result";HttpCoroutineAdapter(const char*,int){}
 static LLCore::HttpStatus getStatusFromLLSD(const LLSD& meta){return {meta["type"].asInteger()};}
 LLSD getJsonAndSuspend(std::shared_ptr<LLCore::HttpRequest>,std::string,std::shared_ptr<LLCore::HttpOptions> opts,std::shared_ptr<LLCore::HttpHeaders> headers){assert(opts->retries==0&&!opts->retryAfter);++dispatched;sentHeaders=headers;if(stopTransport)throw LLCoros::Stop();if(failTransport)throw std::runtime_error("fixture");return wire;}
 LLSD postJsonAndSuspend(std::shared_ptr<LLCore::HttpRequest> r,std::string url,LLSD,std::shared_ptr<LLCore::HttpOptions> opts,std::shared_ptr<LLCore::HttpHeaders> headers){return getJsonAndSuspend(r,url,opts,headers);}
};}
bool https(const std::string& s){return s.rfind("https://",0)==0;}LLSD error(std::string text){LLSD v;v["error"]=text;return v;}
namespace AurexaShopAPI{using Done=std::function<void(LLSD)>;void request(const std::string&,const std::string&,const std::string&,const LLSD&,Done);}
'''+options+request+r'''
int main(){using AurexaShopAPI::request;auto opts=options();assert(opts->timeout==15&&opts->transfer==30&&opts->peer&&opts->host&&!opts->redirect);
 LLSD received;int callbacks=0;auto done=[&](LLSD v){received=v;++callbacks;};
 wire["http_result"]["type"]=200;wire["status"]="pending";request("https://shop.example","/v1/orders","fixture",LLSD("body"),done);assert(callbacks==1&&!received.has("error")&&received["status"].asString()=="pending");assert(sentHeaders->values["Accept"]=="application/json"&&sentHeaders->values["Content-Type"]=="application/json");
 wire=LLSD();wire["http_result"]["type"]=503;wire["http_result"]["error_body"]="fixture-json";jsonResult["error"]["code"]="service_offline";jsonResult["error"]["message"]="Dedicated service offline";request("https://shop.example","/v1/orders","",LLSD(),done);assert(callbacks==2&&received["http_status"].asInteger()==503&&received["error_code"].asString()=="service_offline"&&received["error"].asString()=="Dedicated service offline");
 wire["http_result"]["type"]=502;wire["http_result"]["error_body"]="invalid";request("https://shop.example","/v1/orders","",LLSD(),done);assert(callbacks==3&&!received["error"].asString().empty());
 failTransport=true;request("https://shop.example","/v1/orders","",LLSD(),done);assert(callbacks==4&&received.has("error"));failTransport=false;
 stopTransport=true;try{request("https://shop.example","/v1/orders","",LLSD(),done);assert(false);}catch(const LLCoros::Stop&){}assert(callbacks==4);stopTransport=false;
 int before=dispatched;request("http://invalid","/v1/orders","",LLSD(),done);assert(callbacks==5&&dispatched==before&&received.has("error"));
}
''')

if __name__=='__main__':unittest.main()
