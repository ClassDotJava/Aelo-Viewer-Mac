/** Origin-bound Watch bridge and window modes. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llviewermediaobserver.h"
#include "llframetimer.h"
#include "llrect.h"
#include "llsd.h"
#include "lluuid.h"
#include "rpwatchnames.h"
#include <memory>
class LLFloater;
class LLMediaCtrl;

class RPWatchTogether final : public LLViewerMediaObserver
{
public:
    RPWatchTogether(LLFloater* owner, LLMediaCtrl* browser);
    ~RPWatchTogether() override;
    void open(const std::string& origin);
    void close();
    void tick();
    void mode(const std::string& mode);
    bool escape();
    void handleMediaEvent(LLPluginClassMedia* media, EMediaEvent event) override;
private:
    bool allowed() const;
    void invalidate();
    void send(const std::string& method, const LLSD& value);
    LLSD theme() const;
    void initialize();
    LLFloater* mOwner;
    LLMediaCtrl* mBrowser;
    RPWatchNames mNames;
    LLUUID mAgent, mNonce;
    U64 mGeneration = 0;
    std::string mOrigin, mMode = "Floating", mTheme;
    LLRect mFloatingRect;
    LLFrameTimer mUpdate, mRateWindow;
    S32 mBatches = 0;
    bool mReady = false;
    std::vector<LLUUID> mObserved;
    std::shared_ptr<bool> mAlive = std::make_shared<bool>(true);
};
