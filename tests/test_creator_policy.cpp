#include "llaurexacreatorpolicy.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaCreatorPolicy;
 assert(rename("{name} - {n}","Ring",2)=="Ring - 2");
 assert(rename("{name} - {n}","Ring {n}",2)=="Ring {n} - 2");
 assert(rename("{n}/{n}/{unknown}","Ring",10)=="10/10/{unknown}");
 assert(validName(std::string(63,'x')));assert(!validName(std::string(64,'x')));
 assert(!validName(""));assert(!validName("   "));assert(!validName("line\nbreak"));
 assert(validName("Aelo – Gold"));
 assert((aligned({0.f,1.f,10.f},true)==std::vector<float>{0.f,5.f,10.f}));
 assert((aligned({0.f,3.f,6.f},false)==std::vector<float>{3.f,3.f,3.f}));
 assert((aligned({2.f,2.f,2.f},true)==std::vector<float>{2.f,2.f,2.f}));
 assert(aligned({},true).empty());
 assert(validCamera(256,1.0));assert(!validCamera(257,1.0));
 assert(!validCamera(std::numeric_limits<double>::quiet_NaN(),1));
 assert(!validCamera(1,std::numeric_limits<double>::infinity()));
 assert(!validCamera(1,0));
}
