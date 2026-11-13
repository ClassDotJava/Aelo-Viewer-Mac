"""Compile actual movement filters and ring-drag handler with focused viewer stubs.
Not a full native UI or simulator test. Control constants match pinned upstream.
"""
from pathlib import Path
import re, subprocess, tempfile, sys
r=Path(__file__).resolve().parents[1]; n=Path(sys.argv[1])/'indra/newview'
def function(text,signature):
 start=text.index(signature); brace=text.index('{',start); depth=1; end=brace+1
 while depth:
  depth+=(text[end]=='{')-(text[end]=='}');end+=1
 return text[start:end]
agent=(n/'llagent.cpp').read_text(); ui=(n/'llfloateraurexapose.cpp').read_text()
flags='''#include <cassert>
#include <string>
using U32=unsigned;
#include "pose_control_constants.h"
namespace AurexaPose {bool locked=false;bool movementLocked(){return locked;}}
namespace AurexaRLV {bool restrict=false;bool blocked(const char*){return restrict;}}
struct LLAgent {U32 mControlFlags=0;U32 getControlFlags();void setControlFlags(U32 mask);};
'''+function(agent,'U32 poseMovementMask()')+'\n'+function(agent,'U32 LLAgent::getControlFlags()')+'\n'+function(agent,'void LLAgent::setControlFlags(U32 mask)')+'''
int main(){
 LLAgent a;a.setControlFlags(AGENT_CONTROL_AT_POS|AGENT_CONTROL_FLY|AGENT_CONTROL_LBUTTON_DOWN);
 assert(a.getControlFlags() & AGENT_CONTROL_AT_POS);
 AurexaPose::locked=true;
 auto v=a.getControlFlags();assert(!(v & poseMovementMask()));assert(v & AGENT_CONTROL_STOP);
 assert(v & AGENT_CONTROL_FLY);assert(v & AGENT_CONTROL_LBUTTON_DOWN);
 a.setControlFlags(poseMovementMask());assert(!(a.getControlFlags() & poseMovementMask()));
 assert(a.getControlFlags() & AGENT_CONTROL_FLY);
 AurexaPose::locked=false;a.mControlFlags=0;a.setControlFlags(AGENT_CONTROL_AT_NEG|AGENT_CONTROL_YAW_POS);
 assert(a.getControlFlags()==(AGENT_CONTROL_AT_NEG|AGENT_CONTROL_YAW_POS));
 AurexaRLV::restrict=true;a.mControlFlags=0;a.setControlFlags(AGENT_CONTROL_FLY|AGENT_CONTROL_STAND_UP);
 assert(a.getControlFlags()==0);
}
'''
# Actual native input entry points must return before touching camera keys/state.
for name in ['moveAt','moveAtNudge','moveLeft','moveLeftNudge','moveUp','moveYaw','movePitch','toggleFlying','yaw','pitch','roll']:
 f=function(agent,'void LLAgent::'+name+'(')
 assert f.split('{',1)[1].lstrip().startswith('if (AurexaPose::movementLocked()) return;'),name
assert 'if (!AurexaPose::movementLocked()) rotate(yaw_radians' in agent
rings='''#include <cmath>
#include <string>
#include <cassert>
using F32=float;using S32=int;using MASK=unsigned;
constexpr MASK MASK_SHIFT=1;constexpr float RAD_TO_DEG=57.2957795f;
struct Point{float x=0,y=0;};
float distance(Point a,Point b){return (a.x-b.x)*(a.x-b.x)+(a.y-b.y)*(a.y-b.y);}
struct LLVector3{float mV[3]={};};
namespace AurexaPose {struct Session{bool move=false,fine=false;std::string selected="mHead",target="self";};Session s;LLVector3 edited;Session&session(){return s;}void edit(LLVector3 v){edited=v;}}
struct Focus{void* capture=nullptr;void*getMouseCapture(){return capture;}void setMouseCapture(void*p){capture=p;}}gFocusMgr;
struct Canvas {
 bool mMove=false;S32 mAxis=0;Point mLast,mCenter;LLVector3 mValues;
 std::string mBone="mHead",mTarget="self";
 void setToolTip(const std::string&){}
'''+function(ui,'bool handleLegacyHover(S32 x,S32 y,MASK mask)').replace('handleLegacyHover','handleHover')+'''
};
int main(){
 Canvas c;gFocusMgr.capture=&c;c.mLast={30,0};
 assert(c.handleHover(0,30,0));assert(std::abs(AurexaPose::edited.mV[0]-90.f)<.001f);
 c.handleHover(30,0,0);assert(std::abs(AurexaPose::edited.mV[0])<.001f);
 c.mLast={-100,2};c.handleHover(-100,-2,0);assert(std::abs(AurexaPose::edited.mV[0])<3.f);
 c.mValues={};c.mLast={30,0};c.handleHover(0,30,MASK_SHIFT);assert(std::abs(AurexaPose::edited.mV[0]-9.f)<.001f);
 c.mValues={};c.mLast={30,0};AurexaPose::s.fine=true;c.handleHover(0,30,0);assert(std::abs(AurexaPose::edited.mV[0]-9.f)<.001f);
 AurexaPose::s.fine=false;AurexaPose::s.move=true;c.mMove=true;c.mValues={};c.mLast={0,0};c.mAxis=1;
 c.handleHover(10,0,0);assert(std::abs(AurexaPose::edited.mV[1]-.02f)<.00001f);
 AurexaPose::s.target="other";c.handleHover(20,0,0);assert(gFocusMgr.capture==nullptr);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)
 for name,code in [('movement',flags),('rings',rings)]:
  (p/(name+'.cpp')).write_text(code)
  subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Wconversion','-Werror','-I'+str(r/'tests/fixtures'),str(p/(name+'.cpp')),'-o',str(p/name)],check=True)
  subprocess.run([str(p/name)],check=True)
print('PASS: queued/new movement blocked, flight state retained, release restores input, RLV retained; ring direction/seam/fine mode/translation/target-change cancellation.')
