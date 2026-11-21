// SPDX-License-Identifier: LGPL-2.1-only
#include "llviewerprecompiledheaders.h"

#include "llpanelrprigpreview.h"
#include "llrprigavatarsnapshot.h"
#include "llrprigimport.h"
#include "llrprigfit.h"
#include "llrprigbodycomposition.h"
#include "llrplocalbodymask.h"
#include "llavatarappearancedefines.h"

#include "llagent.h"
#include "llappearancemgr.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "llfocusmgr.h"
#include "llframetimer.h"
#include "lllineeditor.h"
#include "llscrolllistctrl.h"
#include "llscrolllistitem.h"
#include "llsliderctrl.h"
#include "lltabcontainer.h"
#include "lltextbox.h"
#include "llui.h"
#include "llviewercontrol.h"
#include "llviewermenufile.h"
#include "workqueue.h"
#include <unordered_set>

using namespace RPRigPreview;

namespace
{
LLHandle<LLView> previewTab;
constexpr std::string_view fileDropPrefix = "aelo-files-v1\n";
constexpr std::array<const char*, 4> partFields{{"part_head", "part_body", "part_hands", "part_feet"}};
constexpr std::array<const char*, 4> partNames{{"System head", "System body", "System hands", "System feet"}};

LLUUID previewOutfit()
{
    const auto outfit = LLAppearanceMgr::instance().getBaseOutfitUUID();
    return outfit.notNull() ? outfit : LLAppearanceMgr::instance().getCOF();
}


View handView(Hand hand)
{
    switch (hand)
    {
        case Hand::Left: return View::LeftHand;
        case Hand::Right: return View::RightHand;
        default: return View::Hands;
    }
}
}

class LLRigPreviewViewport final : public LLPanel
{
public:
    LLRigPreviewViewport(const Params& params, Renderer& renderer, Renderer* camera = nullptr)
        : LLPanel(params), mRenderer(renderer), mCamera(camera ? *camera : renderer) {}

    bool handleMouseDown(S32 x, S32 y, MASK) override
    {
        mX = x;
        mY = y;
        gFocusMgr.setMouseCapture(this);
        return true;
    }

    bool handleMouseUp(S32, S32, MASK) override
    {
        if (hasMouseCapture()) gFocusMgr.setMouseCapture(nullptr);
        return true;
    }

    bool handleHover(S32 x, S32 y, MASK mask) override
    {
        if (hasMouseCapture())
        {
            if (mask & MASK_SHIFT) mCamera.pan(static_cast<float>(x - mX), static_cast<float>(y - mY));
            else mCamera.orbit(static_cast<float>(x - mX), static_cast<float>(y - mY));
            mX = x;
            mY = y;
        }
        return true;
    }

    bool handleScrollWheel(S32, S32, S32 clicks) override
    {
        mCamera.zoom(clicks);
        return true;
    }

    void show(const Rig& rig, Motion motion, Hand hand, F32 phase)
    {
        mRig = &rig;
        mMotion = motion;
        mHand = hand;
        mPhase = phase;
    }

    void draw() override
    {
        if (mRig) mRenderer.draw(getRect().getWidth(), getRect().getHeight(), *mRig, mMotion, mHand, mPhase);
        LLPanel::draw();
    }

private:
    Renderer& mRenderer;
    Renderer& mCamera;
    const Rig* mRig = nullptr;
    Motion mMotion = Motion::Stand;
    Hand mHand = Hand::Both;
    F32 mPhase = 0.f;
    S32 mX = 0, mY = 0;
};

LLPanelRPRigPreview::~LLPanelRPRigPreview()
{
    if (mCancel) mCancel->store(true);
    if (mFitCancel) mFitCancel->store(true);
    if (mCompareCancel) mCompareCancel->store(true);
    if ((mViewport && mViewport->hasMouseCapture()) || (mRevisionViewport && mRevisionViewport->hasMouseCapture()))
        gFocusMgr.setMouseCapture(nullptr);
}

void LLPanelRPRigPreview::addTab(LLTabContainer& tabs)
{
    if (!gSavedSettings.getBOOL("AeloRigPreviewEnabled")) return;
    auto panel = std::make_unique<LLPanelRPRigPreview>(LLPanel::Params());
    if (!panel->buildFromFile("panel_rprigpreview.xml")) return;
    previewTab = panel->getHandle();
    tabs.addTabPanel(LLTabContainer::TabPanelParams().panel(panel.release()).label("Rig Preview"));
}

bool LLPanelRPRigPreview::postBuild()
{
    auto* host = getChild<LLPanel>("viewport_host");
    auto* viewport = new LLRigPreviewViewport(LLPanel::Params(), mRenderer);
    host->addChild(viewport);
    viewport->setShape(host->getLocalRect());
    viewport->setFollowsAll();
    mViewport = viewport;
    auto* priorHost = getChild<LLPanel>("revision_viewport");
    mRevisionViewport = new LLRigPreviewViewport(LLPanel::Params(), mRevisionRenderer, &mRenderer);
    mRevisionViewport->setShape(priorHost->getLocalRect());
    mRevisionViewport->setFollowsAll();
    priorHost->addChild(mRevisionViewport);
    mRevisionRenderer.skeleton = false;

    auto combo = [this](const char* name, std::initializer_list<const char*> labels)
    {
        auto* control = getChild<LLComboBox>(name);
        S32 index = 0;
        for (const char* label : labels) control->add(label, LLSD(index++));
        control->setCurrentByIndex(0);
        return control;
    };
    combo("rig", {"My avatar", "Standard Avatar"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&) {
            getChild<LLComboBox>("simple_rig")->setValue(control->getValue());
            refreshRig();
        });
    combo("simple_rig", {"My avatar", "Standard Avatar"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&) {
            getChild<LLComboBox>("rig")->setValue(control->getValue());
            refreshRig();
        });
    combo("offsets", {"Current offsets", "No attachment offsets"})->setCommitCallback(
        [this](LLUICtrl*, const LLSD&) { refreshRig(); });
    combo("motion", {"Stand", "Finger Wiggle", "Run", "Jumping Jacks", "T-pose", "A-pose"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&)
        {
            mMotion = static_cast<Motion>(control->getValue().asInteger());
            resetPlayback();
            if (mMotion == Motion::FingerWiggle) setView(handView(mHand));
            else if (mHasModel && mRenderer.showModel)
            {
                getChild<LLComboBox>("view")->setCurrentByIndex(static_cast<S32>(View::Front));
                mRenderer.fitModel();
            }
            else setView(View::Front);
        });
    combo("hand", {"Both hands", "Left hand", "Right hand"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&)
        {
            mHand = static_cast<Hand>(control->getValue().asInteger());
            setView(handView(mHand));
        });
    combo("view", {"Front", "Back", "Left", "Right", "Top", "Bottom", "Both hands", "Left hand", "Right hand"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&) { mRenderer.setView(static_cast<View>(control->getValue().asInteger())); });
    combo("lighting", {"Studio", "Daylight", "Flat", "High contrast"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&)
        {
            mRenderer.lighting = static_cast<Lighting>(control->getValue().asInteger());
            mRenderer.invalidate();
        });
    combo("background", {"Grid", "Solid", "Gradient", "Transparent"})->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&)
        {
            mRenderer.background = static_cast<Background>(control->getValue().asInteger());
            mRenderer.invalidate();
        });
    auto click = [this](const char* name, auto callback)
    {
        getChild<LLButton>(name)->setClickedCallback([callback](LLUICtrl*, const LLSD&) { callback(); });
    };
    mSimple = gSavedSettings.getBOOL("AeloRigPreviewSimpleMode");
    mRenderer.skeleton = !mSimple;
    getChild<LLCheckBoxCtrl>("skeleton")->setValue(!mSimple);
    click("rig_mode", [this]
    {
        mSimple = !mSimple;
        mFocused = false;
        mRenderer.skeleton = !mSimple && getChild<LLCheckBoxCtrl>("skeleton")->getValue().asBoolean();
        refreshRig();
        reshape(getRect().getWidth(), getRect().getHeight());
    });
    click("simple_parts", [this]
    {
        mEditingParts = !mEditingParts;
        layoutSimpleContent();
    });
    click("simple_check", [this] { checkFit(); });
    click("rig_simple_tab", [this]
    {
        mShowRevisions = false;
        reshape(getRect().getWidth(), getRect().getHeight());
    });
    click("rig_revisions_tab", [this]
    {
        mShowRevisions = true;
        reshape(getRect().getWidth(), getRect().getHeight());
    });
    click("revision_compare", [this] { compareRevision(); });
    click("revision_toggle", [this]
    {
        setView(View::Front);
        if (mHasModel) mRenderer.fitModel();
    });
    getChild<LLComboBox>("revision_picker")->setCommitCallback([this](LLUICtrl*, const LLSD&) { resetComparison(); updateControls(); });
    for (const auto* field : partFields)
        getChild<LLComboBox>(field)->setCommitCallback([this](LLUICtrl*, const LLSD&) { applyBodyParts(true); });
    for (const auto* field : {"part_default_feet", "standard_head", "standard_torso", "standard_left_hand", "standard_right_hand", "standard_left_foot", "standard_right_foot", "standard_extremities"})
        getChild<LLCheckBoxCtrl>(field)->setCommitCallback([this](LLUICtrl*, const LLSD&) { applyBodyParts(true); });
    getChild<LLCheckBoxCtrl>("show_wear")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        getChild<LLScrollListCtrl>("wear_items")->setVisible(control->getValue().asBoolean());
        applyBodyParts(false);
    });
    auto* wear = getChild<LLScrollListCtrl>("wear_items");
    wear->setCommitOnSelectionChange(true);
    wear->setCommitCallback([this](LLUICtrl*, const LLSD&) { applyBodyParts(false); });
    click("refresh", [this] { refreshRig(); });
    click("refresh_worn", [this] { refreshWorn(); });
    getChild<LLComboBox>("worn")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        mWornItem = control->getValue().asUUID();
        applyWorn();
    });
    click("reset_view", [this] { setView(View::Front); });
    click("fit_model", [this]
    {
        getChild<LLComboBox>("view")->setCurrentByIndex(static_cast<S32>(View::Front));
        mRenderer.fitModel();
    });
    click("focus", [this]
    {
        mFocused = !mFocused;
        getChild<LLButton>("focus")->setLabel(std::string(mFocused ? "Show panels" : "Focus view"));
        reshape(getRect().getWidth(), getRect().getHeight());
    });
    click("play", [this]
    {
        if (!mPlaying && mPhase >= 1.f) mPhase = 0.f;
        mPlaying = !mPlaying;
        mLastTick = 0.;
        updateControls();
    });
    click("restart", [this] { resetPlayback(); });
    auto step = [this](F32 direction)
    {
        mPlaying = false;
        mPhase = llclamp(mPhase + direction / (30.f * duration(mMotion)), 0.f, 1.f);
        mRenderer.invalidate();
        updateControls();
    };
    click("previous_frame", [step] { step(-1.f); });
    click("next_frame", [step] { step(1.f); });
    const auto browse = [this]
    {
        const auto handle = getHandle();
        LLFilePickerReplyThread::startPicker([handle](const std::vector<std::string>& paths, LLFilePicker::ELoadFilter, LLFilePicker::ESaveFilter)
        {
            if (auto* self = dynamic_cast<LLPanelRPRigPreview*>(handle.get()); self && !paths.empty())
                self->load(paths.front());
        }, LLFilePicker::FFLOAD_GLTF, false);
    };
    click("browse", browse);
    click("simple_browse", browse);
    click("clear", [this]
    {
        if (mCancel) mCancel->store(true);
        mCancel.reset();
        mRenderer.clearModel();
        mHasModel = false;
        mPreviewModel.reset();
        mSourcePath.clear();
        mHistory = {};
        resetComparison();
        getChild<LLComboBox>("revision_picker")->removeall();
        if (mFitCancel) mFitCancel->store(true);
        mFitCancel.reset();
        getChild<LLTextBox>("simple_item_label")->setText(std::string("No item loaded"));
        getChild<LLTextBox>("simple_result")->setText(std::string("Load your item to start."));
        getChild<LLTextBox>("model")->setText(LLStringExplicit("No model loaded"));
        getChild<LLTextBox>("checks")->setText(LLStringExplicit("Load a GLB to check its geometry and weights."));
        setStatus("Drop a local GLB, or play a motion on the skeleton.");
        updateControls();
    });
    getChild<LLSliderCtrl>("timeline")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        mPhase = static_cast<F32>(control->getValue().asReal());
        mPlaying = false;
        mRenderer.invalidate();
        updateControls();
    });
    getChild<LLCheckBoxCtrl>("loop")->setCommitCallback(
        [this](LLUICtrl* control, const LLSD&) { mLoop = control->getValue().asBoolean(); });
    getChild<LLCheckBoxCtrl>("skeleton")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        mRenderer.skeleton = control->getValue().asBoolean();
        mRenderer.invalidate();
    });
    getChild<LLCheckBoxCtrl>("show_model")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        mRenderer.showModel = control->getValue().asBoolean();
        updateControls();
        mRenderer.invalidate();
    });
    getChild<LLCheckBoxCtrl>("show_body")->setCommitCallback([this](LLUICtrl* control, const LLSD&)
    {
        mRenderer.showBody = control->getValue().asBoolean();
        mRenderer.invalidate();
        updateRigLabel();
    });
    mBuilt = true;
    reshape(getRect().getWidth(), getRect().getHeight());
    updateControls();
    return true;
}

void LLPanelRPRigPreview::refreshRig()
{
    if (mStandard.joints().empty())
    {
        if (!mStandard.loadStandard())
        {
            setStatus("The bundled skeleton could not be loaded.");
            return;
        }
    }
    const bool self = getChild<LLComboBox>("rig")->getValue().asInteger() == 0;
    const bool offsets = getChild<LLComboBox>("offsets")->getValue().asInteger() == 0;
    if (mSession != gAgent.getSessionID()) mWornItem.setNull();
    mCapturedSelf = self && mRig.captureSelf(mStandard, offsets);
    if (!mCapturedSelf) mRig = mStandard;
    if (mCapturedSelf)
    {
        mRigLabel = offsets ? "My avatar skeleton · Current offsets" : "My avatar skeleton · No attachment offsets";
    }
    else
    {
        mRigLabel = self ? "Standard skeleton · Avatar unavailable" : "Standard skeleton";
    }
    getChild<LLComboBox>("offsets")->setEnabled(self);
    getChild<LLButton>("refresh")->setEnabled(self);
    mSession = gAgent.getSessionID();
    mRigReady = true;
    mRenderer.overlayWorn = mSimple;
    if (mSimple) refreshBodyParts();
    else
    {
        mPreviewBody = {};
        mBodyAvailable = mRenderer.setBody(standardBody(mStandard));
        refreshWorn();
    }
    getChild<LLCheckBoxCtrl>("show_body")->setEnabled(mBodyAvailable);
    mRenderer.invalidate();
}

void LLPanelRPRigPreview::refreshWorn()
{
    auto* picker = getChild<LLComboBox>("worn");
    picker->removeall();
    picker->add("Standard body", LLSD(LLUUID::null));
    S32 selection = 0;
    if (mCapturedSelf)
    {
        for (const auto& mesh : listSelfMeshes())
        {
            picker->add(mesh.name, LLSD(mesh.item));
            if (mesh.item == mWornItem) selection = picker->getItemCount() - 1;
        }
    }
    picker->setCurrentByIndex(selection);
    if (selection == 0) mWornItem.setNull();
    picker->setEnabled(picker->getItemCount() > 1);
    getChild<LLButton>("refresh_worn")->setEnabled(mCapturedSelf);
    applyWorn();
}

void LLPanelRPRigPreview::applyWorn()
{
    mWornName.clear();
    mRenderer.clearWorn();
    if (mCapturedSelf && mWornItem.notNull())
    {
        const auto worn = captureSelfMesh(mStandard, mWornItem);
        if (!worn.error.empty()) setStatus(worn.error);
        else if (!mRenderer.setWorn(worn)) setStatus("There is not enough graphics memory to display this worn mesh.");
        else
        {
            mWornName = getChild<LLComboBox>("worn")->getSelectedItemLabel();
            setStatus("Worn mesh ready · Surface shown with a neutral material.");
        }
    }
    updateRigLabel();
}

void LLPanelRPRigPreview::refreshBodyParts()
{
    const auto meshes = mCapturedSelf ? listSelfMeshes() : std::vector<WornMesh>{};
    const auto outfit = previewOutfit();
    const LLSD remembered = outfit.notNull() ? gSavedPerAccountSettings.getLLSD("AeloRigPreviewBodyParts")[outfit.asString()] : LLSD{};
    auto* wear = getChild<LLScrollListCtrl>("wear_items");
    wear->deleteAllItems();
    for (const auto& mesh : meshes)
    {
        LLSD row;
        row["value"] = mesh.item;
        row["columns"][0]["column"] = "name";
        row["columns"][0]["value"] = mesh.name;
        wear->addElement(row);
    }
    for (std::size_t slot = 0; slot < partFields.size(); ++slot)
    {
        auto* picker = getChild<LLComboBox>(partFields[slot]);
        picker->removeall();
        picker->add(partNames[slot], LLSD(LLUUID::null));
        S32 selected = 0;
        for (const auto& mesh : meshes)
        {
            picker->add(mesh.name, LLSD(mesh.item));
            if (mesh.item == remembered[partFields[slot]].asUUID()) selected = picker->getItemCount() - 1;
        }
        picker->setCurrentByIndex(selected);
        picker->setEnabled(!meshes.empty());
    }
    getChild<LLCheckBoxCtrl>("part_default_feet")->setValue(remembered["standard_feet"].asBoolean());
    for (const auto* field : {"standard_head", "standard_torso", "standard_left_hand", "standard_right_hand", "standard_left_foot", "standard_right_foot", "standard_extremities"})
        getChild<LLCheckBoxCtrl>(field)->setValue(remembered[field].asBoolean());
    getChild<LLCheckBoxCtrl>("show_wear")->setValue(false);
    wear->setVisible(false);
    getChild<LLButton>("simple_parts")->setEnabled(!meshes.empty());
    mEditingParts = mCapturedSelf && !meshes.empty() && !remembered.isMap();
    layoutSimpleContent();
    if (mEditingParts) setStatus("Choose any worn meshes that are part of your body. Clothing stays hidden until you select it.");
    applyBodyParts(false);
}

void LLPanelRPRigPreview::applyBodyParts(bool remember)
{
    if (!mSimple) return;
    if (mFitCancel) mFitCancel->store(true);
    mFitCancel.reset();
    resetComparison();
    LocalBodyMask::invalidate();
    const auto revision = ++mBodyRevision;
    const auto session = gAgent.getSessionID();
    const auto handle = getHandle();
    const bool standardFeet = getChild<LLCheckBoxCtrl>("part_default_feet")->getValue().asBoolean();
    bool shaped = mCapturedSelf;
    auto system = standardBody(mStandard, shaped);
    if (system.surfaces.empty() && shaped) { shaped = false; system = standardBody(mStandard); }
    if (system.surfaces.empty()) { setStatus("The body is still loading. Refresh when your avatar is ready."); return; }
    BodyPolicy::Mask standard{};
    constexpr std::array<const char*, 6> fields{"standard_head", "standard_torso", "standard_left_hand", "standard_right_hand", "standard_left_foot", "standard_right_foot"};
    LLSD preferences;
    preferences["standard_feet"] = standardFeet;
    for (std::size_t i = 0; i < fields.size(); ++i)
    {
        standard[i] = getChild<LLCheckBoxCtrl>(fields[i])->getValue().asBoolean();
        preferences[fields[i]] = standard[i];
    }
    if (getChild<LLCheckBoxCtrl>("standard_extremities")->getValue().asBoolean())
        standard[2] = standard[3] = standard[4] = standard[5] = true;
    preferences["standard_extremities"] = getChild<LLCheckBoxCtrl>("standard_extremities")->getValue();
    if (standardFeet) standard[4] = standard[5] = true;
    ImportedModel custom, worn;
    std::unordered_set<LLUUID> bodyItems;
    const auto append = [](ImportedModel& destination, ImportedModel& mesh)
    {
        if (destination.surfaces.size() + mesh.surfaces.size() > 76) return false;
        destination.surfaces.insert(destination.surfaces.end(), std::make_move_iterator(mesh.surfaces.begin()), std::make_move_iterator(mesh.surfaces.end()));
        return true;
    };
    if (mCapturedSelf)
    {
        for (std::size_t slot = 0; slot < partFields.size(); ++slot)
        {
            const auto item = getChild<LLComboBox>(partFields[slot])->getValue().asUUID();
            preferences[partFields[slot]] = item;
            if (item.isNull() || bodyItems.contains(item)) continue;
            auto mesh = captureSelfMesh(mRig, item);
            if (!mesh.error.empty()) { setStatus(mesh.error); continue; }
            if (!mesh.surfaces.empty() && append(custom, mesh)) bodyItems.insert(item);
        }
        if (remember && previewOutfit().notNull())
        {
            auto selections = gSavedPerAccountSettings.getLLSD("AeloRigPreviewBodyParts");
            const auto key = previewOutfit().asString();
            if (selections.size() >= 256 && !selections.has(key)) selections.erase(selections.beginMap()->first);
            selections[key] = preferences;
            gSavedPerAccountSettings.setLLSD("AeloRigPreviewBodyParts", selections);
        }
        if (getChild<LLCheckBoxCtrl>("show_wear")->getValue().asBoolean())
            for (const auto* selected : getChild<LLScrollListCtrl>("wear_items")->getAllSelected())
            {
                if (bodyItems.contains(selected->getUUID())) continue;
                auto mesh = captureSelfMesh(mRig, selected->getUUID());
                if (mesh.error.empty()) append(worn, mesh);
            }
    }
    const auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
    if (!main || !worker) { setStatus("Body analysis is unavailable. Keep the standard body and retry."); return; }
    struct Result { ImportedModel body, worn; BodyPolicy::Mask replaced{}; };
    mBodyAvailable = false;
    getChild<LLTextBox>("body_coverage")->setText(std::string("Checking the selected mesh regions…"));
    const auto rig = mRig, baseline = mStandard;
    if (!main->postTo(worker, [system = std::move(system), custom = std::move(custom), worn = std::move(worn), rig, baseline, standard, standardFeet]() mutable
        {
            Result result;
            result.replaced = BodyPolicy::replacements(coverage(system, baseline), coverage(custom, rig), standard);
            if (standardFeet)
            {
                const BodyPolicy::Mask feet{false, false, false, false, true, true};
                for (auto& surface : custom.surfaces) filterParts(surface, rig, 1, feet);
            }
            for (std::size_t i = 0; i < system.surfaces.size(); ++i)
                filterParts(system.surfaces[i], baseline, i == 0 ? 0 : 1, result.replaced);
            std::erase_if(system.surfaces, [](const auto& surface) { return surface.indices.empty(); });
            std::erase_if(custom.surfaces, [](const auto& surface) { return surface.indices.empty(); });
            system.surfaces.insert(system.surfaces.end(), std::make_move_iterator(custom.surfaces.begin()), std::make_move_iterator(custom.surfaces.end()));
            result.body = std::move(system); result.worn = std::move(worn);
            return result;
        }, [handle, revision, session, shaped](Result result)
        {
            auto* panel = dynamic_cast<LLPanelRPRigPreview*>(handle.get());
            if (!panel || !panel->isInVisibleChain() || panel->mBodyRevision != revision || session != gAgent.getSessionID()) return;
            panel->mBodyAvailable = panel->mRenderer.setBody(result.body);
            panel->mPreviewBody = std::move(result.body);
            panel->mRenderer.clearWorn();
            if (!result.worn.surfaces.empty()) panel->mRenderer.setWorn(result.worn);
            const bool hands = result.replaced[2] && result.replaced[3], feet = result.replaced[4] && result.replaced[5];
            const std::string label = hands && feet ? "Using your mesh body's hands and feet" :
                hands ? "Mesh hands · Standard feet retained where needed" : feet ? "Mesh feet · Standard hands retained where needed" :
                "Standard hands and feet retained where coverage is uncertain";
            panel->getChild<LLTextBox>("body_coverage")->setText(label);
            panel->mBodyLabel = shaped ? "My avatar · Local region fallback" : "Standard body";
            panel->updateRigLabel(); panel->updateControls();
        })) setStatus("Body analysis is busy. Refresh to try again.");
    updateControls();
}

void LLPanelRPRigPreview::updateRigLabel()
{
    std::string label = mRigLabel;
    if (mSimple && mBodyAvailable) label += " · " + mBodyLabel;
    else if (!mWornName.empty()) label += " · " + mWornName;
    else if (mBodyAvailable && mRenderer.showBody) label += " · Standard body";
    getChild<LLTextBox>("rig_status")->setText(label);
}

void LLPanelRPRigPreview::checkFit()
{
    if (!mBodyAvailable || !mPreviewModel || mFitCancel) return;
    const auto main = LL::WorkQueue::getInstance("mainloop");
    const auto worker = LL::WorkQueue::getInstance("General");
    if (!main || !worker) return;
    auto cancel = std::make_shared<std::atomic_bool>(false);
    const auto handle = getHandle();
    mFitCancel = cancel;
    getChild<LLTextBox>("simple_result")->setText(std::string("Checking fit…"));
    if (!main->postTo(worker, [rig = mRig, body = mPreviewBody, model = mPreviewModel, cancel]
        {
            return checkMeshFit(rig, *model, body, *cancel);
        }, [handle, cancel](const FitResult& result)
        {
            auto* panel = dynamic_cast<LLPanelRPRigPreview*>(handle.get());
            if (!panel || cancel->load() || panel->mFitCancel != cancel) return;
            panel->mFitCancel.reset();
            std::string summary;
            if (result.needsWeights) summary = "Needs weights for motion testing. ";
            if (result.poses == 0) summary += "The body surface is unavailable.";
            else if (result.penetrations == 0) summary += "No surface clips in the sampled poses.";
            else summary += llformat("Review %d sampled overlaps across %d poses.", result.penetrations, result.poses);
            panel->getChild<LLTextBox>("simple_result")->setText(summary);
            panel->updateControls();
        }))
    {
        mFitCancel.reset();
        getChild<LLTextBox>("simple_result")->setText(std::string("Fit checks are busy. Try again."));
    }
    updateControls();
}

void LLPanelRPRigPreview::resetComparison()
{
    if (mCompareCancel) mCompareCancel->store(true);
    mCompareCancel.reset();
    mRevisionRenderer.release();
    mComparedModel.reset();
    getChild<LLButton>("revision_toggle")->setLabel(std::string("Reset camera"));
    getChild<LLTextBox>("revision_result")->setText(std::string("Choose a saved revision to compare."));
    if (mBuilt && mShowRevisions) reshape(getRect().getWidth(), getRect().getHeight());
}

void LLPanelRPRigPreview::compareRevision()
{
    if (!mPreviewModel || mCompareCancel || !mBodyAvailable) return;
    const int number = getChild<LLComboBox>("revision_picker")->getValue().asInteger();
    const auto found = std::find_if(mHistory.revisions.begin(), mHistory.revisions.end(),
        [number](const Revision& revision) { return revision.number == number; });
    if (found == mHistory.revisions.end() || number == mHistory.current) return;
    const auto main = LL::WorkQueue::getInstance("mainloop");
    const auto worker = LL::WorkQueue::getInstance("General");
    if (!main || !worker) return;
    const auto handle = getHandle();
    auto cancel = std::make_shared<std::atomic_bool>(false);
    mCompareCancel = cancel;
    getChild<LLTextBox>("revision_result")->setText(std::string("Comparing matched poses…"));
    struct Comparison
    {
        std::shared_ptr<const ImportedModel> prior;
        FitResult before, after;
    };
    if (!main->postTo(worker, [path = found->path, standard = mStandard, rig = mRig,
                                body = mPreviewBody, model = mPreviewModel, cancel]
        {
            Comparison result;
            result.prior = std::make_shared<const ImportedModel>(importGlb(path, standard, *cancel));
            if (!result.prior->error.empty() || cancel->load()) return result;
            result.before = checkMeshFit(rig, *result.prior, body, *cancel);
            result.after = checkMeshFit(rig, *model, body, *cancel);
            return result;
        }, [handle, cancel](const Comparison& result)
        {
            auto* panel = dynamic_cast<LLPanelRPRigPreview*>(handle.get());
            if (!panel || cancel->load() || panel->mCompareCancel != cancel) return;
            panel->mCompareCancel.reset();
            auto* label = panel->getChild<LLTextBox>("revision_result");
            if (!result.prior->error.empty()) label->setText(result.prior->error);
            else
            {
                if (!panel->mRevisionRenderer.setModel(*result.prior) ||
                    !panel->mRevisionRenderer.setBody(panel->mPreviewBody))
                {
                    panel->mRevisionRenderer.release();
                    label->setText(std::string("Couldn't prepare the earlier revision for display."));
                    panel->updateControls();
                    return;
                }
                panel->mComparedModel = result.prior;
                panel->mRenderer.fitModel();
                panel->reshape(panel->getRect().getWidth(), panel->getRect().getHeight());
                const auto percent = [](const FitResult& fit)
                {
                    return 100. * static_cast<double>(fit.penetrations) / std::max(1, fit.sampled);
                };
                const auto triangles = llformat("Triangles: %zu → %zu", result.prior->triangles, panel->mPreviewModel->triangles);
                label->setText(triangles + (result.before.sampled && result.after.sampled && result.before.poses == result.after.poses
                    ? llformat("\nSampled overlaps: %.1f%% → %.1f%%", percent(result.before), percent(result.after))
                    : "\nNo comparable pose samples."));
            }
            panel->updateControls();
        })) mCompareCancel.reset();
    updateControls();
}

void LLPanelRPRigPreview::pollRevisionFile(F64 now)
{
    if (mSourcePath.empty() || mCancel || now < mNextFileCheck || !gSavedSettings.getBOOL("AeloRigPreviewRevisions") ||
        !getChild<LLCheckBoxCtrl>("revision_watch")->getValue().asBoolean()) return;
    mNextFileCheck = now + 2.;
    const auto main = LL::WorkQueue::getInstance("mainloop");
    const auto worker = LL::WorkQueue::getInstance("General");
    if (!main || !worker) return;
    const auto handle = getHandle();
    const auto path = mSourcePath;
    main->postTo(worker, [path]
    {
        std::error_code error;
        return std::filesystem::last_write_time(fsyspath(path), error);
    }, [handle, path](std::filesystem::file_time_type time)
    {
        auto* panel = dynamic_cast<LLPanelRPRigPreview*>(handle.get());
        if (!panel || !panel->isInVisibleChain() || panel->mSourcePath != path || panel->mCancel ||
            time == std::filesystem::file_time_type::min() || time == panel->mSourceTime) return;
        panel->mSourceTime = time;
        panel->load(path);
    });
}

void LLPanelRPRigPreview::resetPlayback()
{
    mPlaying = false;
    mLastTick = 0.;
    mPhase = 0.f;
    mRenderer.invalidate();
    updateControls();
}

void LLPanelRPRigPreview::updateControls()
{
    const bool animated = mMotion == Motion::FingerWiggle || mMotion == Motion::Run || mMotion == Motion::JumpingJacks;
    getChild<LLComboBox>("hand")->setEnabled(mMotion == Motion::FingerWiggle);
    getChild<LLButton>("play")->setEnabled(animated);
    getChild<LLButton>("play")->setLabel(std::string(mPlaying ? "Pause" : "Play"));
    getChild<LLButton>("restart")->setEnabled(animated);
    getChild<LLSliderCtrl>("timeline")->setEnabled(animated);
    getChild<LLSliderCtrl>("timeline")->setValue(mPhase);
    getChild<LLButton>("previous_frame")->setEnabled(animated);
    getChild<LLButton>("next_frame")->setEnabled(animated);
    getChild<LLSliderCtrl>("speed")->setEnabled(animated);
    getChild<LLCheckBoxCtrl>("loop")->setEnabled(animated);
    getChild<LLButton>("clear")->setEnabled(mHasModel || static_cast<bool>(mCancel));
    getChild<LLCheckBoxCtrl>("show_model")->setEnabled(mHasModel);
    getChild<LLButton>("fit_model")->setEnabled(mHasModel && mRenderer.showModel);
    getChild<LLButton>("simple_check")->setEnabled(mPreviewModel && mBodyAvailable && !mFitCancel);
    getChild<LLButton>("revision_compare")->setEnabled(mPreviewModel && mBodyAvailable && !mCompareCancel &&
        getChild<LLComboBox>("revision_picker")->getItemCount() > 0);
    getChild<LLButton>("revision_toggle")->setEnabled(static_cast<bool>(mComparedModel));
}

void LLPanelRPRigPreview::setStatus(const std::string& text)
{
    getChild<LLTextBox>("status")->setText(text);
}

void LLPanelRPRigPreview::setView(View view)
{
    getChild<LLComboBox>("view")->setCurrentByIndex(static_cast<S32>(view));
    mRenderer.setView(view);
}

void LLPanelRPRigPreview::draw()
{
    if (!mRigReady || mSession != gAgent.getSessionID()) refreshRig();
    if (mSimple) pollRevisionFile(LLFrameTimer::getTotalSeconds());
    if (mPlaying)
    {
        const auto now = LLFrameTimer::getTotalSeconds();
        if (mLastTick > 0.)
        {
            const auto speed = getChild<LLSliderCtrl>("speed")->getValueF32();
            mPhase += static_cast<F32>(std::min(now - mLastTick, 0.10)) * speed / duration(mMotion);
            if (mPhase >= 1.f)
            {
                if (mLoop) mPhase = std::fmod(mPhase, 1.f);
                else
                {
                    mPhase = 1.f;
                    mPlaying = false;
                    updateControls();
                }
            }
            getChild<LLSliderCtrl>("timeline")->setValue(mPhase);
            mRenderer.invalidate();
            mRevisionRenderer.invalidate();
        }
        mLastTick = now;
    }
    mViewport->show(mRig, mMotion, mHand, mPhase);
    if (mSimple && mShowRevisions && mComparedModel)
    {
        mRevisionRenderer.matchView(mRenderer);
        mRevisionViewport->show(mRig, mMotion, mHand, mPhase);
    }
    LLPanel::draw();
}

void LLPanelRPRigPreview::onVisibilityChange(bool visible)
{
    LLPanel::onVisibilityChange(visible);
    if (visible || !mBuilt) return;
    if (mViewport->hasMouseCapture() || mRevisionViewport->hasMouseCapture()) gFocusMgr.setMouseCapture(nullptr);
    if (mFitCancel) mFitCancel->store(true);
    mFitCancel.reset();
    resetComparison();
    mPreviewBody = {};
    if (mCancel)
    {
        mCancel->store(true);
        mCancel.reset();
        setStatus("Load cancelled.");
    }
    mRig = {};
    mWornItem.setNull();
    mWornName.clear();
    mRenderer.clearWorn();
    getChild<LLComboBox>("worn")->removeall();
    mRigReady = false;
    mRenderer.release();
    resetPlayback();
}

void LLPanelRPRigPreview::layoutSimpleContent()
{
    const bool revisions = mShowRevisions && gSavedSettings.getBOOL("AeloRigPreviewRevisions");
    auto* content = getChild<LLPanel>("simple_content");
    const S32 height = revisions ? 254 : 354 + (mEditingParts ? 542 : 0);
    if (content->getRect().getHeight() != height) content->reshape(286, height);
    getChild<LLPanel>("simple_steps")->setVisible(!revisions);
    auto* parts = getChild<LLPanel>("body_parts");
    parts->setVisible(!revisions && mEditingParts);
    parts->setOrigin(0, height - 359 - parts->getRect().getHeight());
    auto* history = getChild<LLPanel>("revisions");
    history->setVisible(revisions);
    history->setOrigin(0, height - history->getRect().getHeight());
}

void LLPanelRPRigPreview::reshape(S32 width, S32 height, bool fromParent)
{
    LLPanel::reshape(width, height, fromParent);
    if (!mBuilt) return;
    const bool compact = width < 830;
    const S32 top = !mSimple && compact ? 74 : 48;
    const S32 left = mSimple || mFocused ? 12 : 194;
    const S32 right = width - 200;
    auto place = [this, height](const char* name, S32 x, S32 y, S32 w, S32 h)
    {
        LLRect rect;
        rect.setLeftTopAndSize(x, height - y, llmax(1, w), llmax(1, h));
        getChild<LLView>(name)->setShape(rect);
    };
    const S32 simpleRight = width - 324;
    const S32 viewportRight = mSimple ? simpleRight - 12 : mFocused ? width - 12 : right - 12;
    const S32 stageTop = mSimple ? 78 : top;
    const bool split = mSimple && mShowRevisions && static_cast<bool>(mComparedModel);
    const S32 half = (viewportRight - left - 12) / 2;
    const S32 currentLeft = split ? left + half + 12 : left;
    place("viewport_host", currentLeft, stageTop, viewportRight - currentLeft, height - stageTop - 81);
    place("revision_viewport", left, stageTop, half, height - stageTop - 81);
    place("rig_stage_title", currentLeft, 51, viewportRight - currentLeft, 21);
    place("prior_stage_title", left, 51, half, 21);
    getChild<LLPanel>("revision_viewport")->setVisible(split);
    getChild<LLTextBox>("prior_stage_title")->setVisible(split);
    getChild<LLTextBox>("rig_stage_title")->setText(std::string(split ? "Current revision" : "Preview · Studio"));
    place("rig_status", left, height - 76, viewportRight - left, 26);
    place("status", 12, height - 43, width - 24, 34);
    place("focus", width - 221, 8, 98, 26);
    place("rig_mode", width - 116, 8, 104, 26);
    const auto sideHeight = height - top - 50;
    place("simple_panel", simpleRight, top, 312, sideHeight);
    getChild<LLView>("simple_scroll")->setShape(LLRect(0, llmax(1, sideHeight), 312, 0));
    place("fit_model", compact ? 216 : 616, compact ? 37 : 8, 98, 26);
    place("background_label", compact ? 12 : 419, compact ? 43 : 15, 74, 18);
    place("background", compact ? 88 : 495, compact ? 37 : 8, 112, 26);
    place("left_panel", 12, top, 170, 394);
    place("right_panel", right, top, 188, height - top - 50);
    getChild<LLButton>("rig_mode")->setVisible(gSavedSettings.getBOOL("AeloRigPreviewSimpleMode"));
    getChild<LLButton>("rig_mode")->setLabel(mSimple ? "Advanced" : "Simple");
    getChild<LLPanel>("simple_panel")->setVisible(mSimple);
    for (const auto* name : {"rig_title", "rig_simple_tab", "rig_stage_title"}) getChild<LLView>(name)->setVisible(mSimple);
    getChild<LLButton>("rig_revisions_tab")->setVisible(mSimple && gSavedSettings.getBOOL("AeloRigPreviewRevisions"));
    getChild<LLButton>("rig_simple_tab")->setToggleState(!mShowRevisions);
    getChild<LLButton>("rig_revisions_tab")->setToggleState(mShowRevisions);
    layoutSimpleContent();
    for (const auto* name : {"view_label", "view", "reset_view", "light_label", "lighting", "background_label", "background", "fit_model", "focus"})
        getChild<LLView>(name)->setVisible(!mSimple);
    getChild<LLPanel>("left_panel")->setVisible(!mSimple && !mFocused);
    getChild<LLPanel>("right_panel")->setVisible(!mSimple && !mFocused);
}

void LLPanelRPRigPreview::load(const std::string& path)
{
    if (!isInVisibleChain()) return;
    if (!mRigReady) refreshRig();
    if (!mRigReady) return;
    const auto main = LL::WorkQueue::getInstance("mainloop");
    const auto worker = LL::WorkQueue::getInstance("General");
    if (!main || !worker)
    {
        setStatus("File processing is unavailable. Try again.");
        return;
    }
    if (mCancel) mCancel->store(true);
    auto cancel = std::make_shared<std::atomic_bool>(false);
    mCancel = cancel;
    const auto handle = getHandle();
    const bool saveRevision = mSimple && gSavedSettings.getBOOL("AeloRigPreviewRevisions") && gAgent.getID().notNull();
    const auto directory = saveRevision ? gDirUtilp->getExpandedFilename(LL_PATH_PER_SL_ACCOUNT, "aelo-rig-revisions") : std::string{};
    const auto note = getChild<LLLineEditor>("revision_note")->getText();
    struct LoadResult
    {
        ImportedModel model;
        RevisionHistory history;
        std::filesystem::file_time_type time;
    };
    setStatus("Reading local GLB…");
    if (!main->postTo(worker, [path, standard = mStandard, cancel, directory, note]
        {
            std::error_code error;
            const auto time = std::filesystem::last_write_time(fsyspath(path), error);
            std::string bytes;
            auto model = importGlb(path, standard, *cancel, directory.empty() ? nullptr : &bytes);
            return LoadResult{std::move(model), retainRevision(directory, path, bytes, note, *cancel), time};
        }, [handle, path, cancel](const LoadResult& loaded)
        {
            auto* self = dynamic_cast<LLPanelRPRigPreview*>(handle.get());
            if (!self || cancel->load() || self->mCancel != cancel || !self->isInVisibleChain()) return;
            self->mCancel.reset();
            const auto& result = loaded.model;
            if (!result.error.empty())
            {
                self->setStatus(result.error);
            }
            else if (!self->mRenderer.setModel(result))
            {
                self->setStatus("There is not enough graphics memory to display this model.");
            }
            else
            {
                self->mHasModel = true;
                self->resetComparison();
                self->mSourcePath = path;
                self->mSourceTime = loaded.time;
                self->mHistory = loaded.history;
                auto* picker = self->getChild<LLComboBox>("revision_picker");
                picker->removeall();
                for (const auto& revision : self->mHistory.revisions)
                {
                    if (revision.number != self->mHistory.current)
                        picker->add("v" + std::to_string(revision.number) + (revision.note.empty() ? "" : " · " + revision.note), LLSD(revision.number));
                }
                picker->setCurrentByIndex(picker->getItemCount() - 1);
                self->getChild<LLLineEditor>("revision_note")->clear();
                const auto& history = self->mHistory;
                self->getChild<LLTextBox>("revision_result")->setText(!history.notice.empty() ? history.notice : history.current > 0
                    ? "Current revision v" + std::to_string(history.current) : "This import was not retained.");
                if (self->mFitCancel) self->mFitCancel->store(true);
                self->mFitCancel.reset();
                self->mPreviewModel = std::make_shared<const ImportedModel>(result);
                self->getChild<LLTextBox>("simple_item_label")->setText(gDirUtilp->getBaseFileName(path));
                self->getChild<LLTextBox>("simple_result")->setText(std::string("Ready to check three poses."));
                self->mRenderer.showModel = true;
                self->getChild<LLCheckBoxCtrl>("show_model")->setValue(true);
                self->getChild<LLComboBox>("view")->setCurrentByIndex(static_cast<S32>(View::Front));
                self->mRenderer.fitModel();
                self->getChild<LLTextBox>("model")->setText(gDirUtilp->getBaseFileName(path));
                self->getChild<LLTextBox>("checks")->setText(
                    std::to_string(result.triangles) + " triangles\n" +
                    std::to_string(result.unweighted) + " unweighted vertices\n" +
                    std::to_string(result.normalized) + " weights normalized\n" +
                    std::to_string(result.degenerate) + " degenerate triangles");
                const bool rigged = std::any_of(result.surfaces.begin(), result.surfaces.end(),
                                                [](const auto& surface) { return !surface.skin.empty(); });
                self->setStatus(rigged ? "GLB loaded · Choose a motion and press Play."
                                      : "GLB loaded · This model has no skin weights.");
            }
            self->updateControls();
        }))
    {
        mCancel.reset();
        setStatus("File processing is busy. Try again.");
    }
    updateControls();
}

bool RPRigPreview::drop(S32 rawX, S32 rawY, const std::string& payload, bool commit)
{
    auto* panel = dynamic_cast<LLPanelRPRigPreview*>(previewTab.get());
    if (!panel || !panel->isInVisibleChain() || !payload.starts_with(fileDropPrefix) || payload.size() > 65536)
        return false;
    const auto& scale = LLUI::getScaleFactor();
    S32 x, y;
    panel->screenPointToLocal(ll_round(rawX / scale.mV[0]), ll_round(rawY / scale.mV[1]), &x, &y);
    if (!panel->getLocalRect().pointInRect(x, y)) return false;
    std::istringstream paths(payload.substr(fileDropPrefix.size()));
    std::string path;
    if (!std::getline(paths, path) || path.empty() || path.find('\0') != std::string::npos) return false;
    if (commit) panel->load(path);
    return true;
}
