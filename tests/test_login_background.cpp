#include "llaurexaloginbackground.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaLoginBackground;
 assert(acceptable(100,1920,1080));assert(acceptable(32LL*1024*1024,4096,4096));
 assert(!acceptable(0,1920,1080));assert(!acceptable(33LL*1024*1024,1920,1080));
 assert(!acceptable(100,8193,1));assert(!acceptable(100,8192,8192));assert(!acceptable(100,0,1));
 auto f=frame(1920,1080,16.f/9.f,false);assert(f.x==0&&f.y==0&&f.width==1920&&f.height==1080);
 f=frame(1920,1080,1.f,true);assert(f.x==420&&f.y==0&&f.width==1080&&f.height==1080);
 f=frame(1920,1080,1.f,false);assert(f.x==0&&f.y==-420&&f.width==1920&&f.height==1920);
 f=frame(1080,1920,16.f/9.f,true);assert(f.width==1080&&f.height==608);
 assert(frame(0,0,1,true).width==0);assert(frame(1,1,std::numeric_limits<float>::quiet_NaN(),true).width==0);
}
