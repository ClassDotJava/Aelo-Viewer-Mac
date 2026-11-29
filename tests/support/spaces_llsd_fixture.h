// Small value fixture for executing the production schema's pure transforms.
// Native SDK type/access checks run separately; this is not an LLSD XML parser.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <cctype>
using S32=int;using F32=float;
class LLFloater;
template<class T>struct LLHandle {};
struct LLSD {
    enum Type {Undefined,Boolean,Integer,Real,String,UUID,Array,Map};
    Type type=Undefined;bool boolean=false;int integer=0;double real=0.;std::string string;
    std::map<std::string,LLSD> fields;std::vector<LLSD> rows;
    LLSD()=default;LLSD(bool v):type(Boolean),boolean(v){}LLSD(int v):type(Integer),integer(v){}
    LLSD(double v):type(Real),real(v){}LLSD(const char* v):type(String),string(v){}LLSD(std::string v):type(String),string(std::move(v)){}
    static LLSD emptyArray(){LLSD s;s.type=Array;return s;}
    static LLSD uuid(const std::string& v){LLSD s(v);s.type=UUID;return s;}
    bool isUndefined()const{return type==Undefined;}bool isDefined()const{return type!=Undefined;}
    bool isBoolean()const{return type==Boolean;}bool isInteger()const{return type==Integer;}bool isReal()const{return type==Real;}
    bool isString()const{return type==String;}bool isUUID()const{return type==UUID;}bool isMap()const{return type==Map;}bool isArray()const{return type==Array;}
    std::string asString()const{return string;}bool asBoolean()const{return type==Boolean?boolean:type==Integer?integer!=0:!string.empty();}
    double asReal()const{return type==Real?real:type==Integer?double(integer):0.;}int asInteger()const{return type==Integer?integer:int(asReal());}
    int size()const{return int(type==Array?rows.size():fields.size());}
    LLSD& operator[](const std::string& key){type=Map;return fields[key];}
    LLSD& operator[](const char* key){return (*this)[std::string(key)];}
    const LLSD& operator[](const std::string& key)const{static const LLSD missing;const auto i=fields.find(key);return i==fields.end()?missing:i->second;}
    const LLSD& operator[](const char* key)const{return (*this)[std::string(key)];}
    LLSD& operator[](int n){return rows.at(std::size_t(n));}const LLSD& operator[](int n)const{return rows.at(std::size_t(n));}
    void append(const LLSD& value){type=Array;rows.push_back(value);}
};
namespace llsd {
inline const auto& inArray(const LLSD& s){return s.rows;}
inline const auto& inMap(const LLSD& s){return s.fields;}
}
inline bool contains(const LLSD& s,const std::string& text){
    if(s.string.find(text)!=std::string::npos)return true;
    for(const auto& row:s.rows)if(contains(row,text))return true;
    for(const auto& pair:s.fields)if(pair.first.find(text)!=std::string::npos||contains(pair.second,text))return true;
    return false;
}
