/** Aelo Inventory workspace. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llfloateraurexa.h"
#include "llsidepanelinventory.h"
#include "llpanelmaininventory.h"
#include "llinventorypanel.h"
#include "llinventorymodel.h"
#include "llinventorymodelbackgroundfetch.h"
#include "llfolderview.h"
#include "llfolderviewmodelinventory.h"
#include "llbutton.h"
#include "llfiltereditor.h"
#include "llfloaterreg.h"
#include "lltextbox.h"
#include "lltabcontainer.h"
#include "llframetimer.h"

LLFloaterAurexa::LLFloaterAurexa(const LLSD& key) : LLFloaterSidePanelContainer(key) {}
bool LLFloaterAurexa::postBuild()
{
    if (!LLFloaterSidePanelContainer::postBuild()) return false;
    mInventory = findChild<LLSidepanelInventory>("main_panel");
    if (!mInventory) return false;
    getChild<LLButton>("all_folders")->setClickedCallback([this](LLUICtrl*, const LLSD&) {
        mPendingInbox=false;mPendingOpen=LLSD();
        auto* main = mInventory->getMainInventoryPanel();
        if (main->isSingleFolderMode()) main->toggleViewMode();
        main->selectAllItemsPanel();
        main->resetFilters();
        main->getChild<LLFilterEditor>("inventory search editor")->setText(std::string());
    });
    const std::pair<const char*, LLFolderType::EType> locations[] = {
        {"clothing", LLFolderType::FT_CLOTHING}, {"objects", LLFolderType::FT_OBJECT},
        {"textures", LLFolderType::FT_TEXTURE}, {"animations", LLFolderType::FT_ANIMATION},
        {"landmarks", LLFolderType::FT_LANDMARK}, {"trash", LLFolderType::FT_TRASH}};
    for (const auto& location : locations)
        getChild<LLButton>(location.first)->setClickedCallback([this, type=location.second](LLUICtrl*, const LLSD&) {
            showFolder(gInventory.findCategoryUUIDForType(type));
        });
    getChild<LLButton>("outfits")->setClickedCallback([](LLUICtrl*,const LLSD&) { LLFloaterReg::showInstance("appearance"); });
    getChild<LLButton>("received")->setClickedCallback([this](LLUICtrl*,const LLSD&){mPendingOpen=LLSD();mPendingInbox=true;mNextReady=0.;mInventory->openInbox();});
    getChild<LLButton>("guide")->setClickedCallback([this](LLUICtrl*,const LLSD&) {
        auto* tips = getChild<LLTextBox>("instructions"); tips->setVisible(!tips->getVisible());
    });
    // Native rows are built incrementally on idle and updated by the existing
    // inventory observer. No second all-items index, card pool or metadata scan.
    return true;
}
void LLFloaterAurexa::showFolder(const LLUUID& id)
{
    if (!mInventory || id.isNull()) return;
    mPendingInbox=false;
    if(!gInventory.isInventoryUsable()){mPendingOpen["folder"]=id;mAwaitingInventory=true;mNextReady=0.;return;}
    if(!gInventory.getCategory(id))return;
    auto* main = mInventory->getMainInventoryPanel();
    if (!main) return;
    main->initSingleFolderRoot(id);
    main->selectAllItemsPanel();
    main->resetFilters();
    main->getChild<LLFilterEditor>("inventory search editor")->setText(std::string());
    if (!main->isSingleFolderMode()) main->toggleViewMode();
    main->setViewMode(LLPanelMainInventory::MODE_LIST);
    main->setSingleFolderViewRoot(id);
}
void LLFloaterAurexa::onOpen(const LLSD& key)
{
    LLFloaterSidePanelContainer::onOpen(key);
    if (mInventory) mInventory->onOpen(key);
    if (gFloaterView) gFloaterView->adjustToFitScreen(this, false);
    mAwaitingInventory=true;mNextReady=0.;
    mPendingOpen=key;
    if(gInventory.isInventoryUsable())applyOpenRequest();
}
void LLFloaterAurexa::applyOpenRequest(){
    const LLSD key=mPendingOpen;mPendingOpen=LLSD();
    if(key.has("folder"))showFolder(key["folder"].asUUID());
    if(key.has("search")&&mInventory){
        auto* main=mInventory->getMainInventoryPanel();if(!main)return;
        if(main->isSingleFolderMode())main->toggleViewMode();main->selectAllItemsPanel();
        main->getChild<LLFilterEditor>("inventory search editor")->setText(key["search"].asString());main->onFilterEdit(key["search"].asString());
    }
}

std::vector<LLUUID> LLFloaterAurexa::creatorSelection() const
{
    std::vector<LLUUID> result;
    auto* panel = mInventory ? mInventory->getActivePanel() : nullptr;
    if (panel && panel->getRootFolder())
        for (auto* item : panel->getRootFolder()->getSelectionList())
            if (auto* model = dynamic_cast<LLFolderViewModelItemInventory*>(item->getViewModelItem()))
                result.push_back(model->getUUID());
    return result;
}

void LLFloaterAurexa::draw(){
 const F64 now=LLFrameTimer::getTotalSeconds();
 if(mInventory && now>=mNextReady && (mAwaitingInventory||mPendingInbox)){
  mNextReady=now+.5;
  if(gInventory.isInventoryUsable()){
   if(mAwaitingInventory){mInventory->initInventoryViews();mAwaitingInventory=false;applyOpenRequest();}
   if(mPendingInbox){const auto inbox=gInventory.findCategoryUUIDForType(LLFolderType::FT_INBOX);if(inbox.notNull()){
    LLInventoryModelBackgroundFetch::instance().start(inbox);mInventory->openInbox();mPendingInbox=false;
   }}
  }
  getChild<LLTextBox>("load_status")->setText(mAwaitingInventory?std::string("Loading inventory… Your folders will appear automatically."):mPendingInbox?std::string("Waiting for Marketplace deliveries…"):std::string("Ready. Right-click an item for Add, Wear, Detach and more."));
 }
 LLFloaterSidePanelContainer::draw();
}
