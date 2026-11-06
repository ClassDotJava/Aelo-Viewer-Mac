"""Run the actual camera-up rotation block against deterministic vector fixtures."""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
s=(root/'indra/newview/llagentcamera.cpp').read_text();start=s.index('    // Apply photo roll once');end=s.index('    // Try to move the camera',start)
block=s[start:end]
harness=r'''
#include <cassert>
#include <cmath>
#include <iostream>
struct LLVector3 {
 double x=0,y=0,z=0;static const LLVector3 z_axis;
 LLVector3 operator-(LLVector3 b)const{return{x-b.x,y-b.y,z-b.z};}
 double dot(LLVector3 b)const{return x*b.x+y*b.y+z*b.z;}
 double normalize(){double n=std::sqrt(dot(*this));if(n>0){x/=n;y/=n;z/=n;}return n;}
 void rotVec(double angle,LLVector3 a){const auto v=*this;double c=std::cos(angle),s=std::sin(angle),d=a.dot(v)*(1-c);x=v.x*c+(a.y*v.z-a.z*v.y)*s+a.x*d;y=v.y*c+(a.z*v.x-a.x*v.z)*s+a.y*d;z=v.z*c+(a.x*v.y-a.y*v.x)*s+a.z*d;}
};const LLVector3 LLVector3::z_axis{0,0,1};
const int CAMERA_MODE_MOUSELOOK=1;const double DEG_TO_RAD=3.141592653589793/180;
struct LLViewerJoystick {bool override=false;static LLViewerJoystick&instance(){static LLViewerJoystick j;return j;}bool getOverrideCamera(){return override;}};
struct Camera {
 int mCameraMode=0,mLastCameraMode=0;bool customize=false;double mAurexaRollDegrees=0;LLVector3 mCameraUpVector;
 bool cameraCustomizeAvatar(){return customize;}
 LLVector3 update(LLVector3 position_agent,LLVector3 focus_agent) {
'''
checks=r'''
 return mCameraUpVector;
 }
};
bool same(LLVector3 a,LLVector3 b){return std::abs(a.x-b.x)+std::abs(a.y-b.y)+std::abs(a.z-b.z)<1e-6;}
int main(){Camera c;int cases=0;
 for(double angle:{0.,3.,45.,90.,-90.,180.,-180.})
 for(LLVector3 axis:{LLVector3{1,0,0},LLVector3{0,1,0},LLVector3{1,1,1},LLVector3{0,0,1},LLVector3{0,0,0}}){
  c.mAurexaRollDegrees=angle;auto first=c.update({0,0,0},axis);
  for(int frame=0;frame<300;++frame)assert(same(first,c.update({0,0,0},axis)));
  assert(std::abs(first.dot(first)-1)<1e-6);if(axis.normalize()>0)assert(std::abs(first.dot(axis)-LLVector3::z_axis.dot(axis))<1e-6);++cases;
 }
 c.mAurexaRollDegrees=90;assert(same(c.update({0,0,0},{1,0,0}),{0,-1,0}));
 c.mCameraMode=CAMERA_MODE_MOUSELOOK;assert(same(c.update({0,0,0},{1,0,0}),LLVector3::z_axis));c.mCameraMode=0;
 c.mLastCameraMode=CAMERA_MODE_MOUSELOOK;assert(same(c.update({0,0,0},{1,0,0}),LLVector3::z_axis));c.mLastCameraMode=0;
 c.customize=true;assert(same(c.update({0,0,0},{1,0,0}),LLVector3::z_axis));c.customize=false;
 LLViewerJoystick::instance().override=true;assert(same(c.update({0,0,0},{1,0,0}),LLVector3::z_axis));
 std::cout<<"PASS "<<cases<<" roll angle/axis fixtures over 300 frames: no accumulated rotation, normalized up direction and mouselook/appearance/flycam exclusions.\n";
}
'''
with tempfile.TemporaryDirectory()as td:
 p=Path(td)/'roll.cpp';exe=Path(td)/'roll';p.write_text(harness+'    mCameraUpVector = LLVector3::z_axis;\n'+block+checks)
 # Verify the tested reset is present in the actual per-frame method, ahead of the block.
 assert 'mCameraUpVector = LLVector3::z_axis;' in s[s.index('void LLAgentCamera::updateCamera()'):start]
 subprocess.run(['g++','-std=c++17',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
