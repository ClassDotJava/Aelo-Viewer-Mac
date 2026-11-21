/** Reversible local UI state. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llrpmodemanager.h"
#include "llagent.h"
#include "llagentcamera.h"
#include "llaurexarlv.h"
#include "llaeloflycam.h"
#include "llfocusmgr.h"
#include "llmodaldialog.h"
#include "llrptopbar.h"
#include "lltoolmgr.h"
#include "llviewercamera.h"
#include "llviewerregion.h"

void RPModeManager::Snapshot::capture()
{
    clear();
    mAccount = gAgent.getID();
    mSession = gAgent.getSessionID();
    if (gAgent.getRegion()) mRegion = gAgent.getRegion()->getRegionID();
    mCameraView = gAgentCamera.capturePhotoView();
    mWasFlycam = AeloFlycam::active();
    if(mWasFlycam)mFlycam=AeloFlycam::capture();
    mOrbitProfile = RPTopBar::toolProfile();
    mToolset = LLToolMgr::instance().getCurrentToolset();
    mTool = LLToolMgr::instance().getCurrentTool();
    if (auto* focus = dynamic_cast<LLView*>(gFocusMgr.getKeyboardFocus())) mFocus = focus->getHandle();
    if (gFloaterView)
        for (auto* view : *gFloaterView->getChildList())
            if (auto* window = dynamic_cast<LLFloater*>(view); window && !dynamic_cast<LLModalDialog*>(window))
                mWindows.push_back({window->getHandle(), window->getRect(), window->getVisible(), window->isMinimized()});
}

bool RPModeManager::Snapshot::sameSession() const
{
    return mAccount.notNull() && mAccount == gAgent.getID() && mSession == gAgent.getSessionID();
}

void RPModeManager::Snapshot::replaceWindow(const LLHandle<LLFloater>& before, LLFloater& after)
{
    for(auto& window:mWindows)if(window.handle==before)window.handle=after.getHandle();
}

void RPModeManager::Snapshot::restore(bool camera)
{
    if (!sameSession()) { clear(); return; }
    RPTopBar::selectToolProfile(mOrbitProfile);
    // Never close an editor: hidden unsaved work remains alive and recoverable.
    // Back-to-front restores the saved stacking order without stealing focus.
    for (auto it = mWindows.rbegin(); it != mWindows.rend(); ++it)
        if (auto* window = it->handle.get())
        {
            if (window->isMinimized() != it->minimized) window->setMinimized(it->minimized);
            window->setShape(it->rect);
            if (gFloaterView) gFloaterView->adjustToFitScreen(window, false);
            window->setVisible(it->visible);
            if (it->visible && window->getParent()) window->getParent()->sendChildToFront(window);
        }
    if (mToolset && !gFocusMgr.getMouseCapture())
    {
        LLToolMgr::instance().setCurrentToolset(mToolset);
        if (mTool) mToolset->selectTool(mTool);
    }
    const bool sameRegion = gAgent.getRegion() && gAgent.getRegion()->getRegionID() == mRegion;
    // Camera restrictions are checked again, not remembered from entry.
    if (camera && sameRegion && !gAgentCamera.cameraMouselook() && !AurexaRLV::active())
    {
        if(!mWasFlycam||!AeloFlycam::restore(mFlycam))gAgentCamera.restorePhotoView(mCameraView);
    }
    if (LLModalDialog::activeCount() == 0)
        if (auto* focus = dynamic_cast<LLUICtrl*>(mFocus.get()); focus && focus->isInVisibleChain() && focus->isInEnabledChain())
            focus->setFocus(true);
    clear();
}

void RPModeManager::Snapshot::clear()
{
    std::vector<Window>{}.swap(mWindows); mFocus.markDead();
    mAccount.setNull(); mSession.setNull(); mRegion.setNull();
    mToolset = nullptr; mTool = nullptr; mOrbitProfile.clear();
    mFlycam=LLSD();mWasFlycam=false;
}
