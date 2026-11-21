/** Phone camera UI over the existing native camera/render paths. LGPL-2.1-only. */
#include "llviewerprecompiledheaders.h"
#include "rpphotostudio.h"
#include "rpphotolayout.h"
#include "llaelophotostudio.h"
#include "llaelophotopolicy.h"
#include "llsdutil_math.h"
#include "llinventorysettings.h"
#include "llinventoryfunctions.h"
#include "llaelomotionrender.h"
#include "lleventtimer.h"
#include "llaeloflycam.h"
#include "llaeloposestand.h"
#include "llaurexapose.h"
#include "llaurexarlv.h"
#include "llaelooriginmotion.h"
#include "llagent.h"
#include "llviewerregion.h"
#include "llviewercontrol.h"
#include "llfeaturemanager.h"
#include "llgl.h"
#include "llviewertexture.h"
#include "llviewertexturelist.h"
#include "llimage.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "lllineeditor.h"
#include "llsliderctrl.h"
#include "llslider.h"
#include "llspinctrl.h"
#include "llscrolllistctrl.h"
#include "llscrollcontainer.h"
#include "lltabcontainer.h"
#include "lltextbox.h"
#include "llfloaterreg.h"
#include "llinventorymodel.h"
#include "llinventorymodelbackgroundfetch.h"
#include "llviewerinventory.h"
#include "llenvironment.h"
#include "llsettingsvo.h"
#include "llfocusmgr.h"
#include "llrender.h"
#include "llrender2dutils.h"
#include "lluicolortable.h"
#include "lluictrlfactory.h"
#include <algorithm>
#include <cmath>
#include <functional>
#include <map>

namespace
{
class Shutter final : public LLButton
{
public:
    explicit Shutter(const Params& p):LLButton(p){}
    void draw() override
    {
        const auto r=getLocalRect();const F32 cx=F32(r.getWidth())*.5f,cy=F32(r.getHeight())*.5f;
        const LLColor4 ink=LLUIColorTable::instance().getColor("AurexaText"),surface=LLUIColorTable::instance().getColor("FloaterDefaultBackgroundColor"),accent=LLUIColorTable::instance().getColor("AurexaAccent");
        const F32 radius=F32(llmin(r.getWidth(),r.getHeight()))*.48f;
        auto circle=[&](F32 size,const LLColor4& color){const LLColor4 tint=color%getDrawContext().mAlpha;gGL.color4fv(tint.mV);gGL.begin(LLRender::TRIANGLE_FAN);gGL.vertex2f(cx,cy);
            for(S32 i=0;i<=64;++i){const F32 angle=F_TWO_PI*F32(i)/64.f;gGL.vertex2f(cx+size*std::cos(angle),cy+size*std::sin(angle));}gGL.end();};
        gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);circle(radius,ink);circle(radius-3.f,surface);
        circle(radius-(gFocusMgr.getMouseCapture()==this?10.f:7.f),isHighlighted()?accent:ink);gGL.color4f(1,1,1,1);
    }
};
class Preview final : public LLPanel
{
public:
    Preview():LLPanel(LLPanel::Params()){}
    std::function<LLViewerTexture*()> texture;
    std::function<LLRectf()> region;
    std::function<F64()> aspect;
    void release(){mChecker=nullptr;}
    void draw() override
    {
        const auto r=getLocalRect();const LLColor4 a=LLUIColorTable::instance().getColor("FloaterDefaultBackgroundColor"),ink=LLUIColorTable::instance().getColor("AurexaText");LLColor4 b=a*.85f+ink*.15f;b.mV[3]=1.f;
        if(mChecker.isNull()||a!=mA||b!=mB){
            LLPointer<LLImageRaw> pixels=new LLImageRaw(2,2,4);if(!pixels->isBufferInvalid()){
                for(S32 pixel=0;pixel<4;++pixel){const auto color=(pixel==0||pixel==3)?a:b;for(S32 channel=0;channel<4;++channel)pixels->getData()[pixel*4+channel]=U8(llclamp(color.mV[channel],0.f,1.f)*255.f+.5f);}
                mChecker=LLViewerTextureManager::getLocalTexture(pixels.get(),false);mChecker->setAddressMode(LLTexUnit::TAM_WRAP);mChecker->setFilteringOption(LLTexUnit::TFO_POINT);mA=a;mB=b;}
        }
        const LLColor4 white=LLColor4::white%getDrawContext().mAlpha;
        if(mChecker.notNull())gl_draw_scaled_image(0,0,r.getWidth(),r.getHeight(),mChecker,white,LLRectf(0.f,F32(r.getHeight())/40.f,F32(r.getWidth())/40.f,0.f));
        if(auto* image=texture?texture():nullptr){const auto fit=AeloPhotoPolicy::frame(r.getWidth(),r.getHeight(),aspect?aspect():F64(image->getWidth())/llmax(1,image->getHeight()));gl_draw_scaled_image(fit.left,fit.bottom,fit.width,fit.height,image,white,region?region():LLRectf(0.f,1.f,1.f,0.f));}
        LLPanel::draw();
    }
private:
    LLPointer<LLViewerTexture> mChecker;
    LLColor4 mA,mB;
};
class InventoryKind final : public LLInventoryCollectFunctor
{
public:
    explicit InventoryKind(LLAssetType::EType type):mType(type){}
    bool operator()(LLInventoryCategory*,LLInventoryItem* item) override {return item&&item->getType()==mType;}
private:LLAssetType::EType mType;
};
constexpr const char* graphicKeys[]={"RenderHDREnabled","RenderExposure","RenderCASSharpness","RenderDepthOfField","CameraFNumber","RenderShadowDetail","RenderShadowResolutionScale","RenderDeferredSSAO","RenderReflectionProbeDetail","RenderGlow",
 "AeloStableShadowFilter","AeloShadowSharpness","RenderShadowBlurSize","AeloPrecisionAO","AeloContactDepth","AeloMaterialGlints","RenderGlowStrength"};
constexpr const char* contents[]={"camera_content","posing_content","composition_content","lighting_content","effects_content","scenes_content","output_content","rp_library_content","rp_graphics_content","rp_windlight_content"};
}

RPPhotoStudio::Controller::Controller(LLFloaterAeloPhotoStudio& host):mHost(host)
{
    LLPanel::Params panelParams;
    auto* ui=LLUICtrlFactory::create<LLPanel>(panelParams);
    if(!ui->buildFromFile("panel_rp_photo_studio.xml")){delete ui;return;}
    mUI=ui->getHandle();mHost.addChild(ui);ui->setVisible(false);
    for(const auto& entry:std::map<std::string,std::string>{{"rp_classic","classic"},{"rp_exit","exit"},{"rp_keep_view","keep-view"},{"rp_pose","library"},{"rp_windlight","windlight"},{"rp_graphics","graphics"},{"rp_frame","composition"},{"rp_scenes","scenes"},{"rp_shared","shared"},{"rp_gallery","review"},{"rp_pro","camera"},{"rp_drawer_close","close"},{"rp_retake","back"},{"rp_save","save"},{"rp_share","share"},{"rp_play_preset","preset"},{"rp_play_animation","animation"},{"rp_stop_animation","stop-animation"},{"rp_edit_joints","posing"},{"rp_refresh_library","refresh-library"},{"rp_reset_graphics","reset-graphics"}})
        ui->getChild<LLButton>(entry.first)->setClickedCallback([this,action=entry.second](LLUICtrl*,const LLSD&){command(action);});
    for(const char* name:{"Photo","Portrait","Transparent","Selfie","Pro"})ui->getChild<LLButton>(std::string("rp_mode_")+name)->setClickedCallback([this,name](LLUICtrl*,const LLSD&){mode(name);});
    for(const auto& lens:std::map<std::string,F32>{{"rp_lens_05",18.f},{"rp_lens_1",35.f},{"rp_lens_2",70.f},{"rp_lens_4",140.f}})
        ui->getChild<LLButton>(lens.first)->setClickedCallback([this,mm=lens.second](LLUICtrl*,const LLSD&){mHost.getChild<LLSpinCtrl>("lens_mm")->setValue(mm);mHost.applyLens();});
    ui->getChild<LLComboBox>("rp_timer")->setCommitCallback([this](LLUICtrl* ctrl,const LLSD&){mHost.getChild<LLSpinCtrl>("countdown")->setValue(ctrl->getValue().asInteger());});
    ui->getChild<LLCheckBoxCtrl>("rp_guides")->setCommitCallback([](LLUICtrl* ctrl,const LLSD&){gSavedSettings.setBOOL("AurexaCreatorPhotoGuides",ctrl->getValue().asBoolean());});
    ui->getChild<LLLineEditor>("rp_animation_search")->setCommitCallback([this](LLUICtrl*,const LLSD&){mLibraryDirty=true;library();});
    ui->getChild<LLScrollListCtrl>("rp_animations")->setDoubleClickCallback([this](){playAnimation(false);});
    for(const char* key:graphicKeys){auto* ctrl=ui->getChild<LLUICtrl>(std::string("rp_")+key);const std::string name=key;
        ctrl->setCommitCallback([this,name](LLUICtrl* source,const LLSD&){if(!active())return;if(auto setting=gSavedSettings.getControl(name)){
            setting->setValue(source->getValue());
            if(name=="AeloShadowSharpness"||(name=="AeloStableShadowFilter"&&source->getValue().asBoolean())){
                auto* features=LLFeatureManager::getInstance();gSavedSettings.setBOOL("AeloStableShadowFilter",true);
                if(features->isFeatureAvailable("RenderDeferredSSAO"))gSavedSettings.setBOOL("RenderDeferredSSAO",true);
                if(gSavedSettings.getS32("RenderShadowDetail")==0&&features->isFeatureAvailable("RenderShadowDetail"))gSavedSettings.setS32("RenderShadowDetail",1);
            }
            if(name=="RenderGlowStrength"&&source->getValue().asReal()>0.)gSavedSettings.setBOOL("RenderGlow",true);
            graphics();mHost.status("Graphics updated for this photo session. Exit restores your settings.");}});}
    for(const char* key:{"rp_sun_elevation","rp_sun_azimuth","rp_clouds","rp_haze"})ui->getChild<LLUICtrl>(key)->setCommitCallback([this](LLUICtrl*,const LLSD&){
        if(!active()||AurexaRLV::blocked("setenv")){mHost.status("Environment changes are restricted.");return;}
        auto current=LLEnvironment::instance().getCurrentSky();if(!current)return;
        auto sky=current->buildClone();auto* ui=mUI.get();const F32 elevation=F32(ui->getChild<LLSpinCtrl>("rp_sun_elevation")->getValue().asReal())*DEG_TO_RAD,azimuth=F32(ui->getChild<LLSpinCtrl>("rp_sun_azimuth")->getValue().asReal())*DEG_TO_RAD;
        LLQuaternion rotation;rotation.shortestArc(LLVector3::x_axis,LLVector3(std::cos(elevation)*std::cos(azimuth),std::cos(elevation)*std::sin(azimuth),std::sin(elevation)));sky->setSunRotation(rotation);
        sky->setCloudShadow(F32(ui->getChild<LLSliderCtrl>("rp_clouds")->getValue().asReal()));sky->setHazeDensity(F32(ui->getChild<LLSliderCtrl>("rp_haze")->getValue().asReal()));sky->update();
        auto& env=LLEnvironment::instance();cancelEnvironment();++mHost.mLookRequest;env.setEnvironment(LLEnvironment::ENV_LOCAL,sky);env.setSelectedEnvironment(LLEnvironment::ENV_LOCAL,LLEnvironment::TRANSITION_FAST);mHost.status("Personal Windlight updated. Your previous environment is restored on exit.");});
    for(const char* id:{"rp_sky","rp_water","rp_day"})ui->getChild<LLComboBox>(id)->setCommitCallback([this](LLUICtrl* ctrl,const LLSD&){
        if(!active()||AurexaRLV::blocked("setenv")){mHost.status("Environment changes are restricted.");return;}
        LLUUID asset(ctrl->getValue().asString());if(asset.isNull())return;
        const std::string control=ctrl->getName();const S32 kind=control=="rp_sky"?0:control=="rp_water"?1:2;
        const auto ticket=++mHost.mLookRequest;const auto handle=mHost.getHandle();const auto account=mHost.mAccount,region=mHost.mRegion;
        mEnvironmentTickets[kind]=ticket;for(S32 other=0;other<3;++other)if(other!=kind&&(kind==2||other==2))mEnvironmentTickets[other]=0;
        LLSettingsVOBase::getSettingsAsset(asset,[handle,ticket,account,region,kind,asset](LLUUID,LLSettingsBase::ptr_t settings,S32 status,LLExtStat){
            auto* host=dynamic_cast<LLFloaterAeloPhotoStudio*>(handle.get());if(!host||!host->mStudio||!host->mSession||ticket!=host->mStudio->mEnvironmentTickets[kind]||account!=gAgent.getID()||!gAgent.getRegion()||region!=gAgent.getRegion()->getRegionID()||AurexaRLV::blocked("setenv"))return;
            if(status||!settings){host->status("This preset could not load. Current lighting is unchanged.");return;}
            auto& env=LLEnvironment::instance();env.setEnvironment(LLEnvironment::ENV_LOCAL,settings);env.setSelectedEnvironment(LLEnvironment::ENV_LOCAL,LLEnvironment::TRANSITION_FAST);
            auto& applied=host->mStudio->mAppliedEnvironment;applied[kind]=asset.asString();for(S32 other=0;other<3;++other)if(other!=kind&&(kind==2||other==2))applied[other].clear();
            host->mStudio->windlight();host->status("Personal environment preset applied.");});});
    auto* anchor=ui->getChild<LLPanel>("rp_shutter_anchor");LLButton::Params params;params.name="rp_shutter";params.rect=anchor->getLocalRect();params.label="";
    auto* shutter=new Shutter(params);mShutter=shutter->getHandle();anchor->addChild(shutter);shutter->setFollowsAll();shutter->setToolTip(std::string("Take photo · Space / Enter. Hold to select a timer."));shutter->setHeldDownDelay(.45f);
    shutter->setMouseDownCallback([this](LLUICtrl*,const LLSD&){mHeld=false;});
    shutter->setHeldDownCallback([this](LLUICtrl*,const LLSD&){if(mHeld)return;mHeld=true;mUI.get()->getChild<LLComboBox>("rp_timer")->showList();mHost.status("Choose a shutter timer: Off, 3 seconds or 10 seconds.");});
    shutter->setClickedCallback([this](LLUICtrl*,const LLSD&){if(!mHeld)mHost.capture(false);mHeld=false;});
    auto* surface=ui->getChild<LLPanel>("rp_review_surface");auto* preview=new Preview;mReviewPreview=preview->getHandle();preview->setRect(surface->getLocalRect());preview->setFollowsAll();preview->texture=[this](){return mHost.mPreview.get();};preview->region=[this](){return mHost.mPreviewUV;};preview->aspect=[this](){return mHost.mPreviewAspect;};surface->addChild(preview);
    for(const char* id:contents)if(auto* panel=mHost.findChild<LLPanel>(id)){mPanels.push_back({panel->getHandle(),panel->getRect()});for(auto* child:*panel->getChildList()){
        mOriginal.push_back({child->getHandle(),child->getRect()});if(dynamic_cast<LLSpinCtrl*>(child)||dynamic_cast<LLSliderCtrl*>(child))for(auto* part:*child->getChildList())mFieldChildren.push_back({part->getHandle(),part->getRect()});}}
    ui->getChild<LLButton>("rp_looks")->setClickedCallback([this](LLUICtrl*,const LLSD&){showPage("effects");});
    ui->getChild<LLButton>("rp_more_light")->setClickedCallback([this](LLUICtrl*,const LLSD&){showPage("lighting");});
    ui->getChild<LLButton>("rp_refresh_eep")->setClickedCallback([this](LLUICtrl*,const LLSD&){LLInventoryModelBackgroundFetch::instance().start(gInventory.getRootFolderID(),true);mLibraryDirty=true;windlight();mHost.status("Loading your inventory EEP presets. Built-in lighting remains available.");});
}
RPPhotoStudio::Controller::~Controller(){finish();if(auto* ui=mUI.get())delete ui;}
bool RPPhotoStudio::Controller::begin()
{
    if(!mUI.get()||active())return active();
    if(!mRestore.begin()){mHost.status("The photo recovery journal could not be saved. Classic Photo Mode is available.");return false;}
    mAnchor=AeloOriginMotion::resolve({},"aelo_photo_studio",mHost.calcScreenRect()).bounds();
    mState.send(Event::Open);cancelEnvironment();mAccount=gAgent.getID();mKeepView=mReview=mHeld=false;mPage.clear();mMode="Photo";mBounds=LLRect();mContentWidth=0;mLibraryDirty=true;
    mUI.get()->setVisible(true);gInventory.addObserver(this);mObserved=true;
    mUI.get()->getChild<LLCheckBoxCtrl>("rp_guides")->setValue(true);mUI.get()->getChild<LLComboBox>("rp_timer")->setValue("0");
    mUI.get()->getChild<LLComboBox>("rp_builtin_pose")->setValue("t_pose");
    for(const char* name:{"Photo","Portrait","Transparent","Selfie","Pro"})mUI.get()->getChild<LLButton>(std::string("rp_mode_")+name)->setToggleState(std::string(name)=="Photo");
    mHost.getChild<LLSpinCtrl>("countdown")->setValue(0);mHost.getChild<LLCheckBoxCtrl>("keep_look")->setValue(false);
    return true;
}
void RPPhotoStudio::Controller::ready(){mState.send(Event::Ready);showPage("");AeloMotionRender::open(*mUI.get(),nullptr,mAnchor);mHost.status("Photo Studio · pose, Windlight and graphics are ready. Space / Enter takes a photo.");}
void RPPhotoStudio::Controller::stopAnimation(){if(mPosePlayback&&mPosePlayback==AeloPoseStand::playbackGeneration())AeloPoseStand::stop();mPosePlayback=0;}
void RPPhotoStudio::Controller::finish()
{
    if(!active())return;mState.send(Event::Exit);stopAnimation();if(mObserved){gInventory.removeObserver(this);mObserved=false;}
    mRestore.finish();if(auto* ui=mUI.get())ui->setVisible(false);
    if(auto* preview=dynamic_cast<Preview*>(mReviewPreview.get()))preview->release();
    for(const auto& entry:mPanels)if(auto* view=entry.view.get())view->setShape(entry.rect);
    for(const auto& entry:mOriginal)if(auto* view=entry.view.get())view->setShape(entry.rect);
    for(const auto& entry:mFieldChildren)if(auto* view=entry.view.get())view->setShape(entry.rect);
    for(auto& frame:AeloMotionRender::frames)if(auto* view=frame.view.get();view&&(view==mUI.get()||view->hasAncestor(&mHost))){frame.target.release();frame.view.markDead();frame.captured=-1.;}
    mState.send(Event::Restored);mPage.clear();mReview=false;mLibraryDirty=true;
}
void RPPhotoStudio::Controller::requestExit(bool keep,bool classic)
{
    if(!active()||mState.state()==State::Exiting)return;
    mHost.mCaptureAt=0.;++mHost.mCaptureGeneration;if(mHost.mEncodeCancel)mHost.mEncodeCancel->store(true);mHost.mEncoding=false;
    AeloPhoto::stop();AeloFlycam::setNavigation(false);
    mKeepView=keep;cancelEnvironment();++mHost.mLookRequest;mState.send(Event::Exit);const auto ticket=mState.generation();const auto handle=mHost.getHandle();
    AeloMotionRender::close(*mUI.get());AeloMotionRender::close(*mHost.getChild<LLView>("settings_dock"));
    const F32 duration=AeloOriginMotion::available()?llmin(.18f,AeloOriginMotion::configuredSettings(AeloAppearance::tokens.reduceMotion).close):0.f;
    LLEventTimer::run_after(duration,[handle,ticket,classic](){auto* host=dynamic_cast<LLFloaterAeloPhotoStudio*>(handle.get());if(!host||!host->mStudio||host->mStudio->mState.state()!=State::Exiting||host->mStudio->mState.generation()!=ticket)return;
        host->closeFloater();if(classic)LLFloaterReg::showInstance("aelo_photo_studio",LLSD("classic"));});
}
void RPPhotoStudio::Controller::command(const std::string& action)
{
    if(!active()||mState.state()==State::Exiting)return;
    if(action=="classic"){requestExit(false,true);return;}
    if(action=="exit"||action=="keep-view"){requestExit(action=="keep-view");return;}
    if(action=="save"){mHost.savePhoto();return;}
    if(action=="share"){mHost.showHelper("snapshot");mHost.status("Standard sharing tools take their own snapshot; your captured PNG stays in review.");return;}
    if(action=="preset"||action=="animation"){playAnimation(action=="preset");return;}
    if(action=="stop-animation"){stopAnimation();mHost.status("Studio animation stopped. Your AO can resume.");return;}
    if(action=="refresh-library"){LLInventoryModelBackgroundFetch::instance().start(gInventory.getRootFolderID(),true);mLibraryDirty=true;library();return;}
    if(action=="reset-graphics"){mRestore.resetSection("graphics");mRestore.resetSection("lens");graphics();return;}
    if(action=="shared"){mHost.showHelper("aelo_photo_session");return;}
    if(action=="review"){if(mHost.mPhoto.isNull()){mHost.status("Take a photo first. Your captured photo will appear here.");return;}if(mState.state()==State::Live)mState.send(Event::Review);mReview=true;showPage("review");return;}
    if(action=="back"||action=="close"){if(mState.state()==State::Reviewing||mState.state()==State::Editing)mState.send(Event::Back);showPage("");return;}
    if(action=="posing")stopAnimation();showPage(action);
}
void RPPhotoStudio::Controller::mode(const std::string& name)
{
    if(mState.state()==State::Capturing)return;
    if(mState.state()==State::Reviewing||mState.state()==State::Editing)mState.send(Event::Back);
    mMode=name;
    for(const char* value:{"Photo","Portrait","Transparent","Selfie","Pro"})mUI.get()->getChild<LLButton>(std::string("rp_mode_")+value)->setToggleState(name==value);
    const bool transparent=name=="Transparent";
    mHost.getChild<LLCheckBoxCtrl>("cutout")->setValue(transparent);
    if(transparent){mHost.getChild<LLCheckBoxCtrl>("keep_self")->setValue(true);AurexaVisibility::keptSubjects().insert(gAgent.getID());}
    mHost.isolate();
    if(name=="Portrait"){gSavedSettings.setBOOL("RenderDepthOfField",true);gSavedSettings.setF32("CameraFNumber",2.8f);mHost.getChild<LLComboBox>("aspect")->setValue("portrait");mHost.syncAspect();mHost.getChild<LLButton>("focus_self")->onCommit();}
    if(name=="Selfie"){
        mHost.getChild<LLButton>("focus_self")->onCommit();auto state=AeloFlycam::capture();
        LLVector3d target;if(AeloPhoto::focusTarget(target)){const auto forward=gAgent.getAtAxis();const LLVector3d position=target+LLVector3d(forward)*2.;const auto delta=target-position;state["position"]=ll_sd_from_vector3d(position);state["yaw"]=std::atan2(delta.mdV[1],delta.mdV[0]);state["pitch"]=0.;state["focus_distance"]=2.;AeloFlycam::restore(state);}}
    showPage(transparent?"output":name=="Pro"?"camera":"");mHost.status(name+" mode · temporary settings restore when you leave Studio.");
}
bool RPPhotoStudio::Controller::capture()
{
    if(mState.state()==State::Reviewing)mState.send(Event::Back);
    if(!mState.send(Event::Capture))return false;
    mReview=false;layout();return true;
}
void RPPhotoStudio::Controller::captured(bool success)
{
    if(mState.state()!=State::Capturing)return;
    mState.send(success?Event::Complete:Event::Fail);if(success){mReview=true;showPage("review");}
}
void RPPhotoStudio::Controller::showPage(const std::string& page)
{
    if(!page.empty())AeloFlycam::setNavigation(false);
    mPage=page;mReview=page=="review";mHost.mClean=false;mHost.mDockOpen=false;
    auto* ui=mUI.get();ui->getChild<LLView>("rp_phone_review")->setVisible(mReview);
    const bool extra=page=="library"||page=="windlight"||page=="graphics";
    ui->getChild<LLView>("rp_phone_drawer")->setVisible(extra);
    if(extra){ui->getChild<LLTabContainer>("rp_extra_tabs")->selectTabByName("rp_tab_"+page);ui->getChild<LLTextBox>("rp_drawer_heading")->setText(std::string(page=="library"?"Poses & animations":page=="windlight"?"Windlight / EEP":"Graphics"));if(page=="library")library();else if(page=="windlight")windlight();else graphics();}
    else if(!page.empty()&&!mReview)mHost.selectPage(page);
    layout();
    if(extra)AeloMotionRender::open(*ui->getChild<LLView>("rp_phone_drawer"));
    else if(!page.empty()&&!mReview)AeloMotionRender::open(*mHost.getChild<LLView>("settings_dock"));
}
void RPPhotoStudio::Controller::legacyPage(const std::string& page,bool open)
{
    if(!active()||!open)return;mPage=page;mReview=false;
    mUI.get()->getChild<LLView>("rp_phone_review")->setVisible(false);mUI.get()->getChild<LLView>("rp_phone_drawer")->setVisible(false);
}
void RPPhotoStudio::Controller::graphics()
{
    auto* ui=mUI.get();for(const char* key:graphicKeys){auto* ctrl=ui->getChild<LLUICtrl>(std::string("rp_")+key);auto setting=gSavedSettings.getControl(key);const std::string name=key;
        bool enabled=bool(setting);if(name=="RenderHDREnabled")enabled=enabled&&gGLManager.mGLVersion>4.05f;if(name=="RenderExposure")enabled=enabled&&gSavedSettings.getBOOL("RenderHDREnabled");
        ctrl->setEnabled(enabled);if(setting)ctrl->setValue(setting->getValue());}
}
void RPPhotoStudio::Controller::library()
{
    if(!active())return;mLibraryDirty=false;mLibraryRefreshAt=LLFrameTimer::getElapsedSeconds()+.5;auto* ui=mUI.get();auto* list=ui->getChild<LLScrollListCtrl>("rp_animations");const auto selected=list->getSelectedValue();list->deleteAllItems();
    std::string filter=ui->getChild<LLLineEditor>("rp_animation_search")->getText();LLStringUtil::toLower(filter);
    LLInventoryModel::cat_array_t categories;LLInventoryModel::item_array_t items;InventoryKind animations(LLAssetType::AT_ANIMATION);
    gInventory.collectDescendentsIf(gInventory.getRootFolderID(),categories,items,LLInventoryModel::EXCLUDE_TRASH,animations);
    S32 count=0,shown=0;
    for(const auto& item:items){if(!item||!item->isFinished())continue;auto name=item->getName();LLStringUtil::toLower(name);if(!filter.empty()&&name.find(filter)==std::string::npos)continue;++count;if(shown>=200)continue;
        LLSD row;row["value"]=item->getUUID();row["columns"][0]["column"]="name";row["columns"][0]["value"]=item->getName();list->addElement(row);++shown;}
    list->selectByValue(selected);ui->getChild<LLTextBox>("rp_library_status")->setText(std::to_string(shown)+" of "+std::to_string(count)+" loaded animations. Search and press Enter; Load inventory fetches missing items.");
}
void RPPhotoStudio::Controller::playAnimation(bool preset)
{
    const auto value=preset?mUI.get()->getChild<LLComboBox>("rp_builtin_pose")->getValue():mUI.get()->getChild<LLScrollListCtrl>("rp_animations")->getSelectedValue();
    if(value.isUndefined()||value.asString().empty()){mHost.status("Select a built-in pose or an animation from your inventory.");return;}
    if(AeloPoseStand::active()&&(!mPosePlayback||mPosePlayback!=AeloPoseStand::playbackGeneration())){mHost.status("Another Pose Stand session is active. Stop it there before starting a Studio pose.");return;}
    const bool ok=preset?AeloPoseStand::playPreset(value.asString()):AeloPoseStand::playInventoryAnimation(value.asUUID());
    if(ok)mPosePlayback=AeloPoseStand::playbackGeneration();mHost.status(ok?"Playing your pose. Stop it here, or exit Studio to return to your AO.":"Pose unavailable: wait for your avatar, finish local joint posing, or load the animation first.");
}
void RPPhotoStudio::Controller::windlight()
{
    if(!active())return;mLibraryDirty=false;mLibraryRefreshAt=LLFrameTimer::getElapsedSeconds()+.5;auto* ui=mUI.get();
    if(auto sky=LLEnvironment::instance().getCurrentSky()){
        const auto direction=sky->getSunDirection();ui->getChild<LLSpinCtrl>("rp_sun_elevation")->setValue(F64(std::asin(llclamp(direction.mV[2],-1.f,1.f))*RAD_TO_DEG));
        ui->getChild<LLSpinCtrl>("rp_sun_azimuth")->setValue(F64(std::atan2(direction.mV[1],direction.mV[0])*RAD_TO_DEG));
        ui->getChild<LLSliderCtrl>("rp_clouds")->setValue(sky->getCloudShadow());ui->getChild<LLSliderCtrl>("rp_haze")->setValue(sky->getHazeDensity());}
    for(const char* id:{"rp_sky","rp_water","rp_day"})ui->getChild<LLComboBox>(id)->removeall();
    auto* sky=ui->getChild<LLComboBox>("rp_sky");sky->add("Daylight",LLEnvironment::KNOWN_SKY_MIDDAY.asString());sky->add("Golden hour",LLEnvironment::KNOWN_SKY_SUNSET.asString());sky->add("Midnight",LLEnvironment::KNOWN_SKY_MIDNIGHT.asString());
    ui->getChild<LLComboBox>("rp_water")->add("Default water",LLSettingsWater::GetDefaultAssetId().asString());ui->getChild<LLComboBox>("rp_day")->add("Default day cycle",LLSettingsDay::GetDefaultAssetId().asString());
    LLInventoryModel::cat_array_t categories;LLInventoryModel::item_array_t items;InventoryKind collector(LLAssetType::AT_SETTINGS);gInventory.collectDescendentsIf(gInventory.getRootFolderID(),categories,items,LLInventoryModel::EXCLUDE_TRASH,collector);
    for(const auto& item:items){if(!item||!item->isFinished())continue;const auto* resolved=gInventory.getLinkedItem(item->getUUID());if(!resolved||!resolved->isFinished())continue;const auto subtype=resolved->getSettingsType();const char* id=subtype==LLSettingsType::ST_SKY?"rp_sky":subtype==LLSettingsType::ST_WATER?"rp_water":subtype==LLSettingsType::ST_DAYCYCLE?"rp_day":nullptr;if(id)ui->getChild<LLComboBox>(id)->add(item->getName(),resolved->getAssetUUID().asString());}
    const bool allowed=!AurexaRLV::blocked("setenv");for(const char* id:{"rp_sky","rp_water","rp_day","rp_sun_elevation","rp_sun_azimuth","rp_clouds","rp_haze"})ui->getChild<LLUICtrl>(id)->setEnabled(allowed);
    const char* ids[]={"rp_sky","rp_water","rp_day"};for(S32 kind=0;kind<3;++kind)ui->getChild<LLComboBox>(ids[kind])->setValue(mAppliedEnvironment[kind]);
}
void RPPhotoStudio::Controller::reflow(S32 width)
{
    if(mContentWidth==width)return;mContentWidth=width;
    for(const auto& entry:mFieldChildren)if(auto* view=entry.view.get())view->setShape(entry.rect);
    for(const char* id:contents){auto* panel=mHost.findChild<LLPanel>(id);if(!panel)continue;
        std::vector<const Placement*> rows;
        // Always reflow the immutable original geometry, never the previous
        // resize result. This avoids cumulative drift between UI scales.
        for(const auto& entry:mOriginal)if(auto* view=entry.view.get();view&&view->getParent()==panel)rows.push_back(&entry);
        std::sort(rows.begin(),rows.end(),[](const Placement* a,const Placement* b){return a->rect.mTop==b->rect.mTop?a->rect.mLeft<b->rect.mLeft:a->rect.mTop>b->rect.mTop;});
        S32 top=16,lastTop=-1,rowHeight=0,total=16;std::vector<std::pair<LLView*,LLRect>> placed;
        for(const auto* entry:rows){auto* view=entry->view.get();if(!view)continue;const auto r=entry->rect;S32 h=r.getHeight();
            const bool narrow=width<460;
            if(!narrow&&lastTop==r.mTop){}else{if(lastTop!=-1)top+=rowHeight+12;rowHeight=0;lastTop=r.mTop;}
            const S32 left=narrow?12:S32(F32(r.mLeft)*F32(width)/484.f);
            const S32 w=narrow?width-24:llmin(width-left-12,S32(F32(r.getWidth())*F32(width)/484.f));
            if(auto* text=dynamic_cast<LLTextBox*>(view))h=llmax(h,S32(text->getText().size())*7/llmax(w,1)*18+24);
            if(narrow&&(dynamic_cast<LLSpinCtrl*>(view)||dynamic_cast<LLSliderCtrl*>(view)))h=60;
            placed.emplace_back(view,LLRect(left,top+h,left+llmax(w,1),top));rowHeight=llmax(rowHeight,h);total=llmax(total,top+h+16);
            if(narrow){top+=rowHeight+12;rowHeight=0;lastTop=-1;}
        }
        panel->reshape(width,total);for(const auto& item:placed){auto r=item.second;item.first->setShape(LLRect(r.mLeft,total-r.mBottom,r.mRight,total-r.mTop));}
        if(width<460)for(const auto* entry:rows){auto* field=entry->view.get();if(!field||!(dynamic_cast<LLSpinCtrl*>(field)||dynamic_cast<LLSliderCtrl*>(field)))continue;
            const S32 w=field->getRect().getWidth();const bool spin=dynamic_cast<LLSpinCtrl*>(field)!=nullptr;
            for(const auto& part:mFieldChildren)if(auto* child=part.view.get();child&&child->getParent()==field){
                if(dynamic_cast<LLTextBox*>(child)&&part.rect.getWidth()>80)child->setShape(LLRect(0,60,w,38));
                else if(dynamic_cast<LLSlider*>(child))child->setShape(LLRect(0,28,llmax(1,w-70),4));
                else if(dynamic_cast<LLLineEditor*>(child))child->setShape(LLRect(spin?0:llmax(1,w-64),30,spin?w-32:w,2));
                else if(dynamic_cast<LLTextBox*>(child))child->setShape(LLRect(llmax(1,w-64),28,w,2));
                else if(spin&&dynamic_cast<LLButton*>(child)){const S32 y=part.rect.mBottom>=12?16:0;child->setShape(LLRect(w-28,y+14,w,y));}
            }
        }
    }
}
void RPPhotoStudio::Controller::layout()
{
    if(!active()||!mHost.getParent())return;auto* ui=mUI.get();const auto bounds=mHost.getParent()->getLocalRect();const S32 w=bounds.getWidth(),h=bounds.getHeight();
    if(mHost.getRect()!=bounds)mHost.setShape(bounds);ui->setShape(bounds);const auto plan=RPPhotoStudio::layout(w,h);
    if(auto* canvas=mHost.mPoseOverlay.get()){const bool show=!mHost.mClean&&!mHost.mSubjectPick&&mPage=="posing";if(!show&&gFocusMgr.childHasMouseCapture(canvas))gFocusMgr.setMouseCapture(nullptr);canvas->setVisible(show);}
    auto place=[&](const char* id,const Rect& r){ui->getChild<LLView>(id)->setShape(LLRect(r.x,r.y+r.h,r.x+r.w,r.y));};
    place("rp_phone_header",plan.header);place("rp_brand",plan.brand);place("rp_classic",plan.classic);place("rp_exit",plan.exit);place("rp_keep_view",plan.keep);
    ui->getChild<LLButton>("rp_keep_view")->setLabel(plan.compact?"Keep view":"Exit & keep view");place("rp_phone_quick",plan.quick);
    ui->getChild<LLButton>("rp_mode_Transparent")->setLabel(w<650?"PNG alpha":"Transparent");
    S32 n=0;for(const char* id:{"rp_pose","rp_windlight","rp_graphics","rp_looks","rp_frame","rp_scenes","rp_shared","rp_more_light"})place(id,plan.actions[n++]);
    place("rp_phone_bottom",plan.bottom);n=0;for(const char* id:{"rp_lens_05","rp_lens_1","rp_lens_2","rp_lens_4"})place(id,plan.lenses[n++]);
    n=0;for(const char* name:{"Photo","Portrait","Transparent","Selfie","Pro"})place((std::string("rp_mode_")+name).c_str(),plan.modes[n++]);
    place("rp_shutter_anchor",plan.shutter);place("rp_gallery",plan.gallery);place("rp_pro",plan.pro);place("rp_status",plan.status);place("rp_timer",plan.timer);place("rp_guides",plan.guides);
    place("rp_phone_drawer",plan.drawer);place("rp_drawer_heading",plan.drawerTitle);place("rp_drawer_close",plan.drawerClose);place("rp_extra_tabs",plan.tabs);
    const S32 drawerW=plan.drawer.w,drawerH=plan.drawer.h,dx=plan.drawer.x,dy=plan.drawer.y;
    auto* dock=mHost.getChild<LLView>("settings_dock");dock->setShape(LLRect(dx,dy+drawerH,dx+drawerW,dy));dock->setVisible(!mPage.empty()&&mPage!="library"&&mPage!="windlight"&&mPage!="graphics"&&!mReview&&!mHost.mClean&&!mHost.mSubjectPick);
    mHost.getChild<LLView>("studio_tabs")->setShape(LLRect(8,drawerH-56,drawerW-8,8));mHost.getChild<LLView>("heading")->setShape(LLRect(12,drawerH-12,drawerW-104,drawerH-42));mHost.getChild<LLView>("collapse")->setShape(LLRect(drawerW-88,drawerH-12,drawerW-12,drawerH-42));
    for(const char* id:{"workspace_topbar","workspace_rail","workspace_capturebar","workspace_restore"})mHost.getChild<LLView>(id)->setVisible(false);
    ui->getChild<LLView>("rp_phone_header")->setVisible(!mHost.mClean);ui->getChild<LLView>("rp_phone_quick")->setVisible(!mHost.mClean&&!mReview);ui->getChild<LLView>("rp_phone_bottom")->setVisible(!mHost.mClean&&!mReview);
    ui->getChild<LLView>("rp_phone_drawer")->setVisible(!mHost.mClean&&!mHost.mSubjectPick&&(mPage=="library"||mPage=="windlight"||mPage=="graphics"));
    if(mHost.mClean){mHost.getChild<LLView>("workspace_restore")->setVisible(true);}
    place("rp_phone_review",plan.review);place("rp_review_heading",plan.reviewTitle);place("rp_review_surface",plan.reviewSurface);
    place("rp_retake",plan.reviewActions[0]);place("rp_save",plan.reviewActions[1]);place("rp_share",plan.reviewActions[2]);
    reflow(drawerW-32);mBounds=bounds;
}
void RPPhotoStudio::Controller::update()
{
    if(!active())return;
    if(mHost.getParent()&&mBounds!=mHost.getParent()->getLocalRect())layout();
    if(mLibraryDirty&&mPage=="library"&&LLFrameTimer::getElapsedSeconds()>=mLibraryRefreshAt)library();
    if(mLibraryDirty&&mPage=="windlight"&&LLFrameTimer::getElapsedSeconds()>=mLibraryRefreshAt)windlight();
    if(mPosePlayback&&mPosePlayback!=AeloPoseStand::playbackGeneration()){mPosePlayback=0;mHost.status("The Studio animation ended or another pose took over. Choose a pose to play again.");}
    if(auto* shutter=mShutter.get())shutter->setEnabled(mState.state()==State::Live||mState.state()==State::Reviewing);
}
void RPPhotoStudio::Controller::setStatus(const std::string& message){if(auto* ui=mUI.get())ui->getChild<LLTextBox>("rp_status")->setText(message);}
