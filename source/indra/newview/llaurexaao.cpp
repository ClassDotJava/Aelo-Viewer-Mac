/** Aelo native animation override. SPDX-License-Identifier: LGPL-2.1-only
 * Original implementation using the standard viewer inventory and animation APIs.
 */
#include "llviewerprecompiledheaders.h"
#include "llaurexaao.h"
#include "llaurexaaopolicy.h"
#include "llmotion.h"
#include "llaurexapose.h"
#include "llagent.h"
#include "llaisapi.h"
#include "llanimationstates.h"
#include "llappviewer.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llcombobox.h"
#include "lldir.h"
#include "llfile.h"
#include "llfloaterreg.h"
#include "llinventorymodel.h"
#include "llinventorymodelbackgroundfetch.h"
#include "llkeyboard.h"
#include "lllineeditor.h"
#include "llscrolllistctrl.h"
#include "llsdserialize.h"
#include "llspinctrl.h"
#include "llstartup.h"
#include "lltextbox.h"
#include "llviewerinventory.h"
#include "llviewerregion.h"
#include "llvoavatarself.h"
#include "llrand.h"
#include <limits>
#include <cmath>

LLAurexaAO::LLAurexaAO() : LLEventTimer(0.2f) {}

const LLViewerInventoryItem* LLAurexaAO::resolve(const LLUUID& id) const
{
    auto* item = gInventory.getItem(id);
    if (item) item = gInventory.getItem(item->getLinkedUUID());
    if (!item || !item->isFinished() || item->getIsLinkType() || item->getType() != LLAssetType::AT_ANIMATION || item->getAssetUUID().isNull()) return nullptr;
    if (!gInventory.isObjectDescendentOf(item->getUUID(), gInventory.getRootFolderID())) return nullptr;
    const auto trash = gInventory.findCategoryUUIDForType(LLFolderType::FT_TRASH);
    if (trash.notNull() && gInventory.isObjectDescendentOf(item->getUUID(), trash)) return nullptr;
    return item;
}

std::vector<LLUUID> LLAurexaAO::available(const std::string& state) const
{
    std::vector<LLUUID> result;
    const LLSD& list = rows(state);
    if (list.isArray()) for (const auto& value : llsd::inArray(list))
        if (const auto* item = resolve(value.asUUID()); item &&
            std::find(result.begin(), result.end(), item->getAssetUUID()) == result.end()) result.push_back(item->getAssetUUID());
    // The selected default is stored as an inventory UUID, never an arbitrary asset ID.
    const auto* preferred = resolve(currentSet()["preferred"][state].asUUID());
    if (preferred)
    {
        const auto found = std::find(result.begin(), result.end(), preferred->getAssetUUID());
        if (found != result.end()) std::rotate(result.begin(), found, found + 1);
    }
    return result;
}

bool LLAurexaAO::hasAssignments() const
{
    if (!mReady) return false;
    for (const auto* state : AurexaAO::states) if (!available(state).empty()) return true;
    return false;
}

void LLAurexaAO::load()
{
    mReady = true;
    mWritable = !gDirUtilp->getLindenUserDir().empty();
    mData = LLSD::emptyMap();
    mData["version"] = 1;
    mData["enabled"] = false;
    mData["active"] = "Everyday";
    mData["sets"]["Everyday"]["states"] = LLSD::emptyMap();
    mData["sets"]["Everyday"]["cycle"] = true;
    mData["sets"]["Everyday"]["seconds"] = 30.0;
    mData["sets"]["Everyday"]["sits"] = false;
    mPath = gDirUtilp->getExpandedFilename(LL_PATH_PER_SL_ACCOUNT, "aurexa_ao.xml");
    if (mWritable && LLFile::isfile(mPath))
    {
        llifstream file(mPath.c_str());
        LLSD loaded;
        bool valid = file.is_open() && LLSDSerialize::fromXML(loaded, file) > 0 && loaded.isMap() &&
            loaded["version"].asInteger() == 1 && loaded["sets"].isMap() && loaded["sets"].size() <= 32 &&
            loaded["sets"].has(loaded["active"].asString());
        if (valid) for (const auto& entry : llsd::inMap(loaded["sets"]))
        {
            valid = valid && entry.second.isMap() && entry.second["states"].isMap();
            for (const auto* state : AurexaAO::states)
            {
                const LLSD& list = entry.second["states"][state];
                valid = valid && (list.isUndefined() || (list.isArray() && list.size() <= 200));
            }
        }
        if (valid) mData = loaded;
        else { mWritable = false; mSaveStatus = "Saved AO could not be read. File preserved."; }
    }
    if (mWritable) mSaveStatus = "Sets are saved for this account on this computer.";
    mStatus = "AO is off. Add animations, then turn it on.";
    if (enabled()) LLInventoryModelBackgroundFetch::instance().start(gInventory.getRootFolderID(), true);
    ++mRevision;
}

void LLAurexaAO::save()
{
    ++mRevision;
    if (!writable() || mPath.empty()) return;
    const auto temporary = mPath + ".tmp";
    llofstream file(temporary.c_str());
    bool ok = file.is_open();
    if (ok) { LLSDSerialize::toPrettyXML(mData, file); file.flush(); ok = file.good(); file.close(); ok = ok && !file.fail(); }
    ok = ok && LLFile::rename(temporary, mPath) == 0;
    mSaveStatus = ok ? "Saved on this computer." : "Save failed. Changes last for this session only.";
}

void LLAurexaAO::stop()
{
    // Only stop an animation this engine started. Never reset all animations,
    // revoke permissions or stop arbitrary furniture/HUD/gesture animations.
    if (mOwned && mActiveAsset.notNull() && mAccount == gAgent.getID())
    {
        if (mActiveAsset==mTypingAsset) mTypingOwned=true;
        else
        {
            gAgent.sendAnimationRequest(mActiveAsset, ANIM_REQUEST_STOP);
            if (isAgentAvatarValid()) gAgentAvatarp->stopMotion(mActiveAsset);
        }
    }
    mActiveAsset.setNull(); mOwned = false; mSeenActive = false; mRecoveryAttempts = 0;
}

void LLAurexaAO::shutdown()
{
    stopTypingAnimation(); stop(); mShutdown = true; mReady = false;
}

bool LLAurexaAO::startTypingAnimation()
{
    if (!enabled() || mShutdown || mAccount!=gAgent.getID() || !isAgentAvatarValid()
        || !gAgent.getRegion() || gAgent.getTeleportState()!=LLAgent::TELEPORT_NONE
        || AurexaPose::movementLocked()) return false;
    const auto choices=available("Typing");
    if (choices.empty()) return false;
    mTypingAsset=choices[mIndices["Typing"]%choices.size()];
    mTypingOwned=mTypingAsset!=mActiveAsset && !gAgentAvatarp->mSignaledAnimations.count(mTypingAsset);
    if (mTypingOwned) gAgent.sendAnimationRequest(mTypingAsset,ANIM_REQUEST_START);
    return true;
}

bool LLAurexaAO::stopTypingAnimation()
{
    if (mTypingAsset.isNull()) return false;
    const auto asset=mTypingAsset;
    mTypingAsset.setNull();
    if (mTypingOwned && mAccount==gAgent.getID())
    {
        if (asset==mActiveAsset) mOwned=true;
        else
        {
            if (gAgent.getRegion() && !gDisconnected) gAgent.sendAnimationRequest(asset,ANIM_REQUEST_STOP);
            if (isAgentAvatarValid()) gAgentAvatarp->stopMotion(asset);
        }
    }
    mTypingOwned=false;
    return true;
}

std::string LLAurexaAO::stateForAvatar() const
{
    const auto& animations = gAgentAvatarp->mSignaledAnimations;
    auto has = [&](const LLUUID& id) { return animations.count(id) != 0; };
    std::set<std::string> states;
    auto add = [&](const char* state, bool yes) { if (yes) states.insert(state); };
    add("Standing", has(ANIM_AGENT_STAND) || has(ANIM_AGENT_STAND_1) || has(ANIM_AGENT_STAND_2) || has(ANIM_AGENT_STAND_3) || has(ANIM_AGENT_STAND_4));
    add("Walking", has(ANIM_AGENT_WALK) || has(ANIM_AGENT_WALK_NEW) || has(ANIM_AGENT_FEMALE_WALK) || has(ANIM_AGENT_FEMALE_WALK_NEW));
    add("Running", has(ANIM_AGENT_RUN) || has(ANIM_AGENT_RUN_NEW) || has(ANIM_AGENT_FEMALE_RUN_NEW));
    add("Sitting", has(ANIM_AGENT_SIT) || has(ANIM_AGENT_SIT_FEMALE) || has(ANIM_AGENT_SIT_GENERIC));
    add("Ground sitting", has(ANIM_AGENT_SIT_GROUND) || has(ANIM_AGENT_SIT_GROUND_CONSTRAINED));
    add("Crouching", has(ANIM_AGENT_CROUCH)); add("Crouch walking", has(ANIM_AGENT_CROUCHWALK));
    add("Flying", has(ANIM_AGENT_FLY) || has(ANIM_AGENT_FLYSLOW)); add("Hovering", has(ANIM_AGENT_HOVER));
    add("Flying up", has(ANIM_AGENT_HOVER_UP)); add("Flying down", has(ANIM_AGENT_HOVER_DOWN));
    add("Jumping", has(ANIM_AGENT_JUMP)); add("Falling", has(ANIM_AGENT_FALLDOWN));
    add("Landing", has(ANIM_AGENT_LAND) || has(ANIM_AGENT_STANDUP)); add("Pre-jump", has(ANIM_AGENT_PRE_JUMP));
    add("Turning left", has(ANIM_AGENT_TURNLEFT)); add("Turning right", has(ANIM_AGENT_TURNRIGHT));
    return AurexaAO::chooseState(states, gAgentAvatarp->isSitting(), currentSet()["sits"].asBoolean(),
        gAgent.getAFK() || has(ANIM_AGENT_CUSTOMIZE) || has(ANIM_AGENT_CUSTOMIZE_DONE));
}

bool LLAurexaAO::tick()
{
    if (mShutdown) return false;
    if (gDisconnected || LLStartUp::getStartupState() != STATE_STARTED || gAgent.getID().isNull() ||
        !gInventory.isInventoryUsable() || !isAgentAvatarValid() || !gAgent.getRegion())
    { stopTypingAnimation(); stop(); return false; }
    if (mAccount != gAgent.getID())
    {
        stopTypingAnimation(); stop(); mImportDeadline=0.;
        mAccount = gAgent.getID(); mRegion.setNull(); mIndices.clear(); mState.clear(); load();
    }
    if (gAgent.getTeleportState() != LLAgent::TELEPORT_NONE)
    { stopTypingAnimation(); stop(); mState.clear(); mStatus = "Paused during teleport."; return false; }
    if (mRegion != gAgent.getRegion()->getRegionID())
    { stopTypingAnimation(); stop(); mRegion = gAgent.getRegion()->getRegionID(); mState.clear(); }
    if (importing()) tickImport();
    if (!enabled()) { stop(); mStatus = "AO is off."; return false; }
    if (AurexaPose::movementLocked()) { stopTypingAnimation(); stop(); mState.clear(); mStatus = "Paused for pose mode."; return false; }
    const std::string state = stateForAvatar();
    if (state != mState) { stop(); mState = state; mStandTimer.reset(); }
    if (state.empty()) { stop(); mStatus = "AO on / paused for this avatar state."; return false; }
    auto choices = available(state);
    if (choices.empty()) { stop(); mStatus = "AO on / " + state + " uses the standard animation."; return false; }
    auto& index = mIndices[state]; index %= choices.size();
    if (state == "Standing" && choices.size() > 1 && currentSet()["cycle"].asBoolean() &&
        mStandTimer.getElapsedTimeF32() >= llclamp(F32(currentSet()["seconds"].asReal()), 5.f, 300.f))
    {
        index = currentSet()["random"].asBoolean() ?
            AurexaAO::randomIndex(index, choices.size(), ll_rand(S32(choices.size() - 1))) :
            AurexaAO::cycleIndex(index, choices.size(), false);
        mStandTimer.reset();
    }
    const LLUUID desired = choices[index];
    if (desired != mActiveAsset)
    {
        stop(); mActiveAsset = desired; mRequestTimer.reset();
        // If a gesture/HUD already started this exact asset, don't claim ownership.
        mOwned = desired!=mTypingAsset && !gAgentAvatarp->mSignaledAnimations.count(desired);
        if (mOwned) gAgent.sendAnimationRequest(desired, ANIM_REQUEST_START);
    }
    auto* motion = gAgentAvatarp->findMotion(desired);
    const bool active = gAgentAvatarp->mSignaledAnimations.count(desired) != 0 && (!motion || !motion->isStopped());
    if (active) mRecoveryAttempts = 0;
    mSeenActive = mSeenActive || active;
    mStatus = "AO on / " + state;
    if (!active && mRequestTimer.getElapsedTimeF32() > 3.f)
    {
        if (mSeenActive && state == "Standing" && choices.size() > 1 && currentSet()["cycle"].asBoolean())
        { if (currentSet()["random"].asBoolean()) randomize("Standing"); else nextStand(); }
        else if (AurexaAO::recover(state, mOwned, mRecoveryAttempts, mRequestTimer.getElapsedTimeF32()))
        {
            ++mRecoveryAttempts; mRequestTimer.reset();
            gAgent.sendAnimationRequest(desired, ANIM_REQUEST_START);
            // Restart only the exact animation owned by this AO.
            if (motion && motion->isStopped()) gAgentAvatarp->startMotion(desired);
            mStatus += " / recovering animation";
        }
        else mStatus += " / animation ended or unavailable; toggle AO to retry.";
        // Three retries maximum without observing a running motion.
    }
    return false;
}

void LLAurexaAO::setEnabled(bool value)
{
    if (!writable()) return;
    if (value && !hasAssignments()) { mStatus = "Add an inventory animation to a movement first."; return; }
    stopTypingAnimation(); stop(); mState.clear(); mData["enabled"] = value; save(); tick();
}

void LLAurexaAO::toolbarClick(LLUICtrl*, const LLSD&)
{
    auto& ao = instance(); ao.tick();
    // Normal click toggles the window; closing it does not stop animations.
    // Keep quick on/off as an explicit modifier action.
    if (gKeyboard && (gKeyboard->currentMask(true) & MASK_SHIFT) && ao.writable() && ao.hasAssignments())
        ao.setEnabled(!ao.enabled());
    else LLFloaterReg::toggleInstance("aurexa_ao");
}

void LLAurexaAO::selectSet(const std::string& name)
{
    if (!writable() || !sets().has(name)) return;
    stopTypingAnimation(); stop(); mState.clear(); mIndices.clear(); mData["active"] = name; save(); tick();
}

void LLAurexaAO::createSet(std::string name)
{
    LLStringUtil::trim(name);
    if (!writable() || name.empty()) return;
    if (name.size() > 48 || sets().size() >= 32 || sets().has(name))
    { mSaveStatus = "Use a unique name (48 characters max, 32 sets max)."; return; }
    mData["sets"][name]["states"] = LLSD::emptyMap();
    mData["sets"][name]["cycle"] = true; mData["sets"][name]["seconds"] = 30.0; mData["sets"][name]["sits"] = false;
    selectSet(name);
}

void LLAurexaAO::setOptions(bool cycle, F32 seconds, bool sits, bool random)
{
    if (!writable()) return;
    auto& set = mData["sets"][setName()];
    set["cycle"] = cycle; set["seconds"] = llclamp(seconds, 5.f, 300.f); set["sits"] = sits;
    set["random"] = random;
    mStandTimer.reset(); save(); tick();
}

void LLAurexaAO::nextStand(bool previous)
{
    const auto count = available("Standing").size();
    mIndices["Standing"] = AurexaAO::cycleIndex(mIndices["Standing"], count, previous);
    mStandTimer.reset();
    if (mState == "Standing") stop();
}

void LLAurexaAO::randomize(const std::string& state)
{
    if (!writable() || !AurexaAO::validState(state)) return;
    const auto count = available(state).size();
    if (count < 2) return;
    mIndices[state] = AurexaAO::randomIndex(mIndices[state], count, ll_rand(S32(count - 1)));
    if (state == "Standing") mStandTimer.reset();
    // Never force the avatar into a different movement, or enable a disabled AO.
    if (mState == state) stop();
    ++mRevision;
}

bool LLAurexaAO::addAnimation(const std::string& state, const LLUUID& id)
{
    if (!writable() || !AurexaAO::validState(state)) return false;
    const auto* item = resolve(id); if (!item) return false;
    auto& list = mData["sets"][setName()]["states"][state];
    if (!list.isArray()) list = LLSD::emptyArray();
    if (list.size() >= 200) return false;
    for (const auto& row : llsd::inArray(list)) if (row.asUUID() == item->getUUID()) return false;
    list.append(item->getUUID()); save(); return true;
}

void LLAurexaAO::removeAnimation(const std::string& state, const LLUUID& id)
{
    if (!writable() || !AurexaAO::validState(state)) return;
    LLSD keep = LLSD::emptyArray();
    const auto list = rows(state);
    if (list.isArray()) for (const auto& row : llsd::inArray(list)) if (row.asUUID() != id) keep.append(row);
    mData["sets"][setName()]["states"][state] = keep;
    if (state == mState) stop();
    mIndices[state] = 0; save(); tick();
}

void LLAurexaAO::selectAnimation(const std::string& state, const LLUUID& id)
{
    const auto* item = resolve(id); if (!writable() || !item || !AurexaAO::validState(state)) return;
    const auto choices = available(state);
    for (size_t n = 0; n < choices.size(); ++n) if (choices[n] == item->getAssetUUID())
    {
        mData["sets"][setName()]["preferred"][state] = item->getUUID();
        mIndices[state] = 0; mStandTimer.reset(); if (state == mState) stop(); save(); tick(); break;
    }
}

namespace
{
std::vector<std::string> firestormFolderParts(const std::string& name)
{
    std::vector<std::string> parts;
    for (size_t start=0;start<=name.size();)
    {
        const auto next=name.find(':',start);
        parts.push_back(name.substr(start,next==std::string::npos?next:next-start));
        if (next==std::string::npos) break;
        start=next+1;
    }
    return parts;
}

LLUUID namedChild(const LLUUID& parent,const std::string& name,bool& duplicate)
{
    LLInventoryModel::cat_array_t* folders=nullptr;
    LLInventoryModel::item_array_t* items=nullptr;
    gInventory.getDirectDescendentsOf(parent,folders,items);
    LLUUID found;
    if (folders)
        for (const auto& folder : *folders)
            if (folder && LLStringUtil::compareInsensitive(folder->getName(),name)==0)
            {
                if (found.notNull()) duplicate=true;
                found=folder->getUUID();
            }
    return found;
}
}

void LLAurexaAO::importFirestorm()
{
    if (!writable() || importing()) return;
    if (sets().size()>=32)
    {
        mSaveStatus="The AO has reached its 32-set limit.";
        return;
    }
    mImportRoot.setNull();
    mImportDiscovery.setNull();
    mImportFetch={};
    mImportFolders.clear();
    mImportRequests.clear();
    mImportDraft=LLSD::emptyArray();
    mImportAt=mImportMissing=mImportUnsupported=0;
    mImportDiscoveryAt=mImportTargetAt=0.;
    mImportDeadline=LLFrameTimer::getTotalSeconds()+120.;
    mSaveStatus="Finding Firestorm's saved AO sets…";
    ++mRevision;
}

void LLAurexaAO::tickImport()
{
    const auto now=LLFrameTimer::getTotalSeconds();
    if (now>=mImportDeadline)
    {
        finishImport("Some Firestorm folders were still loading. Open Import Firestorm again to pick up the remaining sets.");
        return;
    }
    if (mImportRoot.isNull())
    {
        bool duplicate=false;
        const auto personal=gInventory.getRootFolderID();
        if (personal.isNull()) return;
        const auto firestorm=namedChild(personal,"#Firestorm",duplicate);
        const auto ao=firestorm.notNull()?namedChild(firestorm,"#AO",duplicate):LLUUID::null;
        if (duplicate) { finishImport("More than one Firestorm AO folder was found. Keep one #Firestorm / #AO folder and try again."); return; }
        if (ao.isNull())
        {
            const auto parent=firestorm.isNull()?personal:firestorm;
            if (parent!=mImportDiscovery)
            {
                mImportDiscovery=parent;
                mImportDiscoveryAt=now+12.;
                LLInventoryModelBackgroundFetch::instance().scheduleFolderFetch(parent,true);
            }
            else if (now>=mImportDiscoveryAt && gInventory.isCategoryComplete(parent))
                finishImport("No saved Firestorm AO sets were found under #Firestorm / #AO.");
            return;
        }
        mImportRoot=ao;
        mImportFetch.open(ao,now,true);
        mImportDiscoveryAt=now+3.;
        mSaveStatus="Loading Firestorm AO folders and animation links…";
    }

    mImportFetch.tick(now);
    if (mImportFetch.pending()) return;
    if (mImportFolders.empty())
    {
        LLInventoryModel::cat_array_t* folders=nullptr;
        LLInventoryModel::item_array_t* items=nullptr;
        gInventory.getDirectDescendentsOf(mImportRoot,folders,items);
        if (folders)
            for (const auto& folder : *folders) if (folder) mImportFolders.push_back(folder->getUUID());
        if (mImportFolders.empty())
        {
            if (now>=mImportDiscoveryAt) finishImport("The Firestorm AO folder has no saved sets.");
            return;
        }
    }
    if (mImportAt>=mImportFolders.size() || sets().size()+mImportDraft.size()>=32)
    {
        finishImport(mImportAt<mImportFolders.size()?"The AO reached its 32-set limit.":std::string());
        return;
    }

    const auto source=mImportFolders[mImportAt];
    const auto* folder=gInventory.getCategory(source);
    const auto advance=[this] { ++mImportAt; mImportTargetAt=0.; mImportRequests.clear(); };
    if (!folder || folder->getParentUUID()!=mImportRoot) { advance(); return; }
    for (const auto& entry : llsd::inMap(sets()))
        if (entry.second["firestorm_source"].asUUID()==source) { advance(); return; }

    const auto options=firestormFolderParts(folder->getName());
    LLSD draft;
    draft["name"]=options.front();
    draft["firestorm_source"]=source;
    draft["states"]=LLSD::emptyMap();
    draft["sits"]=std::find(options.begin()+1,options.end(),"SO")!=options.end();
    draft["cycle"]=false;
    draft["random"]=false;
    draft["seconds"]=30.;

    LLInventoryModel::cat_array_t* states=nullptr;
    LLInventoryModel::item_array_t* items=nullptr;
    gInventory.getDirectDescendentsOf(source,states,items);
    size_t missing=0, unsupported=0, requested=0;
    bool waiting=false;
    if (mImportTargetAt==0.) mImportTargetAt=now+12.;
    if (states)
        for (const auto& state : *states)
        {
            if (!state) continue;
            const auto movement=AurexaAO::firestormState(state->getName());
            LLInventoryModel::cat_array_t* layers=nullptr;
            LLInventoryModel::item_array_t* animations=nullptr;
            gInventory.getDirectDescendentsOf(state->getUUID(),layers,animations);
            if (movement.empty())
            {
                if ((layers && !layers->empty()) || (animations && !animations->empty())) ++unsupported;
                continue;
            }
            if (layers) unsupported+=layers->size();
            if (movement=="Standing")
            {
                const auto parts=firestormFolderParts(state->getName());
                for (auto option=parts.begin()+1;option!=parts.end();++option)
                {
                    if (*option=="CY") draft["cycle"]=true;
                    else if (*option=="RN") draft["random"]=true;
                    else if (option->starts_with("CT"))
                    {
                        F32 seconds=0.f;
                        if (LLStringUtil::convertToF32(option->substr(2),seconds) && std::isfinite(seconds))
                            draft["seconds"]=llclamp(seconds,5.f,300.f);
                    }
                }
            }
            if (!animations) continue;
            std::vector<std::pair<S32,LLUUID>> sorted;
            for (const auto& animation : *animations)
            {
                if (!animation || (animation->getActualType()!=LLAssetType::AT_LINK
                    && animation->getActualType()!=LLAssetType::AT_ANIMATION)) continue;
                if (const auto* item=resolve(animation->getUUID()))
                {
                    S32 order=std::numeric_limits<S32>::max();
                    S32 position=0;
                    if (LLStringUtil::convertToS32(animation->getActualDescription(),position) && position>=0) order=position;
                    sorted.emplace_back(order,item->getUUID());
                    continue;
                }
                const auto id=animation->getLinkedUUID();
                const auto* target=gInventory.getItem(id);
                if (id.notNull() && (!target || !target->isFinished()) && now<mImportTargetAt)
                {
                    if (target || AISAPI::isAvailable())
                    {
                        waiting=true;
                        if (requested<8 && mImportRequests.insert(id).second)
                        {
                            if (target) LLInventoryModelBackgroundFetch::instance().scheduleItemFetch(id,true);
                            else AISAPI::FetchItem(id,AISAPI::ITEM_TYPE::INVENTORY);
                            ++requested;
                        }
                    }
                }
                ++missing;
            }
            std::stable_sort(sorted.begin(),sorted.end(),[](const auto& a,const auto& b){return a.first<b.first;});
            auto& out=draft["states"][movement];
            if (!out.isArray()) out=LLSD::emptyArray();
            std::unordered_set<LLUUID> seen;
            for (const auto& id : llsd::inArray(out)) seen.insert(id.asUUID());
            for (const auto& [position,id] : sorted)
            {
                if (!seen.insert(id).second) continue;
                if (out.size()>=200) {++missing;continue;}
                out.append(id);
            }
        }
    if (waiting) return;
    mImportMissing+=missing;
    mImportUnsupported+=unsupported;
    bool assigned=false;
    for (const auto& row : llsd::inMap(draft["states"])) assigned=assigned || row.second.size()>0;
    if (assigned) mImportDraft.append(draft);
    advance();
    mSaveStatus=llformat("Reading Firestorm sets · %u of %u",U32(mImportAt),U32(mImportFolders.size()));
}

void LLAurexaAO::finishImport(const std::string& error)
{
    mImportDeadline=0.;
    size_t imported=0;
    for (auto set : llsd::inArray(mImportDraft))
    {
        if (sets().size()>=32) break;
        auto base=set["name"].asString();
        set.erase("name");
        LLStringUtil::trim(base);
        if (base.empty()) base="Firestorm AO";
        auto name=utf8str_truncate(base,48);
        for (size_t attempt=1;sets().has(name);++attempt)
        {
            const auto suffix=attempt==1?std::string(" (Firestorm)"):" (Firestorm "+std::to_string(attempt)+")";
            name=utf8str_truncate(base,48-S32(suffix.size()))+suffix;
        }
        mData["sets"][name]=set;
        ++imported;
    }
    mImportDraft.clear();
    mImportFetch={};
    if (imported) save();
    else ++mRevision;
    const bool saved= !mSaveStatus.starts_with("Save failed");
    mSaveStatus=imported?llformat("Imported %u Firestorm sets.",U32(imported)):
        error.empty()?"No new Firestorm sets with supported animations to import.":error;
    if (mImportMissing) mSaveStatus+=llformat(" %u animation entries unavailable.",U32(mImportMissing));
    if (mImportUnsupported) mSaveStatus+=llformat(" %u unsupported states or layers skipped.",U32(mImportUnsupported));
    if (imported && !error.empty()) mSaveStatus+=" "+error;
    if (imported && !saved) mSaveStatus+=" Save failed. Imported sets are available this session.";
}

bool LLFloaterAurexaAO::postBuild()
{
    auto refresh_after = [this](LLUICtrl*, const LLSD&) { refresh(); };
    getChild<LLComboBox>("movement")->setCommitCallback(refresh_after);
    getChild<LLComboBox>("ao_set")->setCommitCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().selectSet(getChild<LLComboBox>("ao_set")->getValue().asString()); refresh();
    });
    getChild<LLCheckBoxCtrl>("ao_enabled")->setCommitCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().setEnabled(getChild<LLCheckBoxCtrl>("ao_enabled")->get()); refresh();
    });
    auto options = [this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().setOptions(getChild<LLCheckBoxCtrl>("cycle_stands")->get(),
            F32(getChild<LLSpinCtrl>("stand_seconds")->getValue().asReal()), getChild<LLCheckBoxCtrl>("override_sits")->get(),
            getChild<LLCheckBoxCtrl>("random_stands")->get());
        refresh();
    };
    getChild<LLCheckBoxCtrl>("cycle_stands")->setCommitCallback(options);
    getChild<LLCheckBoxCtrl>("random_stands")->setCommitCallback(options);
    getChild<LLButton>("randomize")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().randomize(selectedState()); refresh();
    });
    getChild<LLSpinCtrl>("stand_seconds")->setCommitCallback(options);
    getChild<LLCheckBoxCtrl>("override_sits")->setCommitCallback(options);
    getChild<LLButton>("previous_stand")->setClickedCallback([](LLUICtrl*, const LLSD&) { LLAurexaAO::instance().nextStand(true); });
    getChild<LLButton>("next_stand")->setClickedCallback([](LLUICtrl*, const LLSD&) { LLAurexaAO::instance().nextStand(); });
    getChild<LLButton>("new_set")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().createSet(getChild<LLLineEditor>("set_name")->getText()); refresh();
    });
    getChild<LLButton>("open_inventory")->setClickedCallback([](LLUICtrl*, const LLSD&) { LLFloaterReg::showInstance("inventory"); });
    getChild<LLButton>("import_firestorm")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().importFirestorm(); refresh();
    });
    getChild<LLButton>("remove")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().removeAnimation(selectedState(), getChild<LLScrollListCtrl>("animations")->getValue().asUUID()); refresh();
    });
    getChild<LLButton>("use_selected")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        LLAurexaAO::instance().selectAnimation(selectedState(), getChild<LLScrollListCtrl>("animations")->getValue().asUUID());
    });
    getChild<LLScrollListCtrl>("animations")->setCommitCallback([this](LLUICtrl*, const LLSD&) {
        const bool selected = getChild<LLScrollListCtrl>("animations")->getFirstSelected() != nullptr;
        getChild<LLButton>("remove")->setEnabled(selected && LLAurexaAO::instance().writable());
        getChild<LLButton>("use_selected")->setEnabled(selected && LLAurexaAO::instance().writable());
    });
    mBuilt = true; refresh(); return true;
}

std::string LLFloaterAurexaAO::selectedState() const
{
    return getChild<LLComboBox>("movement")->getValue().asString();
}

void LLFloaterAurexaAO::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key); LLAurexaAO::instance().tick(); refresh();
    // Keep saved positions visible after a screen/resolution change.
    if (gFloaterView) gFloaterView->adjustToFitScreen(this, false);
}

void LLFloaterAurexaAO::draw()
{
    if (mBuilt)
    {
        auto& ao = LLAurexaAO::instance();
        if (ao.revision() != mRevision) refresh();
        getChild<LLTextBox>("ao_status")->setText(std::string(ao.status()));
        getChild<LLTextBox>("save_status")->setText(std::string(ao.saveStatus()));
        getChild<LLTextBox>("save_status")->setToolTip(ao.saveStatus());
    }
    LLFloater::draw();
}

void LLFloaterAurexaAO::refresh()
{
    if (!mBuilt) return;
    auto& ao = LLAurexaAO::instance(); mRevision = ao.revision();
    auto* sets = getChild<LLComboBox>("ao_set"); sets->removeall();
    if (ao.sets().isMap()) for (const auto& entry : llsd::inMap(ao.sets())) sets->add(entry.first, entry.first);
    sets->setValue(ao.setName());
    auto* list = getChild<LLScrollListCtrl>("animations");
    const LLUUID selection = list->getValue().asUUID(); list->deleteAllItems();
    const auto& rows = ao.rows(selectedState());
    if (rows.isArray()) for (const auto& row : llsd::inArray(rows))
    {
        const auto* item = ao.resolve(row.asUUID());
        list->addSimpleElement(item ? item->getName() : "Missing animation / remove or restore item", ADD_BOTTOM, row);
    }
    list->selectByID(selection);
    getChild<LLCheckBoxCtrl>("ao_enabled")->set(ao.enabled());
    getChild<LLCheckBoxCtrl>("ao_enabled")->setEnabled(ao.writable());
    getChild<LLButton>("import_firestorm")->setEnabled(ao.writable() && !ao.importing());
    getChild<LLCheckBoxCtrl>("cycle_stands")->set(ao.currentSet()["cycle"].asBoolean());
    getChild<LLCheckBoxCtrl>("random_stands")->set(ao.currentSet()["random"].asBoolean());
    getChild<LLCheckBoxCtrl>("random_stands")->setEnabled(ao.writable());
    getChild<LLButton>("randomize")->setEnabled(ao.writable() && ao.choiceCount(selectedState()) > 1);
    getChild<LLCheckBoxCtrl>("override_sits")->set(ao.currentSet()["sits"].asBoolean());
    getChild<LLSpinCtrl>("stand_seconds")->set(llclamp(F32(ao.currentSet()["seconds"].asReal()), 5.f, 300.f));
    for (const auto* name : {"ao_set", "movement", "cycle_stands", "stand_seconds", "override_sits", "new_set", "set_name", "next_stand", "previous_stand"})
        getChild<LLUICtrl>(name)->setEnabled(ao.writable());
    getChild<LLButton>("remove")->setEnabled(ao.writable() && list->getFirstSelected());
    getChild<LLButton>("use_selected")->setEnabled(ao.writable() && list->getFirstSelected());
}

bool LLFloaterAurexaAO::handleDragAndDrop(S32 x, S32 y, MASK mask, bool drop, EDragAndDropType cargo_type,
                                        void* cargo_data, EAcceptance* accept, std::string& tooltip)
{
    const LLView* zone = getChild<LLView>("drop_zone");
    if (!zone->getRect().pointInRect(x, y))
        return LLFloater::handleDragAndDrop(x, y, mask, drop, cargo_type, cargo_data, accept, tooltip);
    *accept = ACCEPT_NO;
    auto& ao = LLAurexaAO::instance();
    if (cargo_type != DAD_ANIMATION || !cargo_data || !ao.writable())
    { tooltip = "Drop animation items from your own inventory here."; return true; }
    const auto* item = static_cast<LLInventoryItem*>(cargo_data);
    if (!ao.resolve(item->getUUID())) { tooltip = "Use an animation from your inventory, outside Trash."; return true; }
    *accept = ACCEPT_YES_COPY_MULTI;
    tooltip = "Add to " + selectedState() + "; original inventory item stays in place.";
    if (drop) { ao.addAnimation(selectedState(), item->getUUID()); refresh(); }
    return true;
}
