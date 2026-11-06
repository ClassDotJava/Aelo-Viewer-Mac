/** Bounded mesh detection, no object edits or face selection.
 * SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexashoes.h"
#include "llaurexashoecontact.h"
#include "llaurexapose.h"
#include "llagent.h"
#include "llvoavatarself.h"
#include "llviewerjointattachment.h"
#include "llvovolume.h"
#include "llviewercontrol.h"
#include "llvolume.h"
#include "lltextureentry.h"
#include "llgltfmaterial.h"
#include "llmodel.h"
#include "llskinningutil.h"
#include "llmatrix4a.h"
#include "lljoint.h"
#include <vector>
#include <cmath>
#include <algorithm>
#include <set>
namespace {
std::string message="Automatic shoe height is off.";
bool once=false;F64 onceUntil=0.;
LLUUID owner;bool running=false;F32 original=0.f,last=0.f;F64 next=0.,last_send=0.;
// Attachment anchors are not a rigged shoe's rendered position. Prefer meshes
// with a small lower-leg joint palette before spending the bounded sample budget
// on full bodies and other attachments.
S32 priority(LLViewerObject* object){
    const auto* mesh=dynamic_cast<LLVOVolume*>(object);if(!mesh)return 2;
    const auto* skin=mesh->getSkinInfo();if(!skin)return 1;
    for(const auto& name:skin->mJointNames)
        if(name.find("mFoot")==0||name.find("mToe")==0||name.find("mAnkle")==0)
            return skin->mJointNames.size()<=24?0:2;
    return 2;
}
}
const std::string& AurexaShoes::status(){return message;}
void AurexaShoes::snapOnce(){once=true;onceUntil=LLFrameTimer::getTotalSeconds()+10.;next=0.;message="Waiting for stable loaded shoe contact...";}
void AurexaShoes::update()
{
    if(!isAgentAvatarValid())return;
    auto* av=gAgentAvatarp.get();const F64 now=LLFrameTimer::getTotalSeconds();
    if(owner!=gAgent.getID()){owner=gAgent.getID();running=false;next=0.;}
    if(once&&now>onceUntil){once=false;message="Snap timed out. Stand still with loaded shoe mesh and try again.";}
    const bool automatic=gSavedSettings.getBOOL("AurexaAutoShoeHeight");
    const bool enabled=automatic||once;
    F32 current=av->getHoverOffset().mV[VZ];
    if(!enabled){
        if(running && fabsf(current-last)<.025f)av->setHoverOffset(LLVector3(0.f,0.f,original),true);
        running=false;message="Automatic shoe height is off. Manual hover height is available.";return;
    }
    if(!running){running=true;original=current;last=current;next=0.;}
    if(fabsf(current-last)>.025f){
        gSavedSettings.setBOOL("AurexaAutoShoeHeight",false);running=false;once=false;
        message="Paused: you changed hover height manually. Enable again to resume.";return;
    }
    if(now<next)return;next=now+.35;
    if(!av->getRegion() || av->isSitting() || gAgent.getFlying() || AurexaPose::isTarget(*av) || av->getVelocity().length()>.4f){
        message="Holding height while moving, sitting, flying or posing.";return;
    }
    LLJoint* left=av->getJoint("mFootLeft");LLJoint* right=av->getJoint("mFootRight");
    if(!left || !right){message="Waiting for the avatar skeleton.";return;}
    const LLVector3 feet[2]={left->getWorldPosition(),right->getWorldPosition()};
    if(fabsf(feet[0].mV[VZ]-feet[1].mV[VZ])>.16f){message="Holding height: feet are on different levels.";return;}
    F32 soles[2]={100000.f,100000.f};S32 counts[2]={0,0};S32 budget=60000;S32 inspected=0,nearby=0;std::vector<F32> samples[2];
    std::vector<LLViewerObject*> objects;
    for(const auto& attachment:av->mAttachmentPoints)
        if(attachment.second && !attachment.second->getIsHUDAttachment())
            for(const auto& object:attachment.second->mAttachedObjects)objects.push_back(object.get());
    std::set<LLViewerObject*> seen(objects.begin(),objects.end());
    for(size_t index=0;index<objects.size()&&index<128;++index)if(objects[index])for(const auto& child:objects[index]->getChildren())if(objects.size()<128&&child&&seen.insert(child.get()).second)objects.push_back(child.get());
    std::stable_sort(objects.begin(),objects.end(),[&](LLViewerObject* a,LLViewerObject* b){if(!a)return false;if(!b)return true;const S32 pa=priority(a),pb=priority(b);if(pa!=pb)return pa<pb;return (a->getRenderPosition()-feet[0]).lengthSquared()<(b->getRenderPosition()-feet[0]).lengthSquared();});
    for(size_t index=0;index<objects.size() && index<128 && budget>0;++index){
        auto* object=objects[index];if(!object || object->isDead())continue;

        auto* mesh=dynamic_cast<LLVOVolume*>(object);if(!mesh || !mesh->mDrawable)continue;
        LLVolume* volume=mesh->getVolume();if(!volume)continue;++inspected;
        std::size_t vertices=0;for(S32 face=0;face<volume->getNumVolumeFaces();++face)vertices+=std::size_t(llmax(0,volume->getVolumeFace(face).mNumVertices));
        if(vertices<3)continue;
        const bool rigged=mesh->isRiggedMesh();
        const auto* skin=rigged?mesh->getSkinInfo():nullptr;
        LLMatrix4a palette[LL_MAX_JOINTS_PER_MESH_OBJECT];U32 joints=0;
        if(rigged){
            if(!skin||mesh->getAvatar()!=av)continue;
            joints=LLSkinningUtil::getMeshJointCount(skin);
            if(joints==0||joints>LL_MAX_JOINTS_PER_MESH_OBJECT||skin->mInvBindMatrix.size()<joints)continue;
            LLSkinningUtil::initSkinningMatrixPalette(palette,S32(joints),skin,av);
        }
        F32 low=100000.f,high=-100000.f;std::vector<LLVector3> points;points.reserve(2048);
        for(S32 face=0;face<volume->getNumVolumeFaces();++face){
            if(face>=mesh->getNumTEs())continue;
            const auto* te=mesh->getTE(U8(face));if(!te)continue;
            const auto* material=te->getGLTFRenderMaterial();
            if(!AurexaShoeContact::visibleFace(te->getColor().mV[3],material!=nullptr,
                material&&material->mAlphaMode==LLGLTFMaterial::ALPHA_MODE_OPAQUE,material?material->mBaseColor.mV[3]:1.f))continue;
            const auto& geometry=volume->getVolumeFace(face);if(!geometry.mPositions)continue;
            const S32 faceSamples=llmin(geometry.mNumVertices,llmax(3,S32(2048.0*F64(geometry.mNumVertices)/F64(vertices))));
            for(S32 sample=0;sample<faceSamples && budget>0;++sample){
                const S32 i=AurexaShoeContact::sampleVertex(geometry.mNumVertices,sample,faceSamples);
                if(i<0)continue;
                --budget;
                LLVector3 p;
                if(rigged){
                    if(!geometry.mWeights||!AurexaShoeContact::validSkinWeights(geometry.mWeights[i].getF32ptr(),S32(joints)))continue;
                    LLMatrix4a transform;LLVector4a bound,posed;
                    LLSkinningUtil::getPerVertexSkinMatrix(geometry.mWeights[i].getF32ptr(),palette,false,transform,joints);
                    skin->mBindShapeMatrix.affineTransform(geometry.mPositions[i],bound);
                    transform.affineTransform(bound,posed);p=LLVector3(posed.getF32ptr());
                }else p=mesh->volumePositionToAgent(LLVector3(geometry.mPositions[i].getF32ptr()));
                if(!p.isFinite())continue;low=llmin(low,p.mV[VZ]);high=llmax(high,p.mV[VZ]);points.push_back(p);
            }
        }
        // Reject full bodies, skirts and tall objects rather than mistaking them for shoes.
        if(high-low>1.25f || high<llmin(feet[0].mV[VZ],feet[1].mV[VZ])-1.f)continue;++nearby;
        for(const auto& p:points){
            const F32 dl=(p.mV[VX]-feet[0].mV[VX])*(p.mV[VX]-feet[0].mV[VX])+(p.mV[VY]-feet[0].mV[VY])*(p.mV[VY]-feet[0].mV[VY]);
            const F32 dr=(p.mV[VX]-feet[1].mV[VX])*(p.mV[VX]-feet[1].mV[VX])+(p.mV[VY]-feet[1].mV[VY])*(p.mV[VY]-feet[1].mV[VY]);
            const S32 f=AurexaShoeContact::sampleFoot(dl,dr,p.mV[VZ]-feet[0].mV[VZ],p.mV[VZ]-feet[1].mV[VZ]);
            if(f>=0){samples[f].push_back(p.mV[VZ]);++counts[f];}
        }
    }
    if(counts[0]<3 || counts[1]<3){message=llformat("Shoe scan: %d loaded objects, %d candidates, %d/%d foot samples. Stand still while shoes load.",inspected,nearby,counts[0],counts[1]);return;}
    for(S32 f=0;f<2;++f){std::sort(samples[f].begin(),samples[f].end());soles[f]=samples[f][samples[f].size()/100];}
    F32 correction=-1000.f;
    for(S32 f=0;f<2;++f){
        LLVector3 ground,normal;av->resolveHeightAgent(feet[f]+LLVector3(0.f,0.f,.2f),ground,normal);
        if(!ground.isFinite() || normal.mV[VZ]<.7f || fabsf(ground.mV[VZ]-feet[f].mV[VZ])>1.f){message="Holding height: uncertain or steep contact surface.";return;}
        correction=llmax(correction,ground.mV[VZ]-soles[f]);
    }
    if(once){
        last=llclamp(current+correction+gSavedSettings.getF32("AurexaShoeBias"),-.3f,gSavedSettings.getF32("AurexaShoeMaxOffset"));
        av->setHoverOffset(LLVector3(0.f,0.f,last),true);once=false;
        if(!automatic)running=false;
        message=llformat("Snapped loaded shoe geometry to ground: %.3f m",last);return;
    }
    last=AurexaShoeContact::advance(current,correction,gSavedSettings.getF32("AurexaShoeBias"),gSavedSettings.getF32("AurexaShoeMaxOffset"),gSavedSettings.getF32("AurexaShoeSmoothing"));
    const bool send=now-last_send>1.;av->setHoverOffset(LLVector3(0.f,0.f,last),send);if(send)last_send=now;
    message=llformat("Mesh contact detected • height %.3f m • %d/%d samples",last,counts[0],counts[1]);
}
