// SPDX-License-Identifier: LGPL-2.1-only
#include "llviewerprecompiledheaders.h"
#include "llrpoutfitcapture.h"
#include "llaurexarlv.h"
#include "rprigpreview/llrprigavatarsnapshot.h"
#include "rprigpreview/llrprigbodycomposition.h"
#include "llagent.h"
#include "llappearancemgr.h"
#include "llbase64.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "llfocusmgr.h"
#include "llfloaterreg.h"
#include "llframetimer.h"
#include "llimagejpeg.h"
#include "llimagepng.h"
#include "lltextbox.h"
#include "llviewercontrol.h"
#include "llvoavatarself.h"
#include "workqueue.h"
#include "glm/gtc/matrix_transform.hpp"

using namespace RPRigPreview;
namespace RPOutfitCards
{
namespace
{
class Stage final : public LLPanel
{
public:
    Stage(const Params& p, Renderer& renderer, Rig& rig, Capture& owner) : LLPanel(p), mRenderer(renderer), mRig(rig), mOwner(owner) {}
    void draw() override { if (mOwner.canPreview()) mRenderer.draw(getRect().getWidth(), getRect().getHeight(), mRig, mOwner.motion(), Hand::Both, 0.f); LLPanel::draw(); }
    bool handleMouseDown(S32 x, S32 y, MASK) override { mX=x; mY=y; gFocusMgr.setMouseCapture(this); return true; }
    bool handleMouseUp(S32, S32, MASK) override { if (hasMouseCapture()) gFocusMgr.setMouseCapture(nullptr); return true; }
    bool handleHover(S32 x, S32 y, MASK) override { if (hasMouseCapture()) { mOwner.orbit(x-mX,y-mY); mX=x; mY=y; } return true; }
    bool handleScrollWheel(S32, S32, S32 clicks) override { mOwner.zoom(clicks); return true; }
private:
    Renderer& mRenderer; Rig& mRig; Capture& mOwner; S32 mX=0,mY=0;
};
std::string encode(const LLPointer<LLImageRaw>& raw, bool transparent)
{
    if (raw.isNull()) return {};
    LLPointer<LLImageFormatted> image;
    if (transparent) image = new LLImagePNG;
    else
    {
        LLPointer<LLImageJPEG> jpeg = new LLImageJPEG; jpeg->setEncodeQuality(84); image = jpeg;
    }
    LLPointer<LLImageRaw> pixels = raw;
    if (!transparent) { pixels = new LLImageRaw(raw->getWidth(),raw->getHeight(),3); pixels->copy(raw.get()); }
    if (!image->encode(pixels, 0.f) || image->getDataSize() > 130000) return {};
    return LLBase64::encode(image->getData(), image->getDataSize());
}
}
void openCapture(const LLUUID& outfit, Captured done)
{
    if (!gSavedSettings.getBOOL("AeloOutfitSpinCards")) return;
    auto* floater = LLFloaterReg::getTypedInstance<Capture>("aelo_outfit_capture");
    if (!floater) return;
    floater->callback(std::move(done)); floater->openFloater(LLSD(outfit));
}
bool Capture::postBuild()
{
    auto* holder = getChild<LLPanel>("stage_holder");
    LLPanel::Params p; p.name = "live_avatar"; p.rect = holder->getLocalRect(); p.follows.flags = FOLLOWS_ALL;
    holder->addChild(new Stage(p, mRenderer, mRig, *this));
    getChild<LLButton>("refresh")->setClickedCallback([this](LLUICtrl*,const LLSD&) { prepare(false); });
    getChild<LLButton>("mannequin")->setClickedCallback([this](LLUICtrl*,const LLSD&) { prepare(true); });
    getChild<LLButton>("capture")->setClickedCallback([this](LLUICtrl*,const LLSD&) { start(); });
    getChild<LLButton>("cancel")->setClickedCallback([this](LLUICtrl*,const LLSD&) { cancel(); status("Capture cancelled. Nothing was uploaded."); });
    getChild<LLButton>("photo_studio")->setClickedCallback([this](LLUICtrl*, const LLSD&)
    {
        cancel(); LLFloaterReg::showInstance("aelo_photo_studio");
        status("Take a still image in Photo Studio, then choose that image in your outfit card.");
    });
    getChild<LLButton>("use")->setClickedCallback([this](LLUICtrl*,const LLSD&)
    {
        if(!mDone) { closeFloater(); return; }
        if (mAngle != 24 || mCapturing || mPoster.isNull()) return;
        const auto callback = mDone; callback(mSpin, mPoster); closeFloater();
    });
    for (const auto* field : {"background", "lighting"})
        getChild<LLComboBox>(field)->setCommitCallback([this](LLUICtrl*,const LLSD&)
        {
            cancel();
            mRenderer.background = static_cast<Background>(getChild<LLComboBox>("background")->getValue().asInteger());
            mRenderer.lighting = static_cast<Lighting>(getChild<LLComboBox>("lighting")->getValue().asInteger());
            mRenderer.invalidate();
        });
    getChild<LLComboBox>("pose")->setCommitCallback([this](LLUICtrl*,const LLSD&)
    {
        cancel(); mMotion=static_cast<Motion>(getChild<LLComboBox>("pose")->getValue().asInteger());
        mRenderer.invalidate();
    });
    return true;
}
void Capture::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key); mSession = gAgent.getSessionID(); mFolder = key.asUUID();
    getChild<LLButton>("use")->setLabel(std::string(mDone ? "Use reviewed capture" : "Done"));
    getChild<LLCheckBoxCtrl>("likeness")->setValue(false);
    prepare(false);
}
void Capture::status(const std::string& text) { getChild<LLTextBox>("status")->setText(text); }
void Capture::cancel()
{
    ++mTicket; mCapturing = mEncoding = false; mSpin = LLSD(); mPoster = nullptr; mAngle = 0;
    // Release readback resources with the viewer's GL context current.
    mRenderer.cancelPixels();
    getChild<LLButton>("use")->setEnabled(!mDone);
}
void Capture::onClose(bool quitting) { cancel(); mRenderer.release(); mScene = {}; mReady = false; mDone = {}; LLFloater::onClose(quitting); }

void Capture::prepare(bool mannequin)
{
    cancel(); mRenderer.release(); mReady = false; mMannequin = mannequin;
    if(mStandard.joints().empty())
    {
        const auto main=LL::WorkQueue::getInstance("mainloop"), worker=LL::WorkQueue::getInstance("General");
        if(!main||!worker) { status("The preview worker is unavailable. Retry later."); return; }
        const auto handle=getHandle();const auto ticket=mTicket;const auto session=mSession;
        status("Loading the local preview rig…");
        main->postTo(worker,[] { Rig rig;rig.loadStandard();return rig; },[handle,ticket,session,mannequin](Rig rig)
        {
            auto* self=dynamic_cast<Capture*>(handle.get());
            if(!self||ticket!=self->mTicket||session!=gAgent.getSessionID()||!self->isInVisibleChain())return;
            if(rig.joints().empty()) { self->status("The standard rig is unavailable. Choose a photo in the card editor.");return; }
            self->mStandard=std::move(rig);self->prepare(mannequin);
        });
        return;
    }
    mRig = mStandard;
    if (!mannequin && (!isAgentAvatarValid() || !gAgentAvatarp->isFullyLoaded() || !mRig.captureSelf(mStandard,true)))
    { status("Your avatar is still loading. Use Refresh avatar when ready."); return; }
    const auto current = LLAppearanceMgr::instance().getBaseOutfitUUID();
    if (!mannequin && mFolder.notNull() && current != mFolder)
    { status("Wear this saved outfit first, then Refresh avatar. The preview can capture only your currently loaded appearance."); return; }
    mScene = standardBody(mStandard,!mannequin);
    if(mScene.surfaces.empty()) { status("The body reference is still loading. Refresh avatar to retry.");return; }
    SnapshotPolicy::Counts used;
    for (const auto& surface : mScene.surfaces)
        if (!SnapshotPolicy::reserve(used, SnapshotPolicy::perOutfit, {surface.vertices.size(), surface.indices.size(), 1}))
        { status("The body reference exceeds the preview limit. Choose Photo Studio for a still image."); mScene = {}; return; }
    ImportedModel worn, declared;
    const auto choices = gSavedPerAccountSettings.getLLSD("AeloRigPreviewBodyParts")[current.asString()];
    const auto isBody = [&choices](const LLUUID& item)
    {
        for (const auto* field : {"part_head", "part_body", "part_hands", "part_feet"})
            if (choices[field].asUUID() == item) return true;
        return false;
    };
    if (!mannequin)
    {
        for (const auto& item : listSelfMeshes())
        {
            auto model = captureSelfMesh(mRig, item.item, true, SnapshotPolicy::remaining(SnapshotPolicy::perOutfit, used));
            if (!model.error.empty())
            {
                status(utf8str_truncate(item.name, 72) + ": " + model.error + " Use Photo Studio for a still image, or refresh after the item finishes loading.");
                mScene = {}; return;
            }
            for (const auto& surface : model.surfaces)
                if (!SnapshotPolicy::reserve(used, SnapshotPolicy::perOutfit, {surface.vertices.size(), surface.indices.size(), 1}))
                { status("The outfit exceeds the 3D preview limit. Choose Photo Studio for a still image."); mScene = {}; return; }
            auto& destination = isBody(item.item) ? declared : worn;
            destination.surfaces.insert(destination.surfaces.end(),std::make_move_iterator(model.surfaces.begin()),std::make_move_iterator(model.surfaces.end()));
        }
    }
    const auto main=LL::WorkQueue::getInstance("mainloop"), worker=LL::WorkQueue::getInstance("General");
    if (!main || !worker) { status("The preview worker is unavailable. Retry later."); return; }
    const auto handle=getHandle(); const auto ticket=mTicket; const auto session=mSession;
    status("Preparing your local 3D scene…");
    main->postTo(worker,[system=std::move(mScene), declared=std::move(declared), worn=std::move(worn), rig=mRig, baseline=mStandard, choices]() mutable
    {
        BodyPolicy::Mask standard{};
        constexpr std::array<const char*,6> fields{"standard_head","standard_torso","standard_left_hand","standard_right_hand","standard_left_foot","standard_right_foot"};
        for (std::size_t i=0;i<fields.size();++i) standard[i]=choices[fields[i]].asBoolean();
        if (choices["standard_feet"].asBoolean()) standard[4]=standard[5]=true;
        if (choices["standard_extremities"].asBoolean()) standard[2]=standard[3]=standard[4]=standard[5]=true;
        const auto mask=BodyPolicy::replacements(coverage(system,baseline),coverage(declared,rig),standard);
        for (std::size_t i=0;i<system.surfaces.size();++i) filterParts(system.surfaces[i],baseline,i==0?0:1,mask);
        std::erase_if(system.surfaces,[](const auto& surface) { return surface.indices.empty(); });
        system.surfaces.insert(system.surfaces.end(),std::make_move_iterator(declared.surfaces.begin()),std::make_move_iterator(declared.surfaces.end()));
        system.surfaces.insert(system.surfaces.end(),std::make_move_iterator(worn.surfaces.begin()),std::make_move_iterator(worn.surfaces.end()));
        std::vector<JointPose> pose;
        rig.sample(Motion::Stand,Hand::Both,0.f,pose);
        system.boundsMin=glm::vec3(std::numeric_limits<float>::max());
        system.boundsMax=glm::vec3(std::numeric_limits<float>::lowest());
        for(const auto& surface:system.surfaces)for(const auto& vertex:surface.vertices)
        {
            glm::vec3 point(0.f); float sum=0.f;
            for(const auto packed:vertex.weights)
            {
                const auto index=static_cast<std::size_t>(packed);const float weight=packed-std::floor(packed);
                if(weight<=0.f||index>=surface.skin.size())continue;
                const auto& bone=surface.skin[index];
                const auto matrix=bone.joint<0?bone.inverseBind:pose[bone.joint].matrix*bone.inverseBind;
                point+=glm::vec3(matrix*glm::vec4(vertex.position,1.f))*weight;sum+=weight;
            }
            point=sum>0.f?point/sum:vertex.position;
            system.boundsMin=glm::min(system.boundsMin,point);system.boundsMax=glm::max(system.boundsMax,point);
        }
        return system;
    },[handle,ticket,session,mannequin](ImportedModel scene)
    {
        auto* self=dynamic_cast<Capture*>(handle.get());
        if (!self || self->mTicket!=ticket || session!=gAgent.getSessionID() || !self->isInVisibleChain()) return;
        self->mRenderer.useBakedSkin=!mannequin;
        self->mRenderer.skeleton=false; self->mRenderer.showBody=false; self->mRenderer.showModel=true;
        self->mRenderer.background=static_cast<Background>(self->getChild<LLComboBox>("background")->getValue().asInteger());
        self->mRenderer.lighting=static_cast<Lighting>(self->getChild<LLComboBox>("lighting")->getValue().asInteger());
        self->mRenderer.overlayWorn=true;
        self->mReady=self->mRenderer.setModel(scene);
        self->mRenderer.fitModel();
        self->status(mannequin ? "Neutral mannequin · It does not reproduce your worn mesh outfit." : "Your current worn outfit · Drag to rotate and scroll to frame. Capture takes 24 angles automatically.");
    });
}
void Capture::start()
{
    if (!mReady || mCapturing) return;
    if(AurexaRLV::active()) { status("New captures are unavailable while RLV restrictions are active.");return; }
    if (!mMannequin && !getChild<LLCheckBoxCtrl>("likeness")->getValue().asBoolean())
    { status("Confirm that you want to include your avatar's likeness in the rendered pictures."); return; }
    cancel();
    mSpin["version"] = 1; mSpin["likeness_consent"] = true; mSpin["frames"] = LLSD::emptyArray();
    mSpin["subject"] = mMannequin ? "mannequin" : "self";
    mWidth=getChild<LLComboBox>("quality")->getValue().asInteger();
    if(mWidth!=256&&mWidth!=384&&mWidth!=768)mWidth=384;
    mHeight=mWidth*4/3;
    mRenderer.turn(0.f);
    mCapturing = true; mDeadline = LLFrameTimer::getElapsedSeconds()+60.; mNext = 0.;
    status("Centering the preview camera · Capturing 24 angles. Nothing uploads until you publish the card.");
}
void Capture::orbit(S32 dx,S32 dy) { if (!mCapturing) mRenderer.orbit(static_cast<float>(dx),static_cast<float>(dy)); }
void Capture::zoom(S32 clicks) { if (!mCapturing) mRenderer.zoom(clicks); }
void Capture::tick()
{
    if (!mCapturing || mEncoding) return;
    if(AurexaRLV::active()) { cancel();status("Capture stopped because RLV restrictions changed.");return; }
    const auto now = LLFrameTimer::getElapsedSeconds();
    if (now > mDeadline) { cancel(); status("Capture timed out. Try again in a quieter scene or use a still photo."); return; }
    if (mRenderer.pixelsPending())
    {
        bool failed = false; auto raw = mRenderer.collectPixels(failed);
        if (failed) { cancel(); status("The graphics readback failed. Retry capture or choose a still photo."); return; }
        if (raw.isNull()) return;
        const auto main=LL::WorkQueue::getInstance("mainloop"), worker=LL::WorkQueue::getInstance("General");
        if (!main || !worker) { cancel(); status("The capture encoder is unavailable. Retry later."); return; }
        const auto ticket=mTicket; const auto handle=getHandle();
        const bool transparent=mRenderer.background==Background::Transparent;
        mEncoding = main->postTo(worker,[raw,transparent] { return encode(raw,transparent); },[handle,ticket,raw](const std::string& pixels)
        {
            auto* self=dynamic_cast<Capture*>(handle.get());
            if (!self || !self->mCapturing || self->mTicket!=ticket || self->mSession!=gAgent.getSessionID()) return;
            self->mEncoding=false;
            if (pixels.empty()) { self->cancel(); self->status("A frame exceeded the capture budget. Choose a solid background and retry."); return; }
            self->mSpin["frames"].append(pixels);
            if (!self->mAngle) self->mPoster=raw;
            ++self->mAngle;
            self->status(llformat("Captured %d of 24 angles…",self->mAngle));
            if (self->mAngle==24)
            {
                self->mCapturing=false; self->mRenderer.turn(0.f);
                self->getChild<LLButton>("use")->setEnabled(true);
                self->status("Turntable ready · Drag to review the local 3D outfit, then Use capture. Upload still requires the card's Publish action.");
            }
        });
        return;
    }
    if (now < mNext || LLFrameTimer::getFrameDeltaTimeF32() > .080f) return;
    mNext = now + .12;
    mRenderer.turn(static_cast<float>(mAngle)/24.f);
    if (!mRenderer.draw(mWidth,mHeight,mRig,mMotion,Hand::Both,0.f,false,true) || !mRenderer.queuePixels())
    { cancel(); status("The graphics context could not capture this outfit. Choose a still photo instead."); }
}
void Capture::draw()
{
    if (mSession != gAgent.getSessionID()) { closeFloater(); return; }
    if(isMinimized()) { LLFloater::draw(); return; }
    tick();
    getChild<LLButton>("capture")->setEnabled(mReady && !mCapturing);
    for(const auto* field:{"background","lighting","pose","quality","likeness"})getChild<LLUICtrl>(field)->setEnabled(!mCapturing);
    LLFloater::draw();
}
}
