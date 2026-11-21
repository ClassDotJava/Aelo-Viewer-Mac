// SPDX-License-Identifier: LGPL-2.1-only
#include "llviewerprecompiledheaders.h"
#include "llrpoutfitcatalog.h"
#include "llrpoutfitcatalogpolicy.h"
#include "llaurexashopaccount.h"
#include "llaurexashopapi.h"
#include "llaurexarp.h"
#include "lldir.h"
#include "llagent.h"
#include "llagentui.h"
#include "llbase64.h"
#include "llbutton.h"
#include "llappearancemgr.h"
#include "llcommandhandler.h"
#include "llclipboard.h"
#include "llcombobox.h"
#include "llfloaterreg.h"
#include "llframetimer.h"
#include "llfocusmgr.h"
#include "lliconctrl.h"
#include "llimagepng.h"
#include "llimagejpeg.h"
#include "lllineeditor.h"
#include "llmutelist.h"
#include "llnotifications.h"
#include "llnotificationsutil.h"
#include "llscrollcontainer.h"
#include "llscrolllistctrl.h"
#include "llscrolllistitem.h"
#include "llsdutil.h"
#include "lltextbox.h"
#include "lltexteditor.h"
#include "llurlentry.h"
#include "llurlregistry.h"
#include "llviewercontrol.h"
#include "llviewertexture.h"
#include "llweb.h"
#include "lluri.h"
#include "workqueue.h"

namespace RPOutfitCatalog
{
namespace
{
class OutfitLink final : public LLCommandHandler
{
public:
    OutfitLink() : LLCommandHandler("aelo_outfit", UNTRUSTED_THROTTLE) {}
    bool canHandleUntrusted(const LLSD& tokens, const LLSD&, LLMediaCtrl* web, const std::string& nav) override
    { return tokens.size() == 1 && Policy::navigation(tokens[0].asString(), nav, web != nullptr); }
    bool handle(const LLSD& tokens, const LLSD&, const std::string&, LLMediaCtrl*) override
    {
        if (tokens.size() != 1) return false;
        const auto id = Policy::reference(tokens[0].asString());
        if (id.empty()) return false;
        open(id);
        return true;
    }
} outfitLink;

class OutfitUrl final : public LLUrlEntryBase
{
public:
    OutfitUrl()
    {
        mPattern = boost::regex("(?:secondlife:///app/aelo_outfit/|https://(?:aelo-outfit-catalog-production\\.up\\.railway\\.app|decoration-shop-production-94e1\\.up\\.railway\\.app)/outfits/)(?:[2-9A-HJ-NP-Z]{12}|[A-Za-z0-9_-]{22})/?(?![A-Za-z0-9_/-])", boost::regex::icase);
        mMenuName = "menu_url_slapp.xml";
        mTooltip = "Open this outfit in Aelo's native Outfit Catalog";
    }
    std::string getUrl(const std::string& value) const override { return Policy::viewerLink(Policy::fromLink(value)); }
    std::string getLabel(const std::string& value, const LLUrlLabelCallback&) override { return "Outfit · " + Policy::fromLink(value); }
};
// Fit pixels while drawing; never move a control to fit its image. Scroll
// containers reshape their document independently of the selected card.
class Poster : public LLIconCtrl
{
public:
    explicit Poster(const Params& p) : LLIconCtrl(p) {}
    void draw() override
    {
        const auto image=getImage();
        if(image.notNull())
        {
            const auto box=getLocalRect();
            const F32 fit=llmin(static_cast<F32>(box.getWidth())/llmax(1,image->getWidth()),
                               static_cast<F32>(box.getHeight())/llmax(1,image->getHeight()));
            const S32 width=ll_round(image->getWidth()*fit),height=ll_round(image->getHeight()*fit);
            const S32 x=(box.getWidth()-width)/2,y=(box.getHeight()-height)/2;
            image->draw(LLRect(x,y+height,x+width,y),LLColor4::white % getDrawContext().mAlpha);
        }
        LLUICtrl::draw();
    }
};
class Spin final : public Poster
{
public:
    Spin(const Params& p, Catalog& catalog) : Poster(p), mCatalog(catalog) {}
    bool handleMouseDown(S32 x, S32, MASK) override { mX=x; gFocusMgr.setMouseCapture(this); return true; }
    bool handleMouseUp(S32, S32, MASK) override { if(hasMouseCapture())gFocusMgr.setMouseCapture(nullptr); return true; }
    bool handleHover(S32 x, S32 y, MASK mask) override
    {
        if(hasMouseCapture() && std::abs(x-mX)>=8) { mCatalog.rotate((mX-x)/8); mX=x; return true; }
        return Poster::handleHover(x,y,mask);
    }
private: Catalog& mCatalog; S32 mX=0;
};
bool localBlocked(const LLSD& card)
{
    const LLUUID owner(card["owner_key"].asString());
    return owner.notNull() && LLMuteList::getInstance()->isMuted(owner);
}
LLPointer<LLImageRaw> decode(const std::string& encoded)
{
    if (encoded.empty() || encoded.size() > 3 * 1024 * 1024) return {};
    const auto bytes = LLBase64::decodeAsString(encoded);
    if (bytes.size() < 24 || bytes.size() > 2 * 1024 * 1024) return {};
    const auto dimension = [&bytes](int offset)
    {
        U32 result = 0;
        for (int i = 0; i < 4; ++i) result = (result << 8) | static_cast<U8>(bytes[offset + i]);
        return result;
    };
    LLPointer<LLImageFormatted> image;
    if (bytes.starts_with("\x89PNG"))
    {
        if (dimension(16) > 1024 || dimension(20) > 1024) return {};
        image = new LLImagePNG;
    }
    else if (static_cast<U8>(bytes[0]) == 255 && static_cast<U8>(bytes[1]) == 216) image = new LLImageJPEG;
    else return {};
    auto* data = image->allocateData(static_cast<S32>(bytes.size()));
    if (!data) return {};
    std::copy(bytes.begin(), bytes.end(), data);
    if (!image->updateData() || image->getWidth() > 1024 || image->getHeight() > 1024) return {};
    LLPointer<LLImageRaw> raw = new LLImageRaw;
    return image->decode(raw, 0.f) ? raw : LLPointer<LLImageRaw>{};
}
}

void registerLinks()
{
    // Called by initBase after common fonts load. URL registry construction
    // parses control rows whose default font parameters need that registry.
    static bool registered = false;
    if (!registered) { registered = true; LLUrlRegistry::instance().registerUrl(new OutfitUrl, true); }
}
void open(const std::string& reference)
{
    if (!gSavedSettings.getBOOL("AeloNativeOutfitCatalog")) { LLFloaterReg::showInstance("appearance"); return; }
    LLSD key;
    const auto id = Policy::reference(reference);
    if (!id.empty()) key["reference"] = id;
    if (auto* catalog = LLFloaterReg::getTypedInstance<Catalog>("aelo_outfit_catalog")) catalog->openFloater(key);
}
void openSignIn()
{
    if (!gSavedSettings.getBOOL("AeloNativeOutfitCatalog")) { LLFloaterReg::showInstance("appearance"); return; }
    LLSD key; key["sign_in"] = true;
    if (auto* catalog = LLFloaterReg::getTypedInstance<Catalog>("aelo_outfit_catalog")) catalog->openFloater(key);
}
void openMyUploads(const std::string& reference)
{
    if (!gSavedSettings.getBOOL("AeloNativeOutfitCatalog")) { LLFloaterReg::showInstance("appearance"); return; }
    LLSD key; key["category"] = "mine";
    const auto id = Policy::reference(reference);
    if (!id.empty()) key["reference"] = id;
    if (auto* catalog = LLFloaterReg::getTypedInstance<Catalog>("aelo_outfit_catalog")) catalog->openFloater(key);
}

bool Catalog::postBuild()
{
    auto* oldPreview=getChild<LLIconCtrl>("preview");
    auto* parent=oldPreview->getParent();
    LLIconCtrl::Params preview; preview.name="preview"; preview.rect=oldPreview->getRect();
    preview.follows.flags=FOLLOWS_LEFT|FOLLOWS_TOP;
    preview.interactable=true; preview.mouse_opaque=true;
    parent->removeChild(oldPreview); delete oldPreview;
    parent->addChild(new Spin(preview,*this));
    const auto bind = [this](const char* name, auto callback)
    { getChild<LLButton>(name)->setClickedCallback([callback](LLUICtrl*, const LLSD&) { callback(); }); };
    bind("search", [this] { mCreatorFilter.clear();browse(); });
    bind("retry", [this] { browse(); });
    bind("sign_in", [this] { signIn(); });
    bind("my_uploads", [this] { uploads(); });
    bind("cancel_sign_in", [this] { stopSignIn(Policy::SignIn::SignedOut, "Sign-in canceled. Choose Sign in when ready."); });
    bind("anonymous", [this] { clear(); mPendingReference.clear(); mAnonymous=true; mToken.clear();authentication(Policy::SignIn::SignedOut);setReviewer(false);home(); });
    bind("home", [this] { home(); });
    bind("create", [this] { createCard(); });
    bind("next", [this] { if (!mNextCursor.empty()) { mBack.push_back(mCursor); mCursor = mNextCursor; browse(false); } });
    bind("previous", [this] { if (!mBack.empty()) { mCursor = mBack.back(); mBack.pop_back(); browse(false); } });
    bind("surprise", [this] { if (!mTiles.empty()) { const auto i = ll_rand(static_cast<S32>(mTiles.size())); select(mTiles[i].card); } });
    bind("filters", [this] { auto* panel=getChild<LLPanel>("filters_panel");panel->setVisible(!panel->getVisible());sendChildToFront(panel); });
    bind("apply_filters", [this] { getChild<LLPanel>("filters_panel")->setVisible(false);browse(); });
    bind("clear_filters", [this]
    {
        mCreatorFilter.clear();
        for(const auto* name:{"filter_body_fit","filter_occasion","filter_season"})getChild<LLLineEditor>(name)->clear();
        getChild<LLComboBox>("filter_presentation")->setCurrentByIndex(0);
        getChild<LLPanel>("filters_panel")->setVisible(false);browse();
    });
    for (const auto* name : {"category", "style"})
        getChild<LLComboBox>(name)->setCommitCallback([this](LLUICtrl*, const LLSD&) { browse(); });
    getChild<LLLineEditor>("query")->setCommitCallback([this](LLUICtrl*, const LLSD&) { browse(); });
    bind("save", [this] { action(mDetail["saved"].asBoolean()?"unsave":"save"); });
    bind("follow", [this] { action(mDetail["following"].asBoolean() ? "unfollow" : "follow"); });
    bind("report", [this]
    {
        auto* panel = getChild<LLPanel>("report_panel"); panel->setVisible(true); sendChildToFront(panel);
        getChild<LLTextEditor>("report_reason")->setFocus(true);
    });
    bind("send_report", [this] { action("report"); });
    bind("cancel_report", [this] { getChild<LLPanel>("report_panel")->setVisible(false); getChild<LLTextEditor>("report_reason")->setText(std::string{}); });
    bind("unpublish", [this] { action("unpublish"); });
    bind("edit", [this] { action("edit"); });
    bind("delete", [this] { action("delete"); });
    bind("submit", [this]
    {
        if (!mDetail["mine"].asBoolean()) return;
        const auto handle=getHandle(); const auto selection=mSelection;
        LLSD args;args["TITLE"]=mDetail["title"];
        LLNotificationsUtil::add("AeloOutfitSubmitCatalog",args,LLSD(),[handle,selection](const LLSD& notice,const LLSD& response)
        {
            auto* self=dynamic_cast<Catalog*>(handle.get());
            if(self&&self->current()&&self->mSelection==selection&&LLNotificationsUtil::getSelectedOption(notice,response)==0)
                self->action("submit");
            return false;
        });
    });
    bind("more", [this] { mCreatorFilter=mDetail["creator_key"].asString();getChild<LLLineEditor>("query")->clear();browse(); });
    bind("copy", [this]
    {
        if (mDetail["code"].asString().empty()) return;
        const auto text = utf8str_to_wstring(Policy::viewerLink(mDetail["code"].asString()));
        LLClipboard::instance().copyToClipboard(text, 0, static_cast<S32>(text.size()));
        status("In-viewer outfit link copied. Paste it in Aelo chat to open this card here.");
    });
    bind("buy", [this]
    {
        const auto* row = getChild<LLScrollListCtrl>("pieces")->getFirstSelected();
        if (!row) return;
        const int index = row->getValue().asInteger();
        if (index < 0 || index >= mDetail["pieces"].size()) return;
        const auto url = mDetail["pieces"][index]["url"].asString();
        if (!url.starts_with("https://marketplace.secondlife.com/p/") &&
            !url.starts_with("https://marketplace.secondlife.com/stores/") &&
            !url.starts_with("https://maps.secondlife.com/secondlife/")) return;
        status("Opening " + LLURI(url).hostName() + " in the viewer browser.");
        LLWeb::loadURLInternal(url);
    });
    bind("left", [this] { angle(mFrame - 1); });
    bind("right", [this] { angle(mFrame + 1); });
    bind("try", [this]
    {
        status("Shared cards contain rendered pictures and seller links. Open your owned item in Creator Workspace → Rig Preview to check fit.");
        LLFloaterReg::showInstance("aurexa_creator", LLSD("rig_preview"));
    });
    mBuilt = true;
    return true;
}

void Catalog::status(const std::string& text) { getChild<LLTextBox>("status")->setText(text); }
bool Catalog::current() const { return mSession == gAgent.getSessionID() && mBase == AurexaShopAPI::endpoint(); }
void Catalog::authentication(Policy::SignIn state,const std::string& message)
{
    mSignIn=state;
    std::string text=message;
    if(text.empty())
    {
        if(state==Policy::SignIn::SignedIn) { std::string name;LLAgentUI::buildFullname(name);text=name.empty()?"Signed in to Aelo":"Signed in as "+name; }
        else if(state==Policy::SignIn::Checking) text="Checking your Aelo sign-in…";
        else if(state==Policy::SignIn::Confirming) text="Waiting for you to approve the avatar verification prompt.";
        else if(state==Policy::SignIn::Waiting) text="Verification sent. Waiting for the account service…";
        else text="Sign in to open details and see My uploads.";
    }
    getChild<LLTextBox>("auth_state")->setText(text);
    getChild<LLTextBox>("auth_state")->setToolTip(text);
    auto* signIn=getChild<LLButton>("sign_in");
    signIn->setLabel(std::string(state==Policy::SignIn::SignedIn?"Signed in":Policy::signingIn(state)?"Signing in…":"Sign in"));
    signIn->setEnabled(!Policy::signingIn(state)&&state!=Policy::SignIn::SignedIn);
    getChild<LLButton>("cancel_sign_in")->setVisible(Policy::signingIn(state)&&mToken.empty());
}
void Catalog::stopSignIn(Policy::SignIn state,const std::string& message)
{
    ++mAuth; mDevice.clear();mVerifier.clear();mPolling=false;
    const auto id=mProofNotification;mProofNotification.setNull();
    if(id.notNull())if(auto notice=LLNotifications::instance().find(id))LLNotifications::instance().cancel(notice);
    authentication(state,message);
}
void Catalog::setReviewer(bool enabled)
{
    if (enabled == mReviewer) return;
    mReviewer = enabled;
    auto* category = getChild<LLComboBox>("category");
    const auto previous = category->getValue();
    category->removeall();
    for (const auto& entry : std::initializer_list<std::pair<const char*, const char*>>{
        {"New outfits", "new"}, {"Trending", "trending"}, {"Staff picks", "staff"},
        {"Following", "following"}, {"Favorites", "favorites"}, {"My uploads", "mine"}})
        category->add(entry.first, LLSD(entry.second));
    if (previous.asString() == "review") category->setCurrentByIndex(0);
    else category->setValue(previous);
}
void Catalog::home()
{
    resetSearch("new");browse();
}
void Catalog::resetSearch(const std::string& category)
{
    mPendingReference.clear(); mCreatorFilter.clear();
    getChild<LLLineEditor>("query")->clear();
    getChild<LLComboBox>("category")->setValue(LLSD(category));
    getChild<LLComboBox>("style")->setCurrentByIndex(0);
    for (const auto* name : {"filter_body_fit", "filter_occasion", "filter_season"}) getChild<LLLineEditor>(name)->clear();
    getChild<LLComboBox>("filter_presentation")->setCurrentByIndex(0);
}
void Catalog::uploads() { resetSearch("mine");browse();if(mToken.empty()&&!Policy::signingIn(mSignIn))signIn(); }
void Catalog::createCard()
{
    if (!gSavedSettings.getBOOL("AeloOutfitCards")) { status("Enable Outfit Cards in preferences to share a look."); return; }
    const auto outfit = LLAppearanceMgr::instance().getBaseOutfitUUID();
    if (outfit.isNull()) { LLFloaterReg::showInstance("appearance"); status("Save your current look as an outfit, then choose Create outfit card in Outfits."); return; }
    LLFloaterReg::showInstance("aelo_outfit_card", LLSD(outfit));
}
void Catalog::controls(bool loaded)
{
    const LLSD& detail=mDetail;
    for(const auto* name:{"save","follow","report","unpublish","delete","edit","more","copy","buy","try","submit"})
        getChild<LLButton>(name)->setEnabled(loaded);
    const bool mine=loaded&&detail["mine"].asBoolean();
    for(const auto* name:{"unpublish","delete","edit"})getChild<LLButton>(name)->setVisible(mine);
    const bool listed=detail["audience"].asString()=="public"&&detail["listed"].asBoolean();
    const bool pendingPublic=listed&&detail["review"].asString()=="pending";
    const bool published=listed&&detail["review"].asString()=="approved";
    const bool general=detail["maturity"].asString()!="adult"&&detail["maturity"].asString()!="moderate";
    auto* publish=getChild<LLButton>("submit");
    publish->setVisible(mine);
    publish->setEnabled(mine&&general&&!pendingPublic&&!published);
    publish->setLabel(std::string(published?"Published in Discover":pendingPublic?"Awaiting website review":!general?"Private · General-rated cards only":"Publish to Discover…"));
    publish->setToolTip(std::string(published?"This card is already listed in public discovery.":pendingPublic?"The owner approves submissions on the website: Owner Studio → Outfit Catalog.":!general?"Public discovery currently accepts General-rated cards only.":"Submit this existing card for public discovery. Your outfit code stays the same."));
    getChild<LLButton>("report")->setVisible(loaded&&!mine);
    getChild<LLButton>("follow")->setEnabled(loaded&&!mine);
    getChild<LLLineEditor>("detail_title")->setEnabled(mine);
    auto* panel=getChild<LLPanel>("detail");
    panel->reshape(340,mine?674:644);
    for(const auto* name:{"left","right"})getChild<LLButton>(name)->setEnabled(loaded&&detail["spin_frames"].asInteger()>0);
}
void Catalog::clear()
{
    const bool keepSignIn=current()&&!mToken.empty()&&mSignIn==Policy::SignIn::SignedIn;
    ++mRevision; ++mSelection; ++mLifetime;
    stopSignIn(keepSignIn?Policy::SignIn::SignedIn:Policy::SignIn::SignedOut);
    mDevice.clear(); mVerifier.clear(); mImages.clear(); mPendingImages.clear(); mFailedImages.clear();
    for (auto& tile : mTiles) tile.panel->die();
    mTiles.clear(); mDetail = LLSD(); mPage = LLSD();
    mPendingReference.clear();
    controls(false);
    getChild<LLLineEditor>("detail_title")->clear();
    getChild<LLTextBox>("detail_credit")->setText(std::string("Choose an outfit to see its details."));
    getChild<LLIconCtrl>("preview")->setImage(LLUIImagePtr{});
    getChild<LLScrollListCtrl>("pieces")->deleteAllItems();
    getChild<LLPanel>("report_panel")->setVisible(false);
    getChild<LLTextEditor>("report_reason")->setText(std::string{});
    getChild<LLTextBox>("card_state")->setText(std::string{});
    mBusy = mPolling = false;
}
void Catalog::onOpen(const LLSD& key)
{
    if(!gSavedSettings.getBOOL("AeloNativeOutfitCatalog")) { LLFloaterReg::showInstance("appearance"); closeFloater(); return; }
    LLFloater::onOpen(key); clear();
    mAnonymous=false;
    setReviewer(false);
    mSession = gAgent.getSessionID(); mBase = AurexaShopAPI::endpoint(); mToken = AurexaShopAccount::token();
    if(key["category"].asString()=="mine")resetSearch("mine");
    mPendingReference=Policy::reference(key["reference"].asString());
    authentication(mToken.empty()?Policy::SignIn::SignedOut:Policy::SignIn::Checking);
    mOffline=false; mDisk=LLSD(); loadCache();
    browse();
    if (!mPendingReference.empty()) { LLSD card; card["id"] = mPendingReference; select(card); }
    if (key["sign_in"].asBoolean()) signIn();
}
void Catalog::onClose(bool quitting) { if(current())saveCache(); clear(); mPendingReference.clear(); LLFloater::onClose(quitting); }

void Catalog::loadCache()
{
    const auto main=LL::WorkQueue::getInstance("mainloop"), worker=LL::WorkQueue::getInstance("General");
    if(!main||!worker)return;
    const auto handle=getHandle();const auto session=mSession;const auto base=mBase;
    const auto path=gDirUtilp->getExpandedFilename(LL_PATH_CACHE,"aelo-outfit-thumbnails-"+AurexaShopAPI::sha256(base+gAgent.getID().asString())+".json");
    main->postTo(worker,[path] { return AurexaRP::readJSON(path,4*1024*1024); },[handle,session,base](LLSD cache)
    {
        auto* self=dynamic_cast<Catalog*>(handle.get());
        if(!self||!self->current()||!self->isInVisibleChain()||self->mSession!=session||self->mBase!=base||!cache["page"]["cards"].isArray()||cache["page"]["cards"].size()>24)return;
        if(LLDate::now().secondsSinceEpoch()-cache["saved_at"].asReal()>86400.)return;
        if(!self->mPage["cards"].isArray())self->mDisk=cache;
        if(self->mOffline) { self->populate(cache["page"]); self->status("Offline · Cached public thumbnails. Reconnect to open details or spin views."); }
    });
}
void Catalog::saveCache()
{
    if(!mCacheDirty||mCacheBusy||!mDisk["page"]["cards"].isArray())return;
    const auto main=LL::WorkQueue::getInstance("mainloop"), worker=LL::WorkQueue::getInstance("General");
    if(!main||!worker)return;
    const auto handle=getHandle();const auto session=mSession;
    const auto path=gDirUtilp->getExpandedFilename(LL_PATH_CACHE,"aelo-outfit-thumbnails-"+AurexaShopAPI::sha256(mBase+gAgent.getID().asString())+".json");
    mCacheDirty=false;mCacheBusy=true;
    if(!main->postTo(worker,[path,data=mDisk] { return AurexaRP::writeJSON(path,data); },[handle,session](bool)
    {
        if(auto* self=dynamic_cast<Catalog*>(handle.get());self&&self->mSession==session)self->mCacheBusy=false;
    })) { mCacheBusy=false; mCacheDirty=true; }
}

void Catalog::browse(bool reset)
{
    if (!current()) return;
    const auto code=Policy::code(getChild<LLLineEditor>("query")->getText());
    if(!code.empty())
    { LLSD card;card["id"]=code;select(card);return; }
    if (reset) { mCursor.clear(); mBack.clear(); }
    const auto revision = ++mRevision;
    const auto handle = getHandle();
    const auto requestToken = mToken;
    std::string path = "/v1/outfits/browse?category=" + getChild<LLComboBox>("category")->getValue().asString();
    path += "&q=" + LLURI::escape(getChild<LLLineEditor>("query")->getText());
    path += "&style=" + LLURI::escape(getChild<LLComboBox>("style")->getValue().asString());
    if(!mCreatorFilter.empty())path+="&creator="+mCreatorFilter;
    for(const auto* field:{"body_fit","occasion","season"})
        path+="&"+std::string(field)+"="+LLURI::escape(getChild<LLLineEditor>("filter_"+std::string(field))->getText());
    path+="&presentation="+LLURI::escape(getChild<LLComboBox>("filter_presentation")->getValue().asString());
    if (!mCursor.empty()) path += "&cursor=" + LLURI::escape(mCursor);
    status("Loading outfits…"); mBusy = true;
    AurexaShopAPI::request(mBase, path, requestToken, LLSD(), [handle, revision, requestToken](LLSD page)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || revision != self->mRevision || requestToken != self->mToken) return;
        self->mBusy = false;
        if (page.has("error"))
        {
            self->mOffline=page["http_status"].asInteger()==0||page["http_status"].asInteger()>=500;
            if(self->mOffline&&self->mDisk["page"]["cards"].isArray())
            { self->populate(self->mDisk["page"]); self->status("Offline · Cached public thumbnails. Reconnect for details and spin views."); }
            else self->status(page["error"].asString()+" · Retry or browse without signing in.");
            if(page["http_status"].asInteger()==401&&!requestToken.empty()) { self->stopSignIn(Policy::SignIn::Failed,"Your sign-in expired. Choose Sign in again.");AurexaShopAccount::refresh(); }
            else if(!requestToken.empty()&&self->mSignIn==Policy::SignIn::Checking)self->stopSignIn(Policy::SignIn::Failed,"Could not check your account. Try Sign in again when the service is available.");
            return;
        }
        if (!page["cards"].isArray() || page["cards"].size() > 24) { self->status("This catalog page could not be validated.");if(!requestToken.empty())self->stopSignIn(Policy::SignIn::Failed,"Could not check your account. Try Sign in again.");return; }
        self->mPage = page;
        if(!self->mToken.empty())
        {
            if(page["account_avatar"].asString()!=gAgent.getID().asString())
            { self->stopSignIn(Policy::SignIn::Failed,"The account service could not confirm this avatar. Refresh or sign in again.");return; }
            self->authentication(Policy::SignIn::SignedIn);
        }
        self->setReviewer(page["can_review"].asBoolean());
        self->mOffline=false;
        const auto category=self->getChild<LLComboBox>("category")->getValue().asString();
        if(category!="mine" && category!="review")
        {
            self->mDisk=LLSD();self->mDisk["saved_at"]=LLDate::now().secondsSinceEpoch();
            self->mDisk["page"]["cards"]=LLSD::emptyArray();
            for(const auto& card:llsd::inArray(page["cards"]))
            {
                LLSD summary;
                for(const auto* field:{"id","title","publisher","body_fit","style","hearts","thumbnail","owner_key"})summary[field]=card[field];
                self->mDisk["page"]["cards"].append(summary);
            }
            self->mCacheDirty=true; self->mCacheAt=LLFrameTimer::getElapsedSeconds()+2.;
        }
        self->mNextCursor = page["next_cursor"].asString();
        self->populate(page);
        if(page["cards"].size())self->status(category=="mine"?"Your uploads · Private and pending cards appear here too.":self->mToken.empty()?"Approved thumbnails · Sign in to open a card.":"Choose an outfit to see its pieces and turntable.");
        else self->status(category=="mine"?"No uploads match this account and these filters. Choose Publish outfit in Outfit Card to upload a card.":"No public outfits match yet. Private and pending uploads are under My uploads.");
        if(self->mSignIn==Policy::SignIn::SignedIn&&!self->mPendingReference.empty()&&!self->mDetail.has("id"))
        { LLSD card;card["id"]=self->mPendingReference;self->select(card); }
    });
}

void Catalog::populate(const LLSD& page)
{
    for (auto& tile : mTiles) tile.panel->die();
    mTiles.clear();
    auto* content = getChild<LLPanel>("cards");
    for (const auto& card : llsd::inArray(page["cards"]))
    {
        if (localBlocked(card)) continue;
        Tile tile; tile.card = card;
        LLPanel::Params p; p.name = "outfit_tile"; p.background_visible = true; p.bg_alpha_color = LLUIColorTable::instance().getColor("AurexaControl");
        tile.panel = LLUICtrlFactory::create<LLPanel>(p); content->addChild(tile.panel);
        LLIconCtrl::Params image; image.name = "poster"; image.mouse_opaque = false;
        tile.photo = new Poster(image); tile.panel->addChild(tile.photo);
        LLButton::Params button; button.name = "open_outfit"; button.label = card["title"].asString(); button.tool_tip = "Open " + card["title"].asString();
        tile.button = LLUICtrlFactory::create<LLButton>(button); tile.panel->addChild(tile.button);
        tile.button->setClickedCallback([this, card](LLUICtrl*, const LLSD&) { select(card); });
        LLTextBox::Params text; text.name = "creator"; text.text_color = LLUIColorTable::instance().getColor("AurexaText"); text.use_ellipses = true;
        tile.credit = LLUICtrlFactory::create<LLTextBox>(text); tile.panel->addChild(tile.credit);
        const auto caption=card["mine"].asBoolean()?Policy::visibility(card["audience"].asString(),card["review"].asString(),card["listed"].asBoolean()):card["publisher"].asString()+" · "+card["hearts"].asString()+" saves";
        tile.credit->setText(caption);tile.credit->setToolTip(caption);
        mTiles.push_back(tile);
    }
    layout();
    getChild<LLScrollContainer>("grid")->goToTop();
}

void Catalog::select(const LLSD& card)
{
    if (card.isUndefined() || localBlocked(card)) return;
    const auto reference = Policy::reference(card["id"].asString());
    if (reference.empty()) return;
    mPendingReference = reference;
    if(mOffline) { status("Reconnect to check this card's current access and load its details."); return; }
    if (mToken.empty()) { status("Sign in here to open details and rotate shared outfits."); return; }
    if(mSignIn!=Policy::SignIn::SignedIn) { status("Checking your sign-in before opening this outfit…");return; }
    const auto selection = ++mSelection;
    const auto handle = getHandle();
    mDetail = LLSD(); mFrame = 0;
    controls(false);
    getChild<LLScrollListCtrl>("pieces")->deleteAllItems();
    getChild<LLLineEditor>("detail_title")->clear();
    getChild<LLTextBox>("detail_credit")->setText(std::string("Opening outfit…"));
    getChild<LLIconCtrl>("preview")->setImage(LLUIImagePtr{});
    getChild<LLPanel>("report_panel")->setVisible(false);
    getChild<LLTextEditor>("report_reason")->setText(std::string{});
    status("Opening outfit…");
    AurexaShopAPI::request(mBase, "/v1/outfits/card/" + card["id"].asString(), mToken, LLSD(), [handle, selection](LLSD result)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || self->mSelection != selection) return;
        if (result.has("error") || localBlocked(result["card"]))
        {
            if(result["http_status"].asInteger()==401) { self->clear();self->stopSignIn(Policy::SignIn::Failed,"Your sign-in expired. Choose Sign in again.");AurexaShopAccount::refresh(); }
            self->status("This outfit is unavailable. Refresh the catalog or check your sign-in.");return;
        }
        self->mDetail = result["card"];
        self->setReviewer(self->mReviewer || self->mDetail["can_review"].asBoolean());
        self->controls(true);
        self->mDetail["saved"]=result["saved"];
        self->getChild<LLButton>("save")->setLabel(std::string(result["saved"].asBoolean()?"Remove favorite":"Save to Lookbook"));
        self->mAccessUntil=LLFrameTimer::getElapsedSeconds()+30.;
        auto* pieces = self->getChild<LLScrollListCtrl>("pieces"); pieces->deleteAllItems();
        int index = 0;
        for (const auto& piece : llsd::inArray(self->mDetail["pieces"]))
        {
            LLSD row; row["value"] = index++; row["columns"][0]["column"] = "piece";
            row["columns"][0]["value"] = piece["name"].asString(); row["columns"][1]["column"] = "credit";
            row["columns"][1]["value"] = piece["creator"].asString(); pieces->addElement(row);
        }
        self->getChild<LLLineEditor>("detail_title")->setText(self->mDetail["title"].asString());
        const auto visibility=self->mDetail["mine"].asBoolean()?Policy::visibility(self->mDetail["audience"].asString(),self->mDetail["review"].asString(),self->mDetail["listed"].asBoolean()):std::string("Shared outfit");
        self->getChild<LLTextBox>("card_state")->setText(visibility);
        self->getChild<LLTextBox>("card_state")->setToolTip(visibility);
        self->getChild<LLTextBox>("detail_credit")->setText(self->mDetail["publisher"].asString() + " · " + self->mDetail["body_fit"].asString());
        self->getChild<LLButton>("follow")->setLabel(std::string(self->mDetail["following"].asBoolean() ? "Unfollow" : "Follow creator"));
        const bool mine = self->mDetail["mine"].asBoolean();
        self->getChild<LLLineEditor>("detail_title")->setEnabled(mine);
        self->getChild<LLButton>("edit")->setVisible(mine);
        self->getChild<LLButton>("report")->setVisible(!mine);
        self->getChild<LLButton>("unpublish")->setVisible(mine); self->getChild<LLButton>("delete")->setVisible(mine);
        self->status(self->mDetail["spin_frames"].asInteger() ? "Rendered turntable · Use the arrows to rotate." : "Outfit photo · Buy only through the publisher's confirmed links.");
        self->images();
    });
}

void Catalog::action(const std::string& name)
{
    if (!mDetail.has("id") || mToken.empty()) return;
    const auto handle = getHandle(); const auto selection = mSelection;
    LLSD body; body["id"] = mDetail["id"];
    if(name=="submit")body["consent"]=true;
    if(name=="edit") { body["title"]=getChild<LLLineEditor>("detail_title")->getText();body["revision"]=mDetail["revision"]; }
    if (name == "report")
    {
        auto reason = getChild<LLTextEditor>("report_reason")->getText(); LLStringUtil::trim(reason);
        if (reason.empty()) { status("Tell the reviewer what needs attention before sending your report."); return; }
        body["reason"] = reason;
    }
    if (name == "delete")
    {
        // A second deliberate click is required for permanent removal.
        if (!mDetail["confirm_delete"].asBoolean()) { mDetail["confirm_delete"] = true; status("Click Delete again to permanently remove your card and its hosted pictures."); return; }
    }
    AurexaShopAPI::request(mBase, "/v1/outfits/" + name, mToken, body, [handle, selection, name](LLSD result)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || self->mSelection != selection) return;
        if (result.has("error")) { self->status(result["error"].asString());if(result["http_status"].asInteger()==401){self->stopSignIn(Policy::SignIn::Failed,"Your sign-in expired. Choose Sign in again.");AurexaShopAccount::refresh();}return; }
        if(name=="submit") { self->resetSearch("mine");self->browse();self->select(result["card"]);self->status("Submitted for catalog review. Your card remains available under My uploads.");return; }
        if (name == "follow" || name == "unfollow") { self->mDetail["following"] = result["following"]; self->getChild<LLButton>("follow")->setLabel(std::string(result["following"].asBoolean() ? "Unfollow" : "Follow creator")); }
        if(name=="edit") { self->mDetail["revision"]=result["revision"];self->mDetail["title"]=self->getChild<LLLineEditor>("detail_title")->getText(); }
        if(name=="save"||name=="unsave") { self->mDetail["saved"]=result["saved"];self->getChild<LLButton>("save")->setLabel(std::string(result["saved"].asBoolean()?"Remove favorite":"Save to Lookbook")); }
        if(name=="report") { self->getChild<LLPanel>("report_panel")->setVisible(false);self->getChild<LLTextEditor>("report_reason")->setText(std::string{}); }
        self->status(name == "save" ? "Saved to your Lookbook collection in Favorites." : "Updated.");
        if (name == "delete" || name == "unpublish") { self->clear(); self->browse(); }
    });
}

void Catalog::signIn()
{
    if (!current() || gAgent.getID().isNull()) { status("Log into your avatar first, then sign in here."); return; }
    if(Policy::signingIn(mSignIn)||mSignIn==Policy::SignIn::SignedIn)return;
    mAnonymous=false;
    const auto existing=AurexaShopAccount::token();
    if(!existing.empty())
    {
        mToken=existing;authentication(Policy::SignIn::Checking);AurexaShopAccount::refresh();browse();
        if (!mPendingReference.empty()) { LLSD card;card["id"]=mPendingReference;select(card); }
        return;
    }
    const auto auth = ++mAuth; const auto handle = getHandle();
    authentication(Policy::SignIn::Checking);
    mVerifier = AurexaShopAPI::sha256(LLUUID::generateNewID().asString() + LLUUID::generateNewID().asString());
    LLSD body; body["avatar"] = gAgent.getID().asString(); body["mode"] = "link";
    body["code_challenge_method"] = "S256"; body["code_challenge"] = AurexaShopAPI::challenge(mVerifier);
    status("Checking the trusted account service…");
    AurexaShopAPI::request(mBase, "/v1/auth/device", "", body, [handle, auth](LLSD result)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || self->mAuth != auth) return;
        if (result.has("error")) { self->stopSignIn(Policy::SignIn::Failed,result["error"].asString());return; }
        self->mDevice = result["device_code"].asString();
        if(self->mDevice.empty()||self->mDevice.size()>128) { self->stopSignIn(Policy::SignIn::Failed,"The sign-in service returned an invalid code. Try again.");return; }
        self->mExpires = LLFrameTimer::getElapsedSeconds() + 600.; self->mNextPoll = LLFrameTimer::getElapsedSeconds() + 5.;
        self->authentication(Policy::SignIn::Confirming,"Code "+result["user_code"].asString()+" · Approve the avatar verification prompt to continue.");
        AurexaShopAccount::sendProof(result["service_avatar"].asString(), result["user_code"].asString(),[handle,auth](LLSD proof)
        {
            auto* target=dynamic_cast<Catalog*>(handle.get());
            if(!target||!target->current()||target->mAuth!=auth)
            {
                if(proof["notification"].asUUID().notNull())if(auto notice=LLNotifications::instance().find(proof["notification"].asUUID()))LLNotifications::instance().cancel(notice);
                return;
            }
            if(proof.has("error")) { target->stopSignIn(Policy::SignIn::Failed,proof["error"].asString());return; }
            const auto state=proof["status"].asString();
            if(state=="confirmation_required")target->mProofNotification=proof["notification"].asUUID();
            else if(state=="sent") { target->mProofNotification.setNull();target->authentication(Policy::SignIn::Waiting);target->mNextPoll=LLFrameTimer::getElapsedSeconds()+1.; }
            else if(state=="cancelled") { target->mProofNotification.setNull();target->stopSignIn(Policy::SignIn::SignedOut,"Sign-in canceled. Choose Sign in to try again."); }
        });
    });
}
void Catalog::poll()
{
    const auto now = LLFrameTimer::getElapsedSeconds();
    if (mDevice.empty() || mPolling || now < mNextPoll) return;
    if (now >= mExpires) { stopSignIn(Policy::SignIn::Failed,"That verification code expired. Choose Sign in to try again.");return; }
    if(mSignIn!=Policy::SignIn::Waiting)return;
    mPolling = true; mNextPoll = now + 5.;
    const auto handle = getHandle(); const auto auth = mAuth;
    LLSD body; body["device_code"] = mDevice; body["code_verifier"] = mVerifier;
    AurexaShopAPI::request(mBase, "/v1/auth/token", "", body, [handle, auth](LLSD result)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || self->mAuth != auth) return;
        self->mPolling = false;
        if (result.has("error")) { self->stopSignIn(Policy::SignIn::Failed,result["error"].asString());return; }
        const auto state=result["status"].asString();
        if(state=="authorization_pending"||state=="slow_down")
        { self->mNextPoll=LLFrameTimer::getElapsedSeconds()+llclamp(result["interval"].asInteger(),5,30);self->authentication(Policy::SignIn::Waiting);return; }
        if (result["avatar"].asString() != gAgent.getID().asString() || result["access_token"].asString().empty())
        { self->stopSignIn(Policy::SignIn::Failed,"The sign-in response did not match this avatar. Try signing in again.");return; }
        if (!AurexaShopAccount::adopt(result["access_token"].asString())) { self->stopSignIn(Policy::SignIn::Failed,"The account token could not be saved. Try signing in again.");return; }
        self->mToken = AurexaShopAccount::token();self->stopSignIn(Policy::SignIn::SignedIn);
        AurexaShopAccount::refresh(); self->browse();
        if (!self->mPendingReference.empty()) { LLSD card;card["id"]=self->mPendingReference;self->select(card); }
    });
}

void Catalog::image(const std::string& path, LLIconCtrl* control)
{
    const auto cached = mImages.find(path);
    if (cached != mImages.end())
    {
        cached->second.touched=LLFrameTimer::getElapsedSeconds(); control->setImage(cached->second.texture);
        return;
    }
    const auto failed=mFailedImages.find(path);
    if(failed!=mFailedImages.end()&&LLFrameTimer::getElapsedSeconds()<failed->second)return;
    if (mPendingImages.contains(path) || mPendingImages.size() >= 4) return;
    mPendingImages[path] = true;
    const auto handle = getHandle(); const auto session = mSession; const auto token = mToken; const auto lifetime=mLifetime;
    const auto received=[handle, session, token, lifetime, path](LLSD result)
    {
        auto* self = dynamic_cast<Catalog*>(handle.get());
        if (!self || !self->current() || session != self->mSession || token != self->mToken || lifetime!=self->mLifetime) return;
        if(!self->isInVisibleChain()||self->isMinimized()) { self->mPendingImages.erase(path);return; }
        const auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
        if (result.has("error") || !main || !worker)
        {
            self->mPendingImages.erase(path); self->mFailedImages[path]=LLFrameTimer::getElapsedSeconds()+30.;
            if(path.starts_with("/v1/outfits/spin/")) { self->clear(); self->status("This turntable is unavailable. Refresh the catalog to check access again."); }
            return;
        }
        if(path.starts_with("/v1/outfits/thumbnail/")&&path.ends_with("?tier=256")&&self->mDisk["page"]["cards"].isArray()&&!self->mOffline)
        {
            constexpr std::string_view prefix="/v1/outfits/thumbnail/";
            const auto id=path.substr(prefix.size(),path.find('?')-prefix.size());
            for(const auto& card:llsd::inArray(self->mDisk["page"]["cards"]))if(card["id"].asString()==id)
            { self->mDisk["posters"][path]=result["image"];self->mCacheDirty=true;self->mCacheAt=LLFrameTimer::getElapsedSeconds()+2.;break; }
        }
        main->postTo(worker, [encoded = result["image"].asString()] { return decode(encoded); },
            [handle, session, token, lifetime, path](const LLPointer<LLImageRaw>& raw)
            {
                auto* current = dynamic_cast<Catalog*>(handle.get());
                if (!current || !current->current() || current->mSession != session || current->mToken != token || current->mLifetime!=lifetime) return;
                current->mPendingImages.erase(path);
                if(!current->isInVisibleChain()||current->isMinimized()||!gGLManager.mInited)return;
                if (raw.isNull()) { current->mFailedImages[path]=LLFrameTimer::getElapsedSeconds()+30.; return; }
                auto texture = LLViewerTextureManager::getLocalTexture(raw.get(), false);
                if(!texture)return;
                texture->setAddressMode(LLTexUnit::TAM_CLAMP); texture->setFilteringOption(LLTexUnit::TFO_BILINEAR);
                const auto bytes=static_cast<std::size_t>(raw->getWidth())*raw->getHeight()*4;
                std::size_t used=0;for(const auto& [key,entry]:current->mImages)used+=entry.bytes;
                while (!current->mImages.empty() && (current->mImages.size() >= 48 || used+bytes>64*1024*1024))
                {
                    auto oldest = std::min_element(current->mImages.begin(), current->mImages.end(), [](const auto& a, const auto& b) { return a.second.touched < b.second.touched; });
                    used-=oldest->second.bytes;
                    current->mImages.erase(oldest);
                }
                current->mImages[path] = {new LLUIImage("outfit_pixels", texture.get()), LLFrameTimer::getElapsedSeconds(), bytes};
                current->mNextImages = 0.;
            });
    };
    if(mOffline)
    {
        mPendingImages.erase(path);
        if(mDisk["posters"][path].isString()) { LLSD result;result["image"]=mDisk["posters"][path]; received(result); }
    }
    else AurexaShopAPI::request(mBase,path,mToken,LLSD(),received);
}
void Catalog::images()
{
    const auto visible = getChild<LLScrollContainer>("grid")->getVisibleContentRect();
    for (auto& tile : mTiles)
        if (tile.panel->getRect().overlaps(visible))
        {
            const auto box=tile.photo->getRect();
            const F32 physical=box.getWidth()*LLUI::getScaleFactor().mV[0];
            const int tier=mOffline?256:physical>512.f?1024:physical>256.f?512:256;
            image(tile.card["thumbnail"].asString()+"?tier="+std::to_string(tier),tile.photo);
        }
        else tile.photo->setImage(LLUIImagePtr{});
    if (mDetail.has("id"))
    {
        auto path = mDetail["thumbnail"].asString() + "?tier=512";
        if (mDetail["spin_frames"].asInteger()) path = "/v1/outfits/spin/" + mDetail["id"].asString() + "/" + std::to_string(mFrame);
        image(path, getChild<LLIconCtrl>("preview"));
    }
}
void Catalog::angle(int frame)
{
    if(!mDetail.has("id"))return;
    const int count = mDetail["spin_frames"].asInteger();
    if (count <= 0 || count > 48) return;
    mFrame = (frame % count + count) % count; mNextImages = 0.;
}
void Catalog::layout()
{
    if (!mBuilt) return;
    const int width = llmax(200, getChild<LLScrollContainer>("grid")->getRect().getWidth() - 18);
    const int columns = llclamp(width / 185, 2, 12), gap = 12;
    const int tileWidth = (width - gap * (columns - 1)) / columns;
    const int tileHeight = tileWidth * 5 / 4 + 68;
    const int rows = (static_cast<int>(mTiles.size()) + columns - 1) / columns;
    const int height = llmax(1, rows * (tileHeight + gap));
    getChild<LLPanel>("cards")->reshape(width, height);
    for (std::size_t i = 0; i < mTiles.size(); ++i)
    {
        auto& tile = mTiles[i]; const int x = static_cast<int>(i % columns) * (tileWidth + gap);
        const int y = height - static_cast<int>(i / columns) * (tileHeight + gap);
        tile.panel->setShape(LLRect(x, y, x + tileWidth, y - tileHeight));
        tile.photo->setShape(LLRect(8, tileHeight - 8, tileWidth - 8, 64));
        tile.button->setShape(LLRect(8, 59, tileWidth - 8, 31));
        tile.credit->setShape(LLRect(8, 27, tileWidth - 8, 7));
    }
}
void Catalog::reshape(S32 w, S32 h, bool parent) { LLFloater::reshape(w, h, parent); layout(); }
bool Catalog::handleKeyHere(KEY key, MASK mask)
{
    if (mask == MASK_NONE && !dynamic_cast<LLLineEditor*>(gFocusMgr.getKeyboardFocus()) && !dynamic_cast<LLTextEditor*>(gFocusMgr.getKeyboardFocus()))
    {
        if (key == KEY_LEFT) { angle(mFrame - 1); return true; }
        if (key == KEY_RIGHT) { angle(mFrame + 1); return true; }
    }
    return LLFloater::handleKeyHere(key, mask);
}
void Catalog::draw()
{
    if (!current()) { clear(); closeFloater(); return; }
    if(isMinimized()) { LLFloater::draw(); return; }
    if (!mAnonymous && mToken != AurexaShopAccount::token()) { const auto pending=mPendingReference;clear();mPendingReference=pending;setReviewer(false);mToken=AurexaShopAccount::token();authentication(mToken.empty()?Policy::SignIn::SignedOut:Policy::SignIn::Checking);browse(); }
    if(mDetail.has("id") && (localBlocked(mDetail) || LLFrameTimer::getElapsedSeconds()>=mAccessUntil))
    {
        const auto card=mDetail;
        mImages.clear();
        if(localBlocked(card))clear();
        else select(card);
    }
    poll();
    if(mCacheDirty&&LLFrameTimer::getElapsedSeconds()>=mCacheAt)saveCache();
    const auto now = LLFrameTimer::getElapsedSeconds();
    if (now >= mNextImages) { mNextImages = now + .15; images(); }
    getChild<LLButton>("previous")->setEnabled(!mBusy && !mBack.empty());
    getChild<LLButton>("next")->setEnabled(!mBusy && !mNextCursor.empty());
    LLFloater::draw();
}
}
