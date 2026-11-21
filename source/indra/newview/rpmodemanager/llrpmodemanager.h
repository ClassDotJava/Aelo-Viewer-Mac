/** Reversible local UI state. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llfloater.h"
#include "llagentcamera.h"
#include "lluuid.h"
#include "v3dmath.h"
#include <string>
#include <vector>

class LLTool;
class LLToolset;
namespace RPModeManager
{
// Presentation only: restoring a mode never undoes edits in the world.
class Snapshot
{
public:
    void capture();
    bool sameSession() const;
    void restore(bool camera = true);
    void replaceWindow(const LLHandle<LLFloater>& before, LLFloater& after);
    void clear();
private:
    struct Window
    {
        LLHandle<LLFloater> handle;
        LLRect rect;
        bool visible, minimized;
    };
    std::vector<Window> mWindows;
    LLHandle<LLView> mFocus;
    LLUUID mAccount, mSession, mRegion;
    LLAgentCamera::PhotoView mCameraView;
    LLSD mFlycam;
    bool mWasFlycam = false;
    LLToolset* mToolset = nullptr;
    LLTool* mTool = nullptr;
    std::string mOrbitProfile;
};
}
