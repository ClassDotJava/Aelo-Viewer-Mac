/** Aelo Pose Studio. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llfloateraurexapose.h"
#include "llaurexapose.h"
#include "llvoavatar.h"
#include "llvoavatarself.h"
#include "llagent.h"
#include "llworld.h"
#include "lljoint.h"
#include "llviewerwindow.h"
#include "llviewercamera.h"
#include "llrootview.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "llscrolllistctrl.h"
#include "lllineeditor.h"
#include "llsliderctrl.h"
#include "lltextbox.h"
#include "llfocusmgr.h"
#include "llrender.h"
#include "llfontgl.h"
#include "llrender2dutils.h"
#include "lluicolortable.h"
#include "llavatarnamecache.h"
#include "llavatarname.h"
#include "llviewercontrol.h"
#include "llfilepicker.h"
#include "llfile.h"
#include "llsdserialize.h"
#include <cmath>
#include <map>
namespace {
struct Point {F32 x=0.f,y=0.f;};
F32 distance(Point a,Point b){F32 x=a.x-b.x,y=a.y-b.y;return x*x+y*y;}
bool covered(S32 x,S32 y){
 if(!gFloaterView)return false;
 for(auto* view:*gFloaterView->getChildList())if(auto* f=dynamic_cast<LLFloater*>(view))if(f->getVisible()){
  S32 lx,ly;f->screenPointToLocal(x,y,&lx,&ly);if(f->pointInView(lx,ly))return true;
 }
 return false;
}
std::string boneLabel(const std::string& name) {
 static const std::map<std::string,std::string> labels={
  {"mPelvis","Hips"},{"mTorso","Waist"},{"mChest","Chest"},{"mNeck","Neck"},{"mHead","Head"},
  {"mCollarLeft","Left collarbone"},{"mCollarRight","Right collarbone"},
  {"mShoulderLeft","Left upper arm"},{"mShoulderRight","Right upper arm"},
  {"mElbowLeft","Left elbow"},{"mElbowRight","Right elbow"},
  {"mWristLeft","Left wrist"},{"mWristRight","Right wrist"},
  {"mHipLeft","Left thigh"},{"mHipRight","Right thigh"},
  {"mKneeLeft","Left knee"},{"mKneeRight","Right knee"},
  {"mAnkleLeft","Left ankle"},{"mAnkleRight","Right ankle"},
  {"mFootLeft","Left foot"},{"mFootRight","Right foot"}};
 auto found=labels.find(name);if(found!=labels.end())return found->second;
 std::string label;
 for(size_t i=(name.size()>1 && name[0]=='m'?1:0);i<name.size();++i){
  char c=name[i];if(!label.empty() && c>='A' && c<='Z')label+=' ';label+=c;
 }
 return label;
}
class PoseCanvas final:public LLPanel {
public:
 struct Params:public LLInitParam::Block<Params,LLPanel::Params>{};
 PoseCanvas(const Params& p,bool world):LLPanel(p),mWorld(world){}
 void draw() override {
  LLPanel::draw();rebuild();const auto& s=AurexaPose::session();auto* av=AurexaPose::avatar();
  const LLColor4 accent=LLUIColorTable::instance().getColor("AurexaAccent");
  const LLColor4 ink=LLUIColorTable::instance().getColor("AurexaText");
  if(av)for(const auto& e:mPoints){
   auto* joint=av->getJoint(e.first);if(!joint)continue;
   auto parent=joint->getParent();if(parent){auto p=mPoints.find(parent->getName());if(p!=mPoints.end())gl_line_2d(ll_round(e.second.x),ll_round(e.second.y),ll_round(p->second.x),ll_round(p->second.y),accent);}
   F32 radius=e.first==s.selected?7.f:4.f;
   gGL.color4f(0.f,0.f,0.f,.85f);gl_circle_2d(e.second.x,e.second.y,radius+2.f,16,true);
   LLColor4 fill=e.first==s.selected?accent:(mWorld?LLColor4::white:ink);
   gGL.color4fv(fill.mV);gl_circle_2d(e.second.x,e.second.y,radius,16,true);
  }
  auto point=mPoints.find(s.selected);if(point==mPoints.end())return;
  Point center=gFocusMgr.getMouseCapture()==this?mCenter:controlCenter(point->second);
  if(distance(center,point->second)>1.f)gl_line_2d(ll_round(point->second.x),ll_round(point->second.y),ll_round(center.x),ll_round(center.y),accent);
  for(S32 i=0;i<3;++i){
   LLColor4 color(i==0?1.f:.3f,i==1?1.f:.3f,i==2?1.f:.3f,1.f);
   Point label=mAxes[i];
   if(s.move){
    gl_line_2d(ll_round(center.x),ll_round(center.y),ll_round(label.x),ll_round(label.y),color);
    gGL.color4fv(color.mV);gl_circle_2d(label.x,label.y,9.f,20,true);
   }else{
    F32 radius=ringRadius(i);
    gGL.color4f(0.f,0.f,0.f,.8f);gl_circle_2d(center.x,center.y,radius-1.f,64,false);gl_circle_2d(center.x,center.y,radius+1.f,64,false);
    gGL.color4fv(color.mV);gl_circle_2d(center.x,center.y,radius,64,false);
    // Labels sit on separate quadrants; color is not the only axis identifier.
    F32 angle=static_cast<F32>(i)*2.0943951f;
    label={center.x+radius*std::cos(angle),center.y+radius*std::sin(angle)};
    gGL.color4f(0.f,0.f,0.f,.85f);gl_circle_2d(label.x,label.y,10.f,20,true);
   }
   const char* labels[]={"X","Y","Z"};
   LLFontGL::getFontSansSerifSmall()->renderUTF8(labels[i],0,ll_round(label.x),ll_round(label.y),s.move?LLColor4::black:color,LLFontGL::HCENTER,LLFontGL::VCENTER,LLFontGL::BOLD,LLFontGL::NO_SHADOW);
  }
 }
 bool handleMouseDown(S32 x,S32 y,MASK) override {
  rebuild();if(mWorld && covered(x,y))return false;
  Point p{static_cast<F32>(x),static_cast<F32>(y)};auto& s=AurexaPose::session();
  auto selected=mPoints.find(s.selected);
  if(selected!=mPoints.end()){
   Point center=controlCenter(selected->second);
   F32 radius=std::sqrt(distance(p,center));
   for(S32 i=0;i<3;++i)if(s.move?distance(p,mAxes[i])<144.f:std::abs(radius-ringRadius(i))<6.f){
    mAxis=i;mLast=p;mCenter=center;mValues=AurexaPose::values();mBone=s.selected;mTarget=s.target;mMove=s.move;
    AurexaPose::checkpoint();gFocusMgr.setMouseCapture(this);return true;
   }
  }
  F32 best=144.f;std::string pick;
  for(const auto& e:mPoints){F32 d=distance(p,e.second);if(d<best){best=d;pick=e.first;}}
  if(pick.empty())return !mWorld;s.selected=pick;return true;
 }
 bool handleHover(S32 x,S32 y,MASK mask) override {
  auto& s=AurexaPose::session();
  if(gFocusMgr.getMouseCapture()!=this){setToolTip(std::string(s.move?"Drag X, Y or Z up/right to move that local axis. Hold Shift for fine control.":"Drag around a labeled ring to rotate that joint. X: roll, Y: pitch, Z: yaw. Hold Shift for fine control."));return false;}
  if(s.selected!=mBone || s.target!=mTarget || s.move!=mMove){gFocusMgr.setMouseCapture(nullptr);return true;}
  Point p{static_cast<F32>(x),static_cast<F32>(y)};
  F32 factor=(s.fine || (mask & MASK_SHIFT))?.1f:1.f;
  if(mMove)mValues.mV[mAxis]+=(p.x-mLast.x+p.y-mLast.y)*.002f*factor;
  else if(distance(p,mCenter)>64.f && distance(mLast,mCenter)>64.f){
   F32 angle=std::atan2(p.y-mCenter.y,p.x-mCenter.x)-std::atan2(mLast.y-mCenter.y,mLast.x-mCenter.x);
   // Shortest signed arc prevents jumps when crossing the -pi/pi seam.
   angle=std::atan2(std::sin(angle),std::cos(angle));
   mValues.mV[mAxis]+=angle*RAD_TO_DEG*factor;
   if(mValues.mV[mAxis]>180.f)mValues.mV[mAxis]-=360.f;
   if(mValues.mV[mAxis]<-180.f)mValues.mV[mAxis]+=360.f;
  }
  mLast=p;AurexaPose::edit(mValues);return true;
 }
 bool handleMouseUp(S32,S32,MASK) override {if(gFocusMgr.getMouseCapture()!=this)return false;gFocusMgr.setMouseCapture(nullptr);return true;}
private:
 Point controlCenter(Point p) const {
  if(!mWorld){p.x=llclamp(p.x,76.f,static_cast<F32>(getRect().getWidth())-76.f);p.y=llclamp(p.y,76.f,static_cast<F32>(getRect().getHeight())-76.f);}
  return p;
 }
 static F32 ringRadius(S32 axis){return 30.f+static_cast<F32>(axis)*17.f;}
 void rebuild(){
  mPoints.clear();auto& s=AurexaPose::session();auto* av=AurexaPose::avatar();if(!av || (mWorld && !s.handles))return;
  for(const auto& e:s.bones)if(AurexaPose::included(e.first))if(auto* j=av->getJoint(e.first)){
   LLCoordGL screen;if(LLViewerCamera::getInstance()->projectPosAgentToScreen(j->getWorldPosition(),screen,false)){
    if(mWorld && (covered(screen.mX,screen.mY) || !gViewerWindow->getWorldViewRectScaled().pointInRect(screen.mX,screen.mY)))continue;
    mPoints[e.first]=Point{static_cast<F32>(screen.mX),static_cast<F32>(screen.mY)};
   }
  }
  if(!mWorld && !mPoints.empty()){
   F32 left=mPoints.begin()->second.x,right=left,bottom=mPoints.begin()->second.y,top=bottom;
   for(const auto& p:mPoints){left=llmin(left,p.second.x);right=llmax(right,p.second.x);bottom=llmin(bottom,p.second.y);top=llmax(top,p.second.y);}
   F32 scale=llmin((getRect().getWidth()-96.f)/llmax(1.f,right-left),(getRect().getHeight()-96.f)/llmax(1.f,top-bottom));
   for(auto& p:mPoints){p.second.x=(p.second.x-(left+right)*.5f)*scale+getRect().getWidth()*.5f;p.second.y=(p.second.y-(bottom+top)*.5f)*scale+getRect().getHeight()*.5f;}
  }
  auto point=mPoints.find(s.selected);if(point==mPoints.end())return;
  Point center=controlCenter(point->second);
  mAxes[0]={center.x+42.f,center.y};
  mAxes[1]={center.x,center.y+42.f};
  mAxes[2]={center.x-30.f,center.y-30.f};
 }
 bool mWorld,mMove=false;S32 mAxis=0;Point mLast,mCenter;LLVector3 mValues;LLUUID mTarget;std::string mBone;
 std::map<std::string,Point> mPoints;Point mAxes[3];
};
}
LLFloaterAurexaPose::~LLFloaterAurexaPose(){end();}
void LLFloaterAurexaPose::end(){
 if(gFocusMgr.childHasMouseCapture(this))gFocusMgr.setMouseCapture(nullptr);
 if(auto* overlay=mOverlay.get()){if(gFocusMgr.childHasMouseCapture(overlay))gFocusMgr.setMouseCapture(nullptr);delete overlay;}mOverlay.markDead();AurexaPose::stop();
}
void LLFloaterAurexaPose::onClose(bool){end();}
void LLFloaterAurexaPose::targets(){
 auto* combo=getChild<LLComboBox>("target");combo->removeall();combo->add("My avatar",gAgent.getID());
 uuid_vec_t ids;LLWorld::getInstance()->getAvatars(&ids,nullptr,gAgent.getPositionGlobal(),96.f);
 for(const auto& id:ids)if(id!=gAgent.getID()){LLAvatarName name;std::string label=id.asString();if(LLAvatarNameCache::get(id,&name))label=name.getDisplayName();combo->add(label,id);}
 combo->setValue(gAgent.getID());
}
void LLFloaterAurexaPose::bones(){
 auto* list=getChild<LLScrollListCtrl>("bones");list->deleteAllItems();std::string search=getChild<LLLineEditor>("search")->getText();LLStringUtil::toLower(search);
 for(const auto& e:AurexaPose::session().bones){std::string lower=e.first+" "+boneLabel(e.first);LLStringUtil::toLower(lower);if(!AurexaPose::included(e.first) || (!search.empty() && lower.find(search)==std::string::npos))continue;LLSD row;row["value"]=e.first;row["columns"][0]["column"]="bone";row["columns"][0]["value"]=boneLabel(e.first);list->addElement(row);}
 list->setValue(AurexaPose::session().selected);
}
void LLFloaterAurexaPose::saved(){auto* combo=getChild<LLComboBox>("saved");combo->removeall();LLSD library=gSavedSettings.getLLSD("AurexaSavedPoses");for(auto i=library.beginMap();i!=library.endMap();++i)combo->add(i->first,i->first);}
void LLFloaterAurexaPose::controls(){
 auto v=AurexaPose::values();mDisplayed=v;bool move=AurexaPose::session().move;const char* ids[]={"x","y","z"};
 for(S32 i=0;i<3;++i){auto* slider=getChild<LLSliderCtrl>(ids[i]);slider->setMinValue(move?-2.f:-180.f);slider->setMaxValue(move?2.f:180.f);slider->setIncrement(move?.001f:.5f);slider->setValue(v.mV[i]);}
 getChild<LLTextBox>("selected")->setText(AurexaPose::session().selected.empty()?std::string("Select a joint"):boneLabel(AurexaPose::session().selected)+"  /  "+AurexaPose::session().selected);
 getChild<LLTextBox>("units")->setText(std::string(move ? "Position offset in metres - small changes recommended" : "Rotation in degrees - drag a ring or use the +/- buttons"));
 const char* rotateLabels[]={"X / Roll","Y / Pitch","Z / Yaw"};
 const char* moveLabels[]={"X offset","Y offset","Z offset"};
 for(S32 i=0;i<3;++i){
  auto* slider=getChild<LLSliderCtrl>(ids[i]);
  slider->setLabel(std::string(move?moveLabels[i]:rotateLabels[i]));
  slider->setToolTip(std::string(move?"Local position offset in metres. Small changes avoid stretching.":"Local joint rotation in degrees. Orientation depends on the joint. Drag a ring, use +/- or type a value."));
 }
}
bool LLFloaterAurexaPose::postBuild(){
 auto* host=getChild<LLPanel>("preview");PoseCanvas::Params p;p.name="skeleton_preview";p.rect=host->getLocalRect();p.follows.flags=FOLLOWS_ALL;p.mouse_opaque=true;host->addChild(new PoseCanvas(p,false));
 getChild<LLButton>("refresh")->setClickedCallback([this](LLUICtrl*,const LLSD&){targets();});
 getChild<LLButton>("start")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaPose::start(getChild<LLComboBox>("target")->getValue().asUUID());getChild<LLComboBox>("group")->setValue(AurexaPose::session().group);getChild<LLLineEditor>("search")->setValue(std::string());bones();controls();});
 getChild<LLButton>("end")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::stop();});
 getChild<LLCheckBoxCtrl>("fine")->setCommitCallback([this](LLUICtrl*,const LLSD&){AurexaPose::session().fine=getChild<LLCheckBoxCtrl>("fine")->getValue().asBoolean();});
 getChild<LLComboBox>("group")->setCommitCallback([this](LLUICtrl*,const LLSD&){auto& state=AurexaPose::session();state.group=getChild<LLComboBox>("group")->getValue().asString();
  if(!AurexaPose::included(state.selected)){
   state.selected.clear();for(const auto& e:state.bones)if(AurexaPose::included(e.first)){state.selected=e.first;break;}
  }
  bones();controls();});
 getChild<LLScrollListCtrl>("bones")->setCommitCallback([this](LLUICtrl*,const LLSD&){AurexaPose::session().selected=getChild<LLScrollListCtrl>("bones")->getSelectedValue().asString();controls();});
 getChild<LLButton>("rotate_mode")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaPose::session().move=false;controls();});
 getChild<LLButton>("move_mode")->setClickedCallback([this](LLUICtrl*,const LLSD&){AurexaPose::session().move=true;controls();});
 const char* axes[]={"x","y","z"};
 for(S32 axis=0;axis<3;++axis)for(S32 direction:{-1,1}){
  std::string id=std::string(axes[axis])+(direction<0?"_less":"_more");
  getChild<LLButton>(id)->setClickedCallback([this,axis,direction](LLUICtrl*,const LLSD&){
   auto& state=AurexaPose::session();auto v=AurexaPose::values();
   F32 step=state.move?(state.fine?.001f:.01f):(state.fine?.5f:5.f);
   v.mV[axis]+=static_cast<F32>(direction)*step;AurexaPose::checkpoint();AurexaPose::edit(v);controls();
  });
 }
 getChild<LLCheckBoxCtrl>("handles")->setCommitCallback([this](LLUICtrl*,const LLSD&){AurexaPose::session().handles=getChild<LLCheckBoxCtrl>("handles")->getValue().asBoolean();});
 for(const char* id:{"x","y","z"})getChild<LLSliderCtrl>(id)->setCommitCallback([this](LLUICtrl*,const LLSD&){
  if(!mSliderTransaction)AurexaPose::checkpoint();mSliderTransaction=gFocusMgr.getMouseCapture()!=nullptr;
  AurexaPose::edit(LLVector3(static_cast<F32>(getChild<LLSliderCtrl>("x")->getValue().asReal()),static_cast<F32>(getChild<LLSliderCtrl>("y")->getValue().asReal()),static_cast<F32>(getChild<LLSliderCtrl>("z")->getValue().asReal())));
 });
 getChild<LLButton>("undo")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::undo();});getChild<LLButton>("redo")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::undo(true);});
 getChild<LLButton>("reset_bone")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::reset(false);});getChild<LLButton>("reset_all")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::reset(true);});getChild<LLButton>("mirror")->setClickedCallback([](LLUICtrl*,const LLSD&){AurexaPose::mirror();});
 getChild<LLButton>("save")->setClickedCallback([this](LLUICtrl*,const LLSD&){
  std::string name=getChild<LLLineEditor>("pose_name")->getText();LLStringUtil::trim(name);if(name.empty() || name.size()>80 || AurexaPose::session().bones.empty()){AurexaPose::session().message="Start a pose and enter a name (up to 80 characters).";return;}
  LLSD library=gSavedSettings.getLLSD("AurexaSavedPoses");if(library.has(name)){AurexaPose::session().message="That name exists. Choose a new name to keep both poses.";return;}if(library.size()>=128){AurexaPose::session().message="Pose library full (128). Export and remove an old pose.";return;}
  library[name]=AurexaPose::snapshot();gSavedSettings.setLLSD("AurexaSavedPoses",library);gSavedSettings.saveToFile(gSavedSettings.getString("ClientSettingsFile"),true);saved();getChild<LLComboBox>("saved")->setValue(name);AurexaPose::session().message="Saved locally: "+name;
 });
 getChild<LLButton>("load")->setClickedCallback([this](LLUICtrl*,const LLSD&){if(AurexaPose::session().bones.empty()){AurexaPose::session().message="Start posing an avatar first.";return;}AurexaPose::load(gSavedSettings.getLLSD("AurexaSavedPoses")[getChild<LLComboBox>("saved")->getValue().asString()]);});
 getChild<LLButton>("delete")->setClickedCallback([this](LLUICtrl*,const LLSD&){LLSD library=gSavedSettings.getLLSD("AurexaSavedPoses");library.erase(getChild<LLComboBox>("saved")->getValue().asString());gSavedSettings.setLLSD("AurexaSavedPoses",library);gSavedSettings.saveToFile(gSavedSettings.getString("ClientSettingsFile"),true);saved();});
 getChild<LLButton>("import")->setClickedCallback([this](LLUICtrl*,const LLSD&){file(true);});getChild<LLButton>("export")->setClickedCallback([this](LLUICtrl*,const LLSD&){file(false);});return true;
}
void LLFloaterAurexaPose::onOpen(const LLSD&){
 if(!mPositioned){const LLRect bounds=gViewerWindow->getRootView()->getLocalRect();setOrigin(llmax(0,bounds.getWidth()-getRect().getWidth()-12),llmax(0,bounds.getHeight()-getRect().getHeight()-40));mPositioned=true;}
 targets();saved();getChild<LLComboBox>("group")->setValue(AurexaPose::session().group);controls();if(gFloaterView)gFloaterView->adjustToFitScreen(this,false);if(mOverlay.isDead()){
  auto* root=gViewerWindow->getRootView();PoseCanvas::Params p;p.name="aurexa_pose_handles";p.rect=root->getLocalRect();p.follows.flags=FOLLOWS_ALL;p.mouse_opaque=false;auto* overlay=new PoseCanvas(p,true);root->addChildInBack(overlay);mOverlay=overlay->getHandle();
 }
}
void LLFloaterAurexaPose::draw(){
 auto& s=AurexaPose::session();if(s.target.notNull() && !AurexaPose::avatar()){AurexaPose::stop();s.message="Avatar left view. Pose session ended.";}
 std::string editing="Ready - choose an avatar, then Start posing";
 if(s.target.notNull()){LLAvatarName name;editing="Movement locked / Local only / "+(LLAvatarNameCache::get(s.target,&name)?name.getDisplayName():s.target.asString());}
 getChild<LLTextBox>("intro")->setText(editing);
 std::string search=getChild<LLLineEditor>("search")->getText();
 if(mTarget!=s.target || mGroup!=s.group || mSearch!=search){mTarget=s.target;mGroup=s.group;mSearch=search;bones();}
 if(mSelected!=s.selected){mSelected=s.selected;getChild<LLScrollListCtrl>("bones")->setValue(s.selected);controls();}
 if(!gFocusMgr.getMouseCapture())mSliderTransaction=false;
 if(!mSliderTransaction && AurexaPose::values()!=mDisplayed)controls();
 getChild<LLTextBox>("status")->setText(s.message);
 getChild<LLButton>("rotate_mode")->setToggleState(!s.move);
 getChild<LLButton>("move_mode")->setToggleState(s.move);
 bool active=!s.bones.empty();
 getChild<LLCheckBoxCtrl>("fine")->setValue(s.fine);
 getChild<LLCheckBoxCtrl>("handles")->setValue(s.handles);
 getChild<LLButton>("end")->setEnabled(active);
 for(const char* id:{"x_less","x_more","y_less","y_more","z_less","z_more"})getChild<LLButton>(id)->setEnabled(active && !s.selected.empty());
 for(const char* id:{"undo","redo","reset_all","save","load","export","import"})getChild<LLUICtrl>(id)->setEnabled(active);
 for(const char* id:{"x","y","z","reset_bone","mirror"})getChild<LLUICtrl>(id)->setEnabled(active && !s.selected.empty());
 LLFloater::draw();
}
void LLFloaterAurexaPose::file(bool importing){
 if(AurexaPose::session().bones.empty()){AurexaPose::session().message="Start posing an avatar first.";return;}
 auto& picker=LLFilePicker::instance();
 if(importing){
  if(!picker.getOpenFile(LLFilePicker::FFLOAD_XML))return;llifstream input(picker.getFirstFile(),std::ios::binary);input.seekg(0,std::ios::end);auto size=input.tellg();if(size<0 || size>1024*1024){AurexaPose::session().message="Pose file rejected: maximum size is 1 MB.";return;}input.seekg(0);
  LLSD pose;if(LLSDSerialize::fromXML(pose,input)>0 && AurexaPose::load(pose))AurexaPose::session().message="Imported pose. Save with a name to keep it in your library.";else AurexaPose::session().message="Import failed: invalid or incompatible Aelo pose XML.";
 }else{
  if(!picker.getSaveFile(LLFilePicker::FFSAVE_XML,"Aurexa-pose.xml"))return;llofstream output(picker.getFirstFile(),std::ios::binary);LLSDSerialize::toPrettyXML(AurexaPose::snapshot(),output);output.flush();AurexaPose::session().message=output.good()?"Pose exported as Aelo XML (not an uploaded SL animation).":"Could not write pose file.";
 }
}
