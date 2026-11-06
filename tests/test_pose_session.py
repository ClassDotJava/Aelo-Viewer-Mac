"""Execute actual pose-session C++ against small viewer/LLSD stubs.
Tests lifecycle and validation; not a full viewer, GPU, or quaternion library test.
"""
from pathlib import Path
import tempfile,shutil,subprocess,sys
root=Path(sys.argv[1]);n=root/'indra/newview'
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)
 stub=r'''
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <string>
#include <vector>
#include <variant>
using F32=float;using F64=double;using S32=int;using U32=unsigned;
constexpr float RAD_TO_DEG=57.2957795f,DEG_TO_RAD=1.f/RAD_TO_DEG;
template<class T>T llclamp(T x,T a,T b){return std::clamp(x,a,b);}
struct LLUUID {std::string value;LLUUID()=default;LLUUID(const char*s):value(s){}bool notNull()const{return !value.empty();}void setNull(){value.clear();}bool operator==(const LLUUID& b)const{return value==b.value;}};
struct LLVector3{float mV[3]={};LLVector3()=default;LLVector3(float x,float y,float z):mV{x,y,z}{}void clear(){for(float&v:mV)v=0;}LLVector3 operator+(const LLVector3&b)const{return {mV[0]+b.mV[0],mV[1]+b.mV[1],mV[2]+b.mV[2]};}LLVector3 operator*(float f)const{return {mV[0]*f,mV[1]*f,mV[2]*f};}};
struct LLQuaternion{float mQ[4]={0,0,0,1};void normalize(){float n=0;for(float v:mQ)n+=v*v;n=std::sqrt(n);for(float&v:mQ)v/=n;}void setEulerAngles(float x,float y,float z){mQ[0]=x;mQ[1]=y;mQ[2]=z;mQ[3]=1;normalize();}void getEulerAngles(float*x,float*y,float*z)const{*x=mQ[0];*y=mQ[1];*z=mQ[2];}};
inline LLQuaternion slerp(float t,const LLQuaternion&a,const LLQuaternion&b){LLQuaternion q;for(int i=0;i<4;++i)q.mQ[i]=a.mQ[i]+t*(b.mQ[i]-a.mQ[i]);q.normalize();return q;}
struct LLFrameTimer{static double getTotalSeconds(){static double t=0;return t+=.1;}};
struct LLSD {
 using Map=std::map<std::string,LLSD>;using Array=std::vector<LLSD>;std::variant<std::monostate,int,double,std::string,Map,Array> data;
 LLSD()=default;LLSD(const char*s):data(std::string(s)){}LLSD(const std::string&s):data(s){}LLSD(int i):data(i){}LLSD(double d):data(d){}LLSD(float d):data(double(d)){}
 bool isMap()const{return std::holds_alternative<Map>(data);}bool isArray()const{return std::holds_alternative<Array>(data);}
 int size()const{return isMap()?int(std::get<Map>(data).size()):isArray()?int(std::get<Array>(data).size()):0;}
 LLSD&operator[](const std::string&k){if(!isMap())data=Map{};return std::get<Map>(data)[k];}
 const LLSD&operator[](const std::string&k)const{static LLSD nil;if(!isMap())return nil;auto it=std::get<Map>(data).find(k);return it==std::get<Map>(data).end()?nil:it->second;}
 LLSD&operator[](int i){if(!isArray())data=Array{};auto&a=std::get<Array>(data);if(int(a.size())<=i)a.resize(i+1);return a[i];}
 const LLSD&operator[](int i)const{static LLSD nil;if(!isArray()||i>=size())return nil;return std::get<Array>(data)[i];}
 double asReal()const{if(auto*d=std::get_if<double>(&data))return *d;if(auto*i=std::get_if<int>(&data))return *i;return 0;}
 int asInteger()const{return int(asReal());}std::string asString()const{if(auto*s=std::get_if<std::string>(&data))return *s;return {};}
 auto beginMap()const{static const Map empty;return isMap()?std::get<Map>(data).begin():empty.begin();}auto endMap()const{static const Map empty;return isMap()?std::get<Map>(data).end():empty.end();}
};
inline LLSD ll_sd_from_vector3(const LLVector3&v){LLSD s;for(int i=0;i<3;++i)s[i]=v.mV[i];return s;}
inline LLSD ll_sd_from_quaternion(const LLQuaternion&q){LLSD s;for(int i=0;i<4;++i)s[i]=q.mQ[i];return s;}
inline LLVector3 ll_vector3_from_sd(const LLSD&s){return {float(s[0].asReal()),float(s[1].asReal()),float(s[2].asReal())};}
inline LLQuaternion ll_quaternion_from_sd(const LLSD&s){LLQuaternion q;for(int i=0;i<4;++i)q.mQ[i]=float(s[i].asReal());return q;}
struct LLJoint {std::string name;LLVector3 pos;LLQuaternion rot;const std::string&getName(){return name;}LLVector3 getPosition(){return pos;}LLQuaternion getRotation(){return rot;}void setPosition(const LLVector3&p){pos=p;}void setRotation(const LLQuaternion&q){rot=q;}void updateWorldMatrixChildren(){}};
struct LLViewerObject{virtual~LLViewerObject()=default;bool isAvatar(){return true;}bool isDead(){return false;}};
struct LLVOAvatar:LLViewerObject{LLUUID id;U32 serial=1;std::vector<LLJoint> joints;const LLUUID&getID()const{return id;}U32 getSkeletonSerialNum(){return serial;}size_t getSkeletonJointCount(){return joints.size();}LLJoint*getSkeletonJoint(S32 i){return &joints[i];}LLJoint*getJoint(const std::string&n){for(auto&j:joints)if(j.name==n)return &j;return nullptr;}LLJoint*getRootJoint(){return joints.empty()?nullptr:&joints[0];}void dirtyMesh(){}};
struct Objects{std::vector<LLVOAvatar*> avatars;LLViewerObject*findObject(const LLUUID&id){for(auto*av:avatars)if(av->id==id)return av;return nullptr;}};inline Objects gObjectList;
constexpr U32 AGENT_CONTROL_STOP=0x4000;
struct Agent {int cancelled=0;U32 flags=0;void stopAutoPilot(bool){++cancelled;}void setControlFlags(U32 mask){flags|=mask;}};inline Agent gAgent;
struct Camera {int cleared=0;void clearGeneralKeys(){++cleared;}};inline Camera gAgentCamera;
'''
 (p/'stubs.h').write_text(stub)
 for f in ['llviewerprecompiledheaders.h','lluuid.h','llsd.h','v3math.h','llquaternion.h','llvoavatar.h','llviewerobjectlist.h','lljoint.h','llsdutil_math.h','llframetimer.h','llagent.h','llagentcamera.h']:(p/f).write_text('#include "stubs.h"\n')
 for f in ['llaurexapose.h','llaurexapose.cpp']:shutil.copyfile(n/f,p/f)
 (p/'test.cpp').write_text(r'''
#include "llaurexapose.h"
#include "stubs.h"
#include <cassert>
int main(){
 LLVOAvatar a,b;a.id=LLUUID("a");b.id=LLUUID("b");
 for(auto*av:{&a,&b}){av->joints.resize(3);av->joints[0].name="mPelvis";av->joints[1].name="mWristLeft";av->joints[2].name="mWristRight";av->joints[0].pos=LLVector3(0,0,1);}
 gObjectList.avatars={&a,&b};using namespace AurexaPose;
 assert(!movementLocked());assert(start(a.id));assert(movementLocked());assert(gAgent.cancelled==1 && gAgentCamera.cleared>=1 && (gAgent.flags & AGENT_CONTROL_STOP));session().move=true;checkpoint();edit(LLVector3(.3f,0,0));
 assert(afterUpdate(a));assert(a.joints[0].pos.mV[0]==.3f);assert(!afterUpdate(b));
 beforeUpdate(a);assert(a.joints[0].pos.mV[0]==0);a.joints[0].pos.mV[2]=1.2f;afterUpdate(a);
 stop();assert(!movementLocked());assert(a.joints[0].pos.mV[0]==0 && a.joints[0].pos.mV[2]==1.2f);
 assert(start(a.id));session().move=true;checkpoint();edit(LLVector3(.2f,0,0));undo();assert(values().mV[0]==0);undo(true);assert(values().mV[0]==.2f);
 LLSD pose=snapshot();reset(true);assert(values().mV[0]==0);assert(load(pose));assert(values().mV[0]==.2f);
 auto bad=pose;bad["bones"]["mPelvis"]["offset"][0]=3.;assert(!load(bad));assert(values().mV[0]==.2f);
 bad=pose;bad["version"]=99;assert(!load(bad));bad=pose;bad["bones"]["mPelvis"]["rotation"][0]=std::nan("");assert(!load(bad));
 afterUpdate(a);assert(start(b.id));assert(a.joints[0].pos.mV[0]==0);assert(isTarget(b));assert(movementLocked());session().move=true;
 session().selected="mWristLeft";edit(LLVector3(.1f,.2f,.3f));mirror();assert(session().bones["mWristRight"].offset.mV[1]==-.2f);
 afterUpdate(b);++b.serial;beforeUpdate(b);assert(!isTarget(b));assert(!movementLocked());assert(session().bones.empty());
 assert(start(a.id));gObjectList.avatars.clear();assert(!movementLocked());stop();assert(!movementLocked());gObjectList.avatars={&a,&b};
 assert(start(a.id));const auto generation=session().generation;
 LLSD frame;frame["format"]="AurexaAnimation";frame["version"]=1;
 LLQuaternion rotation;rotation.mQ[0]=.6f;rotation.mQ[3]=.8f;
 frame["bones"]["mPelvis"]=ll_sd_from_quaternion(rotation);assert(stream(frame));assert(session().streaming);
 afterUpdate(a);assert(a.joints[0].rot.mQ[0]>0.f);beforeUpdate(a);assert(a.joints[0].rot.mQ[0]==0.f);
 auto broken=frame;broken["bones"]["mPelvis"][0]=std::nan("");assert(!stream(broken));
 broken=frame;broken["version"]=2;assert(!stream(broken));
 broken=frame;broken["bones"]["mPelvis"][3]=3.;assert(!stream(broken));
 afterUpdate(a);stop();assert(!session().streaming);assert(session().streamRotations.empty());assert(session().generation!=generation);assert(!movementLocked());assert(a.joints[0].rot.mQ[0]==0.f);
 assert(!start(LLUUID("missing")));assert(session().bones.empty());
}
''')
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Wno-misleading-indentation','-Werror','-I'+str(p),str(p/'llaurexapose.cpp'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('Actual pose engine passed isolated lifecycle, target isolation, live animation restoration, undo/redo, saved-pose validation, mirror, target switching and skeleton-change tests. Viewer types/math stubbed.')
