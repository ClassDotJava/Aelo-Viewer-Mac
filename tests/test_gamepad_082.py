"""Compile actual adapter with simulated Windows APIs; no hardware/native build claim."""
from pathlib import Path
import subprocess,tempfile
r=Path(__file__).resolve().parents[1]
s=(r/'source/indra/newview/llaeloflycam.cpp').read_text()
code=s[s.index('struct GamepadInput'):s.index('bool acceptsCameraInput')]
stubs=r'''
#include "llaeloflycampolicy.h"
#include <cassert>
#include <cstring>
#include <cstdint>
#define LL_WINDOWS 1
#define WINAPI
using F32=float;using F64=double;using DWORD=uint32_t;using SHORT=int16_t;
using HMODULE=void*;using FARPROC=void(*)();
constexpr DWORD XUSER_MAX_COUNT=4,ERROR_SUCCESS=0,LOAD_LIBRARY_SEARCH_SYSTEM32=1;
constexpr unsigned XINPUT_GAMEPAD_LEFT_SHOULDER=0x100,XINPUT_GAMEPAD_RIGHT_SHOULDER=0x200;
struct XINPUT_GAMEPAD{unsigned short wButtons=0;unsigned char bLeftTrigger=0,bRightTrigger=0;SHORT sThumbLX=0,sThumbLY=0,sThumbRX=0,sThumbRY=0;};
struct XINPUT_STATE{DWORD dwPacketNumber=0;XINPUT_GAMEPAD Gamepad;};
XINPUT_STATE simulated;DWORD connected=4;int polls=0;double now=0;
DWORD fakeState(DWORD index,XINPUT_STATE* out){++polls;if(index!=connected)return 1167;*out=simulated;return 0;}
HMODULE LoadLibraryExW(const wchar_t*,void*,DWORD){return reinterpret_cast<void*>(1);}
FARPROC GetProcAddress(HMODULE,const char*){FARPROC result;auto fn=&fakeState;static_assert(sizeof(result)==sizeof(fn));std::memcpy(&result,&fn,sizeof(fn));return result;}
struct LLFrameTimer{static double getElapsedSeconds(){return now;}};
struct Saved{bool invert=false;float getF32(const char*){return .15f;}bool getBOOL(const char*){return invert;}}gSavedSettings;
'''
main=r'''
int main(){
 GamepadInput out;out.forward=1;assert(!readGamepad(out));assert(out.forward==0);int before=polls;assert(!readGamepad(out));assert(polls==before);
 now=2;connected=2;auto& p=simulated.Gamepad;p.sThumbLY=32767;p.sThumbLX=-32768;p.sThumbRX=32767;p.sThumbRY=32767;p.bRightTrigger=255;p.wButtons=XINPUT_GAMEPAD_LEFT_SHOULDER;
 assert(readGamepad(out));assert(out.forward==1 && out.left==1 && out.yaw==-1 && out.pitch==1 && out.up==1 && out.roll==1);
 gSavedSettings.invert=true;assert(readGamepad(out));assert(out.pitch==-1);
 simulated={};p.sThumbLX=1000;p.sThumbRY=-1000;assert(readGamepad(out));assert(out.left==0 && out.pitch==0 && out.up==0 && out.roll==0);
 connected=4;assert(!readGamepad(out));assert(out.forward==0 && out.yaw==0);before=polls;assert(!readGamepad(out));assert(polls==before);
 connected=0;now+=2;assert(readGamepad(out));
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(stubs+code+main)
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(r/'source/indra/newview'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS simulated adapter: dead zone, axes, inversion, triggers, roll, disconnect, reconnect, probe throttling')
