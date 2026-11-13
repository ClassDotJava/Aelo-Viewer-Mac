/** Aelo appearance preferences. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_THEME_H
#define LL_AUREXA_THEME_H
#include "llfloater.h"
namespace AurexaTheme { void apply(); void initializeChatPreferences(); }
class LLFloaterAurexaTheme final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaTheme(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void onOpen(const LLSD& key) override;
    void draw() override;
    void selectTheme(const std::string& mode);
    void openShopHudPack(const std::string& id);
private:
    bool mPremiumGallery=false;
    bool mPackGallery=false;
    unsigned mHudPackRevision = 0;
    std::string mShopGallerySignature;
    std::string mDownloadToShow;
    S32 mPurchasedCardsInset = 0;
    void refreshShopCards();
    void activateShopCard(const std::string& id);
    void refresh() override;
};
class LLFloaterAurexaDock final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaDock(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void draw() override;
private:
    void refreshMode();
    void refreshOrbitSizes();
    void refreshButtonSize();
    unsigned mSizeRevision = 0;
    LLSD mSizableButtons;
    bool mOrbit = false;
};
class LLFloaterAurexaToolbarTools final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaToolbarTools(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void onOpen(const LLSD& key) override;
    void draw() override;
    bool handleKeyHere(KEY key, MASK mask) override;
private:
    void refresh() override;
    void refreshOrbit();
    void updateOrbitActions();
    void configureMode();
    void updateActions();
    void change(int action);
    int targetLocation() const;
    std::string signature() const;
    std::string mSignature;
    bool mOrbit = false;
    unsigned mOrbitRevision = 0;
    int mOrbitVisible = -1;
};
class LLFloaterAurexaSounds final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaSounds(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void onOpen(const LLSD& key) override;
private:
    void loadSounds();
    void refreshSound();
};
#endif
