/** Native phone camera presenter. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "rpphotostudiostate.h"
#include "rpphotorestore.h"
#include "llinventoryobserver.h"
#include "llview.h"
#include <vector>
#include <string>
#include <array>

class LLFloaterAeloPhotoStudio;
class LLPanel;
namespace RPPhotoStudio
{
class Controller final : public LLInventoryObserver
{
public:
    explicit Controller(LLFloaterAeloPhotoStudio& host);
    ~Controller() override;
    bool begin();
    void ready();
    void finish();
    bool active() const { return mState.state()!=State::Closed; }
    void layout();
    void update();
    void setStatus(const std::string& message);
    void requestExit(bool keep=false,bool classic=false);
    bool capture();
    void captured(bool success);
    bool keepingView() const { return mKeepView; }
    void changed(U32) override { mLibraryDirty=true; }
    void showPage(const std::string& page);
    void legacyPage(const std::string& page,bool open);
    void cancelEnvironment(){mEnvironmentTickets.fill(0);mAppliedEnvironment.fill("");}
    StateMachine& state(){return mState;}
private:
    struct Placement {LLHandle<LLView> view;LLRect rect;};
    void command(const std::string& action);
    void mode(const std::string& name);
    void library();
    void playAnimation(bool preset);
    void stopAnimation();
    void graphics();
    void windlight();
    void reflow(S32 width);
    LLFloaterAeloPhotoStudio& mHost;
    StateMachine mState;
    Restore mRestore;
    LLHandle<LLView> mUI;
    std::vector<Placement> mOriginal;
    std::vector<Placement> mPanels;
    std::vector<Placement> mFieldChildren;
    LLHandle<LLView> mShutter;
    LLHandle<LLView> mReviewPreview;
    LLRect mBounds;
    LLRect mAnchor;
    std::string mPage,mMode="Photo";
    LLUUID mAccount;
    U32 mPosePlayback=0;
    bool mObserved=false,mLibraryDirty=true,mKeepView=false,mReview=false,mHeld=false;
    S32 mContentWidth=0;
    F64 mLibraryRefreshAt=0.;
    std::array<U64,3> mEnvironmentTickets{};
    std::array<std::string,3> mAppliedEnvironment{};
};
}
