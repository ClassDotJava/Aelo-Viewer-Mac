// SPDX-License-Identifier: LGPL-2.1-only
#pragma once
#include "llfloater.h"
#include "lluiimage.h"
#include "llrpoutfitcatalogpolicy.h"
#include <deque>
#include <map>

class LLIconCtrl;
class LLPanel;
class LLButton;
class LLTextBox;

namespace RPOutfitCatalog
{
void open(const std::string& reference = {});
void openSignIn();
void openMyUploads(const std::string& reference = {});
// Startup hook: call only after LLFontGL::loadCommonFonts(), before building the main view.
void registerLinks();

class Catalog final : public LLFloater
{
public:
    explicit Catalog(const LLSD& key) : LLFloater(key) {}
    bool matchesKey(const LLSD&) override { return true; }
    bool postBuild() override;
    void onOpen(const LLSD&) override;
    void onClose(bool quitting) override;
    void draw() override;
    void reshape(S32 width, S32 height, bool fromParent = true) override;
    bool handleKeyHere(KEY key, MASK mask) override;
    void angle(int frame);
    void rotate(int steps) { angle(mFrame + steps); }

private:
    struct Tile { LLPanel* panel{}; LLIconCtrl* photo{}; LLButton* button{}; LLTextBox* credit{}; LLSD card; };
    struct Image { LLUIImagePtr texture; F64 touched = 0.; std::size_t bytes = 0; };
    void browse(bool reset = true);
    void populate(const LLSD&);
    void select(const LLSD&);
    void signIn();
    void poll();
    void action(const std::string&);
    void images();
    void image(const std::string&, LLIconCtrl*);
    void layout();
    void status(const std::string&);
    bool current() const;
    void clear();
    void controls(bool loaded);
    void loadCache();
    void saveCache();
    void home();
    void createCard();
    void setReviewer(bool enabled);
    void resetSearch(const std::string& category);
    void uploads();
    void authentication(Policy::SignIn, const std::string& message = {});
    void stopSignIn(Policy::SignIn, const std::string& message = {});

    std::vector<Tile> mTiles;
    std::map<std::string, Image> mImages;
    std::map<std::string, bool> mPendingImages;
    std::map<std::string, F64> mFailedImages;
    LLSD mPage, mDetail;
    LLSD mDisk;
    LLUUID mSession;
    LLUUID mProofNotification;
    Policy::SignIn mSignIn = Policy::SignIn::SignedOut;
    std::string mBase, mToken, mNextCursor, mCursor, mVerifier, mDevice;
    std::string mCreatorFilter;
    std::string mPendingReference;
    std::vector<std::string> mBack;
    U64 mRevision = 0, mSelection = 0, mAuth = 0;
    U64 mLifetime = 0;
    F64 mNextPoll = 0., mExpires = 0., mNextImages = 0.;
    F64 mAccessUntil = 0.;
    int mFrame = 0;
    bool mBuilt = false, mBusy = false, mPolling = false;
    bool mAnonymous = false;
    bool mReviewer = false;
    bool mOffline = false, mCacheDirty = false, mCacheBusy = false;
    F64 mCacheAt = 0.;
};
}
