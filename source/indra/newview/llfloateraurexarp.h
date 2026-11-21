#pragma once
#include "llfloater.h"
#include "lluuid.h"
#include "llaurexarpstats.h"
class LLFloaterAurexaRP final:public LLFloater {
public:explicit LLFloaterAurexaRP(const LLSD& key):LLFloater(key){}bool postBuild() override;void onOpen(const LLSD&) override;void draw() override;
bool handleMouseDown(S32 x,S32 y,MASK mask) override;
bool handleMouseUp(S32 x,S32 y,MASK mask) override;
bool handleHover(S32 x,S32 y,MASK mask) override;
void onMouseCaptureLost() override;
bool handleDragAndDrop(S32 x,S32 y,MASK mask,bool drop,EDragAndDropType type,
                       void* cargo,EAcceptance* accept,std::string& tooltip) override;
void openFoodLabeler();
void beginFoodPick(bool batch = false, bool same = false);
void inspectWorldFood(const LLSD& recipe);
private:
void bindFoodLabeler();
void resetFoodLabelAccount();
void showFoodAdvanced(bool advanced);
void refreshQuickChoices(bool suggest);
void selectQuickFood(const LLUUID& item);
void renderQuickFood();
void setQuickInventory(bool visible);
void saveQuickFood(bool eat);
bool applyFoodLabel(LLSD recipe,bool save,bool eat);
bool queueFoodLabel(const LLUUID& item);
bool queueWorldFood(LLSD recipe);
void refreshFoodHistory();
void beginServingPick(const std::string& recipe);
void showFoodLabel();
void previewFoodLabel();
void commitFoodLabel(bool save,bool eat,bool share=false);
void bindHomeTool();
void homePage(const char* page);
void refreshHomeGuide();
void homeNearby(bool suggestions);
void pickHomeObject(bool guide);
void useHomeObject(const LLUUID& object, bool guide);
void showHomeFood();
void fillHomeFood(bool changed);
void saveHomeFood(bool eat, bool advanced);
LLUUID mHomeObject;
LLSD mHomeSuggestions;
int mHomeStep=0, mHomeRoom=0;
bool mHomeSimpleFood=false, mHomeFoodAdjusted=false;
std::vector<LLSD> mFoodLabels;
LLSD mDeletedFood,mLastWorldFood,mFoodHistory;
bool mBatchWorldFood=false;
LLSD mQuickFood,mQuickChoices;
LLUUID mFoodLabelAccount;
F64 mFoodDropHighlight=0.,mFoodUndoUntil=0.;
private:void refreshZones();void selectZone();void bindZones();void refreshObjects();void bindFood();void renderFoodCards();void refreshFood();void selectObject();void selectFood();F64 mNext=0.,mFoodSearchAt=0.;bool mOptionsLoaded=false;LLSD mZoneSnapshot,mTemplates;std::vector<int> mFoodResults;int mFoodPage=0,mFoodSelection=-1;bool mFoodGrid=true;int mDraggedRecipe=-1;LLUUID mDragAvatar;bool mOverServing=false;
};
class LLFloaterAurexaRPHUD final:public LLFloater {
public:explicit LLFloaterAurexaRPHUD(const LLSD& key):LLFloater(key){}bool postBuild() override;void onOpen(const LLSD&) override;void draw() override;
private:AurexaRPStats::Values mShown=AurexaRPStats::fullNeeds,mLast=AurexaRPStats::fullNeeds,mFlash{};F64 mAt=0,mSaved=0,mOpened=0;bool mPlace=true;
};

class LLFloaterAeloHomeActions final : public LLFloater
{
public:
    explicit LLFloaterAeloHomeActions(const LLSD& key) : LLFloater(key) {}
    bool postBuild() override;
    void showFor(const LLSD& assignment, S32 x, S32 y);
private:
    LLUUID mAssignment, mAccount;
    std::string mRole;
};
