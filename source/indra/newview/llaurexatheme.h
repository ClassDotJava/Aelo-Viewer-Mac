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
private:
    bool mPremiumGallery=false;
    void refresh() override;
};
class LLFloaterAurexaDock final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaDock(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
};
class LLFloaterAurexaToolbarTools final : public LLFloater
{
    friend class LLFloaterReg;
public:
    explicit LLFloaterAurexaToolbarTools(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void onOpen(const LLSD& key) override;
    void draw() override;
private:
    void refresh() override;
    void updateActions();
    void change(int action);
    int targetLocation() const;
    std::string signature() const;
    std::string mSignature;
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
