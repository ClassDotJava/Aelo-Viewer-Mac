#include "llaurexarlvpolicy.h"
#include <cassert>
#include <iostream>
using namespace AurexaRLVPolicy;
int main() {
 State s;
 assert(s.change("A",parse("UNSIT=N")) && s.blocked("unsit"));
 assert(s.change("A",parse("unsit=n")) && s.rules["A"].size()==1);
 s.change("B",parse("unsit=add"));s.change("A",parse("unsit=y"));assert(s.blocked("unsit"));
 s.clear("wrong");assert(s.blocked("unsit"));s.clear("B");assert(!s.blocked("unsit"));
 for(auto text:{"detach=n","unsit = n","@fly=n","fly=n=x","unsit:head=n","fly=force","fly="}) assert(!s.change("A",parse(text)));
 assert(parse("clear").valid && parse("clear").param.empty());
 s.change("A",parse("tploc=n"));s.change("A",parse("tplm=add"));s.change("A",parse("fly=n"));
 assert(s.status("A","tp","#")=="#tplm#tploc");assert(s.status("A","fly","")=="/fly");
 s.clear("A","tp");assert(s.blocked("fly") && !s.blocked("tploc"));s.clear("A");
 for(int i=0;i<128;i++) assert(s.change(std::to_string(i),parse("fly=n")));
 assert(!s.change("overflow",parse("fly=n")));s.clear("0");assert(s.change("new",parse("fly=n")));
 int c=0;for(auto text:{"0","","1x","2147483648","-2147483649"," 2","2.5"}) assert(!channel(text,c));
 assert(channel("2147483647",c));assert(channel("-2147483648",c));
 assert(restrictedChat("hello").empty());assert(restrictedChat("/me smiles")=="/me smiles");
 assert(restrictedChat("/me smiles. Says more")=="/me smiles");assert(restrictedChat("/me (talks)").empty());
 assert(restrictedChat("/me "+std::string(80,'a')).size()==30);
 assert(restrictedChat("/some slash message with many characters").size()==15);
 assert(restrictedChat("/me café")=="/me café");
 std::cout<<"PASS RLV parser, source isolation, removal, limits, channel overflow and UTF-8 chat filtering.\n";
}
