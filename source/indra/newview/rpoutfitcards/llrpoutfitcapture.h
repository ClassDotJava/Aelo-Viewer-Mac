// SPDX-License-Identifier: LGPL-2.1-only
#pragma once
#include "llfloater.h"
#include "rprigpreview/llrprigrenderer.h"
#include <functional>

namespace RPOutfitCards
{
using Captured = std::function<void(const LLSD&, const LLPointer<LLImageRaw>&)>;
void openCapture(const LLUUID& outfit, Captured done);
class Capture final : public LLFloater
{
public:
    explicit Capture(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void onOpen(const LLSD&) override;
    void onClose(bool quitting) override;
    void draw() override;
    void callback(Captured value) { mDone = std::move(value); }
    void orbit(S32 dx, S32 dy);
    void zoom(S32 clicks);
    bool canPreview() const { return mReady && !mCapturing; }
    RPRigPreview::Motion motion() const { return mMotion; }
private:
    void prepare(bool mannequin);
    void start();
    void tick();
    void cancel();
    void status(const std::string&);
    RPRigPreview::Rig mStandard, mRig;
    RPRigPreview::Renderer mRenderer;
    RPRigPreview::Motion mMotion = RPRigPreview::Motion::Stand;
    RPRigPreview::ImportedModel mScene;
    LLUUID mSession, mFolder;
    LLSD mSpin;
    LLPointer<LLImageRaw> mPoster;
    Captured mDone;
    U64 mTicket = 0;
    int mAngle = 0, mWidth = 384, mHeight = 512;
    F64 mNext = 0., mDeadline = 0.;
    bool mReady = false, mCapturing = false, mEncoding = false, mMannequin = false;
};
}
