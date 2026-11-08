#pragma once
#include "llfloater.h"
#include "llaurexarpstats.h"
class LLFloaterAurexaRP final:public LLFloater {
public:explicit LLFloaterAurexaRP(const LLSD& key):LLFloater(key){}bool postBuild() override;void onOpen(const LLSD&) override;void draw() override;
private:void refreshObjects();void refreshFood();void selectObject();void selectFood();F64 mNext=0.;
};
class LLFloaterAurexaRPHUD final:public LLFloater {
public:explicit LLFloaterAurexaRPHUD(const LLSD& key):LLFloater(key){}void onOpen(const LLSD&) override;void draw() override;
private:AurexaRPStats::Values mShown{{100,100,100,100}},mLast{{100,100,100,100}};std::array<F64,4> mFlash{{0,0,0,0}};F64 mAt=0,mSaved=0,mOpened=0;
};
