// SPDX-License-Identifier: LGPL-2.1-only
#include "llviewerprecompiledheaders.h"
#include "llaelosurfaceplacement.h"
#include "llaurexarlv.h"
#include "llagent.h"
#include "llbutton.h"
#include "llcombobox.h"
#include "lldrawable.h"
#include "llface.h"
#include "llfloaterreg.h"
#include "llfocusmgr.h"
#include "llrender.h"
#include "llselectmgr.h"
#include "llspinctrl.h"
#include "llstartup.h"
#include "llsurface.h"
#include "lltextbox.h"
#include "lltool.h"
#include "lltoolmgr.h"
#include "llviewercontrol.h"
#include "llviewerdisplay.h"
#include "llviewerobject.h"
#include "llviewerobjectlist.h"
#include "llviewerregion.h"
#include "llviewershadermgr.h"
#include "llviewertexture.h"
#include "llviewerwindow.h"
#include "pipeline.h"
#include <array>
#include <cmath>
#include <limits>
#include <set>

namespace AeloSurfacePlacement
{
namespace
{
struct State
{
    LLUUID object, region, agent, session;
    LLVector3d original, candidate, hit;
    LLQuaternion rotation, candidateRotation;
    LLVector3 normal{0.f,0.f,1.f}, minimum, maximum;
    std::vector<LLVector3> corners;
    std::vector<LLUUID> parts;
    struct Transform{LLVector3 position,scale;LLQuaternion rotation;};
    std::vector<Transform> transforms;
    bool armed=false, preview=false, captured=false;
    std::string message="Select one modifiable world object, then choose Preview surface.";
} state;

LLViewerObject* object()
{
    auto* value=gObjectList.findObject(state.object);
    if(!value||value->isDead()||value->isAvatar()||value->isAttachment()||value->getRootEdit()!=value||
       !value->permModify()||!value->permMove()||!gAgent.getRegion()||value->getRegion()!=gAgent.getRegion()||
       state.region!=gAgent.getRegion()->getRegionID()||state.agent!=gAgent.getID()||
       state.session!=gAgent.getSessionID()||AurexaRLV::blocked("edit")||gDisconnected||
       gSavedSettings.getBOOL("EditLinkedParts")||LLSelectMgr::instance().getTEMode())return nullptr;
    auto selection=LLSelectMgr::instance().getSelection();
    if(selection->isEmpty())return nullptr;
    for(auto it=selection->begin();it!=selection->end();++it)
        if(!(*it)->getObject()||(*it)->getObject()->getRootEdit()!=value)return nullptr;
    if((value->getPositionGlobal()-state.original).length()>.005)return nullptr;
    for(std::size_t i=0;i<state.parts.size();++i)
    {
        auto* part=gObjectList.findObject(state.parts[i]);const auto& saved=state.transforms[i];
        if(!part||part->isDead()||part->getRootEdit()!=value||
           (part->getPositionRegion()-saved.position).lengthSquared()>.000025f||
           (part->getScale()-saved.scale).lengthSquared()>.000001f)return nullptr;
        F32 rotationDot=0.f;for(S32 axis=0;axis<4;++axis)rotationDot+=part->getRotationRegion().mQ[axis]*saved.rotation.mQ[axis];
        if(std::abs(rotationDot)<.99999f)return nullptr;
    }
    F32 dot=0.f;for(S32 i=0;i<4;++i)dot+=value->getRotationRegion().mQ[i]*state.rotation.mQ[i];
    return std::abs(dot)>.99999f?value:nullptr;
}

bool capture()
{
    state.preview=state.armed=state.captured=false;state.corners.clear();state.parts.clear();state.transforms.clear();
    auto* first=LLSelectMgr::instance().getSelection()->getFirstRootObject();
    if(!first||!gAgent.getRegion())return false;
    state.object=first->getID();state.region=gAgent.getRegion()->getRegionID();
    state.agent=gAgent.getID();state.session=gAgent.getSessionID();
    state.original=first->getPositionGlobal();state.rotation=first->getRotationRegion();
    if(!object())return false;
    std::vector<LLViewerObject*> pending{first};std::set<LLUUID> seen;
    state.minimum.set(std::numeric_limits<F32>::max(),std::numeric_limits<F32>::max(),std::numeric_limits<F32>::max());
    state.maximum=-state.minimum;
    const auto origin=first->getRenderPosition();
    while(!pending.empty())
    {
        auto* part=pending.back();pending.pop_back();
        if(!part||part->isDead()||!seen.insert(part->getID()).second)continue;
        if(seen.size()>256){state.message="This linkset is too large for a placement preview.";return false;}
        state.parts.push_back(part->getID());
        state.transforms.push_back({part->getPositionRegion(),part->getScale(),part->getRotationRegion()});
        const auto box=part->getBoundingBoxAgent();
        const auto lo=box.getMinLocal(),hi=box.getMaxLocal();
        for(S32 i=0;i<8;++i)
        {
            LLVector3 point((i&1)?hi.mV[0]:lo.mV[0],(i&2)?hi.mV[1]:lo.mV[1],(i&4)?hi.mV[2]:lo.mV[2]);
            point=(box.localToAgent(point)-origin)*~state.rotation;
            if(!point.isFinite())return false;
            state.corners.push_back(point);
            for(S32 a=0;a<3;++a){state.minimum.mV[a]=llmin(state.minimum.mV[a],point.mV[a]);state.maximum.mV[a]=llmax(state.maximum.mV[a],point.mV[a]);}
        }
        for(const auto& child:part->getChildren())pending.push_back(child.get());
    }
    state.captured=!state.corners.empty();return state.captured;
}

void solve()
{
    auto* ui=LLFloaterReg::findInstance("aelo_surface_placement");
    if(!ui||!state.preview||!object())return;
    const auto face=ui->getChild<LLComboBox>("contact_face")->getValue().asString();
    LLVector3 axis=face=="back"?LLVector3(1.f,0.f,0.f):face=="side"?LLVector3(0.f,1.f,0.f):LLVector3(0.f,0.f,1.f);
    LLQuaternion align;align.shortestArc(axis*state.rotation,state.normal);
    const F32 angle=F32(ui->getChild<LLSpinCtrl>("turn")->getValue().asReal())*DEG_TO_RAD;
    state.candidateRotation=state.rotation*align*LLQuaternion(angle,state.normal);
    F32 minimum=std::numeric_limits<F32>::max();
    for(const auto& point:state.corners)minimum=llmin(minimum,(point*state.candidateRotation)*state.normal);
    LLVector3 point=gAgent.getPosAgentFromGlobal(state.hit);
    const F32 grid=F32(ui->getChild<LLSpinCtrl>("grid")->getValue().asReal());
    if(grid>=.001f)
    {
        LLVector3 tangent=state.normal%LLVector3(0.f,0.f,1.f);
        if(tangent.lengthSquared()<.01f)tangent=LLVector3(1.f,0.f,0.f);
        tangent.normalize();LLVector3 across=state.normal%tangent;across.normalize();
        for(const auto& basis:{tangent,across}){const F32 distance=point*basis;point+=basis*(std::round(distance/grid)*grid-distance);}
    }
    const F32 gap=F32(ui->getChild<LLSpinCtrl>("gap")->getValue().asReal());
    point+=state.normal*(gap-minimum);state.candidate=gAgent.getPosGlobalFromAgent(point);
    if(!state.candidate.isFinite()||(state.candidate-state.original).length()>64.)
    {state.preview=false;state.message="Choose a surface within 64 metres of the selected object.";}
    else if(!gAgent.getRegion()->pointInRegionGlobal(state.candidate))
    {state.preview=false;state.message="Keep the placement inside the current region.";}
}

class SurfaceTool final:public LLTool
{
public:
    SurfaceTool():LLTool("aelo_surface_placement"){}
    bool handleMouseDown(S32 x,S32 y,MASK mask) override
    {
        if(mask&MASK_ALT)return LLTool::handleMouseDown(x,y,mask);
        if(!state.armed||!object()){cancel();return true;}
        auto pick=gViewerWindow->pickImmediate(x,y,false,false,false,true);
        pick.getSurfaceInfo();auto target=pick.getObject();
        if(!pick.isValid()||pick.mPickHUD||(target&&(target->isAvatar()||target->isAttachment()||target->getRootEdit()->getID()==state.object)))
        {state.message="Click a different world surface or the ground.";return true;}
        if(pick.mPickType==LLPickInfo::PICK_LAND)
        {
            auto* region=gAgent.getRegion();
            if(!region||!region->pointInRegionGlobal(pick.mPosGlobal))
            {state.message="Choose ground inside the current region.";return true;}
            // The generic camera pick offsets terrain upward and has no face
            // normal. Resolve the actual terrain contact, including slopes.
            auto& land=region->getLand();
            pick.mPosGlobal.mdV[2]=land.resolveHeightGlobal(pick.mPosGlobal);
            pick.mNormal=land.resolveNormalGlobal(pick.mPosGlobal);
        }
        if(!pick.mPosGlobal.isFinite()||!pick.mNormal.isFinite()||pick.mNormal.lengthSquared()<.1f)
        {state.message="This surface has no usable normal. Choose another surface.";return true;}
        state.hit=pick.mPosGlobal;state.normal=pick.mNormal;state.normal.normalize();
        state.preview=true;state.armed=false;solve();
        LLToolMgr::instance().clearTransientTool();
        if(state.preview)state.message="Ghost preview only. Adjust the contact face, rotation, gap or grid, then Apply placement.";
        return true;
    }
    bool handleRightMouseDown(S32,S32,MASK) override {cancel();return true;}
    bool handleKey(KEY key,MASK) override {if(key!=KEY_ESCAPE)return false;cancel();return true;}
    void handleDeselect() override {state.armed=false;}
};
LLPointer<SurfaceTool> tool;

void apply()
{
    auto* value=object();
    if(!value||!state.preview){cancel();state.message="Selection, permissions or object position changed. Preview the surface again.";return;}
    solve();if(!state.preview)return;
    auto& manager=LLSelectMgr::instance();manager.saveSelectedObjectTransform(SELECT_ACTION_TYPE_MOVE);
    value->setRotation(state.candidateRotation);
    value->setPositionGlobal(state.candidate);
    manager.sendMultipleUpdate(UPD_POSITION|UPD_ROTATION);
    state.preview=state.captured=false;state.message="Placement sent using normal edit permissions. Native Undo is available from Edit Studio.";
}
}

void cancel()
{
    state.armed=state.preview=state.captured=false;state.corners.clear();state.parts.clear();state.transforms.clear();
    if(tool.notNull()&&LLToolMgr::instance().getCurrentTool()==tool.get())LLToolMgr::instance().clearTransientTool();
    state.message="Placement preview cancelled. The world object was not moved.";
}

bool Floater::postBuild()
{
    getChild<LLButton>("preview")->setClickedCallback([](LLUICtrl*,const LLSD&)
    {
        if(!capture()){state.message="Select exactly one modifiable, movable world object or linkset first.";return;}
        if(tool.isNull())tool=new SurfaceTool;
        state.armed=true;state.message="Click the surface the object should rest against. Right-click or Esc cancels.";
        LLToolMgr::instance().setTransientTool(tool.get());gFocusMgr.setKeyboardFocus(nullptr);
    });
    getChild<LLButton>("apply")->setClickedCallback([](LLUICtrl*,const LLSD&){apply();});
    getChild<LLButton>("cancel")->setClickedCallback([](LLUICtrl*,const LLSD&){cancel();});
    for(const auto* name:{"gap","turn","grid","contact_face"})getChild<LLUICtrl>(name)->setCommitCallback([](LLUICtrl*,const LLSD&){solve();});
    return true;
}
void Floater::draw()
{
    if((state.armed||state.preview)&&!object()){cancel();state.message="Selection or region changed. Choose the object and preview again.";}
    getChild<LLButton>("apply")->setEnabled(state.preview&&!state.armed);
    getChild<LLTextBox>("status")->setText(state.message);LLFloater::draw();
}
void Floater::onClose(bool quitting){cancel();LLFloater::onClose(quitting);}

void render()
{
    if(!state.preview||!object()||LLPipeline::sReflectionRender||LLPipeline::sShadowRender||LLPipeline::sRenderingHUDs)return;
    LLGLDepthTest depth(GL_TRUE,GL_FALSE);LLGLEnable blend(GL_BLEND);
    auto* previous=LLGLSLShader::sCurBoundShaderPtr;gGL.flush();gUIProgram.bind();
    gGL.setSceneBlendType(LLRender::BT_ALPHA);
    const auto destination=gAgent.getPosAgentFromGlobal(state.candidate),origin=gAgent.getPosAgentFromGlobal(state.original);
    gGL.pushMatrix();gGL.translatef(destination.mV[0],destination.mV[1],destination.mV[2]);
    LLMatrix4 delta(~state.rotation*state.candidateRotation);gGL.multMatrix((F32*)delta.mMatrix);
    gGL.translatef(-origin.mV[0],-origin.mV[1],-origin.mV[2]);
    S32 faces=0;
    for(const auto& id:state.parts)if(auto* part=gObjectList.findObject(id);part&&part->mDrawable)
        for(S32 i=0;i<part->mDrawable->getNumFaces()&&faces<2048;++i,++faces)
            if(auto* face=part->mDrawable->getFace(i))face->renderSelected(LLViewerTexture::sNullImagep,LLColor4(.2f,.8f,1.f,.32f));
    gGL.popMatrix();gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    std::array<LLVector3,8> corners;
    for(S32 i=0;i<8;++i)corners[i]=destination+LLVector3((i&1)?state.maximum.mV[0]:state.minimum.mV[0],(i&2)?state.maximum.mV[1]:state.minimum.mV[1],(i&4)?state.maximum.mV[2]:state.minimum.mV[2])*state.candidateRotation;
    gGL.color4f(.3f,.9f,1.f,.9f);gGL.begin(LLRender::LINES);
    for(S32 i=0;i<8;++i)for(S32 bit=1;bit<=4;bit*=2)if(!(i&bit)){gGL.vertex3fv(corners[i].mV);gGL.vertex3fv(corners[i|bit].mV);}
    gGL.end();gGL.flush();if(previous)previous->bind();else gUIProgram.unbind();
}
}
