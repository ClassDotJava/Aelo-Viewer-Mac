// SPDX-License-Identifier: LGPL-2.1-only
#pragma once

#include "llaurexathemepalette.h"
#include "llaurexashop.h"
#include "llaurexashopaccount.h"
#include "llaurexashopapi.h"
#include "rpoutfitcatalog/llrpoutfitcatalog.h"
#include "rpoutfitcatalog/llrpoutfitcatalogpolicy.h"
#include "rpoutfitcards/llrpoutfitcapture.h"
#include "llagent.h"
#include "llavatarnamecache.h"
#include "llbase64.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llclipboard.h"
#include "llcombobox.h"
#include "llfile.h"
#include "llfloater.h"
#include "llfloaterreg.h"
#include "llframetimer.h"
#include "lliconctrl.h"
#include "llimagepng.h"
#include "llimagejpeg.h"
#include "llinventorymodel.h"
#include "llinventoryobserver.h"
#include "lllineeditor.h"
#include "llscrolllistctrl.h"
#include "llscrolllistitem.h"
#include "llsdserialize.h"
#include "lltextbox.h"
#include "lluiimage.h"
#include "llviewercontrol.h"
#include "llviewerinventory.h"
#include "llviewermenufile.h"
#include "llviewertexture.h"
#include "llweb.h"
#include "workqueue.h"

#include <map>
#include <set>
#include <sstream>

namespace AeloOutfitCard
{
inline bool validCode(std::string_view code)
{
    return code.size() == 12 && code.find_first_not_of("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") == std::string_view::npos;
}

struct Photo
{
    LLPointer<LLImageRaw> pixels;
    std::string encoded;
    std::string hosted, hostedDigest;
};

inline Photo preparePhoto(const LLPointer<LLImageRaw>& pixels)
{
    if (pixels.isNull() || pixels->isBufferInvalid()) return {};
    LLPointer<LLImagePNG> png = new LLImagePNG;
    Photo photo;
    photo.pixels = pixels;
    if (!png->encode(photo.pixels, 0.f)) return {};
    photo.encoded = LLBase64::encode(png->getData(), png->getDataSize());
    for (const S32 maxSide : {880, 660, 460})
    {
        auto resized = photo.pixels->duplicate();
        if (resized.isNull()) continue;
        const auto longSide = llmax(resized->getWidth(), resized->getHeight());
        if (longSide > maxSide && !resized->scale(
            llmax(1, resized->getWidth() * maxSide / longSide),
            llmax(1, resized->getHeight() * maxSide / longSide))) continue;
        LLPointer<LLImageRaw> rgb = resized;
        if (resized->getComponents() != 3)
        {
            rgb = new LLImageRaw(resized->getWidth(), resized->getHeight(), 3);
            if (rgb->isBufferInvalid()) continue;
            const auto components = resized->getComponents();
            if (components == 4) rgb->copy(resized.get());
            else if (components == 1 || components == 2)
            {
                const auto* source = resized->getData();
                auto* destination = rgb->getData();
                const S32 count = static_cast<S32>(resized->getWidth()) * resized->getHeight();
                for (S32 i = 0; i < count; ++i)
                    destination[3 * i] = destination[3 * i + 1] = destination[3 * i + 2] = source[components * i];
            }
            else continue;
        }
        LLPointer<LLImageJPEG> jpeg = new LLImageJPEG;
        jpeg->setEncodeQuality(84);
        if (jpeg->encode(rgb, 0.f) && jpeg->getDataSize() <= 320 * 1024)
        {
            photo.hosted = LLBase64::encode(jpeg->getData(), jpeg->getDataSize());
            photo.hostedDigest = AurexaShopAPI::sha256(photo.hosted);
            break;
        }
    }
    return photo;
}

inline Photo readPhoto(const std::string& path)
{
    llifstream file(fsyspath(path), std::ios::binary | std::ios::ate);
    const auto length = file.tellg();
    if (length < 33 || length > 16 * 1024 * 1024) return {};
    auto bytes = std::make_unique<U8[]>(static_cast<std::size_t>(length));
    file.seekg(0);
    if (!file.read(reinterpret_cast<char*>(bytes.get()), static_cast<std::streamsize>(length))) return {};
    constexpr std::array<U8, 16> header{137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82};
    if (!std::equal(header.begin(), header.end(), bytes.get())) return {};
    const auto dimension = [&bytes](int index)
    {
        return (static_cast<U32>(bytes[index]) << 24) | (static_cast<U32>(bytes[index + 1]) << 16) |
            (static_cast<U32>(bytes[index + 2]) << 8) | static_cast<U32>(bytes[index + 3]);
    };
    const auto width = dimension(16), height = dimension(20);
    if (!width || !height || width > 4096 || height > 4096 || width * height > 16u * 1024 * 1024) return {};
    LLPointer<LLImagePNG> png = new LLImagePNG;
    auto* encoded = png->allocateData(static_cast<S32>(length));
    if (!encoded) return {};
    std::copy_n(bytes.get(), static_cast<std::size_t>(length), encoded);
    LLPointer<LLImageRaw> pixels = new LLImageRaw;
    return png->decode(pixels, 0.f) ? preparePhoto(pixels) : Photo{};
}

inline std::string escape(std::string_view value)
{
    std::string result;
    for (unsigned char c : value)
    {
        switch (c)
        {
        case '&': result += "&amp;"; break;
        case '<': result += "&lt;"; break;
        case '>': result += "&gt;"; break;
        case '"': result += "&quot;"; break;
        case '\'': result += "&apos;"; break;
        default: if (c >= 32) result += static_cast<char>(c); break;
        }
    }
    return result;
}

inline bool storeLink(const std::string& url)
{
    return url.size() <= 600 && url.find_first_of("\r\n\t \\") == std::string::npos &&
        (url.starts_with("https://marketplace.secondlife.com/p/") ||
         url.starts_with("https://marketplace.secondlife.com/stores/") ||
         url.starts_with("https://maps.secondlife.com/secondlife/"));
}

struct Piece
{
    std::string name, link;
    LLUUID creator;
    bool restricted = false;
    std::string creatorName{};
    bool free = false;
};

inline std::string color(const LLColor4& value)
{
    const auto channel = [&](int i) { return ll_round(255.f * llclamp(value.mV[i], 0.f, 1.f)); };
    return llformat("#%02x%02x%02x", channel(0), channel(1), channel(2));
}

inline std::string svg(const std::string& title, const std::string& photo, const std::vector<Piece>& pieces,
    std::string_view style, bool transparent, const LLColor4& surface, const LLColor4& ink, const LLColor4& accent)
{
    const bool editorial = style == "editorial";
    const bool portrait = style == "portrait";
    const int width = editorial ? 1200 : portrait ? 860 : 1040;
    const int photoWidth = editorial ? 640 : width - 88;
    const int photoHeight = portrait ? 870 : 640;
    const int column = editorial ? 718 : 44;
    const int top = editorial ? 116 : photoHeight + 117;
    const int height = llmax(editorial ? 730 : photoHeight + 165, top + 56 + static_cast<int>(pieces.size()) * 36);
    std::string result = "<svg xmlns=\"http://www.w3.org/2000/svg\" xmlns:xlink=\"http://www.w3.org/1999/xlink\" "
        "width=\"" + std::to_string(width) + "\" height=\"" + std::to_string(height) + "\" role=\"img\"><title>" + escape(title) + "</title>";
    if (!transparent) result += "<rect width=\"100%\" height=\"100%\" rx=\"22\" fill=\"" + color(surface) + "\"/>";
    result += "<image x=\"44\" y=\"44\" width=\"" + std::to_string(photoWidth) + "\" height=\"" + std::to_string(photoHeight) +
        "\" preserveAspectRatio=\"xMidYMid meet\" xlink:href=\"data:image/png;base64," + photo + "\"/>";
    result += "<g font-family=\"system-ui,sans-serif\" fill=\"" + color(ink) + "\">";
    const auto label = [&](const std::string& text, int y, int size, const std::string& prefix)
    {
        result += "<text x=\"" + std::to_string(column) + "\" y=\"" + std::to_string(y) +
            "\" font-size=\"" + std::to_string(size) + "\" " + prefix + ">" + escape(text) + "</text>";
    };
    label(utf8str_truncate(title, editorial ? 32 : 64), top, editorial ? 29 : 34, "font-weight=\"600\"");
    int y = top + 40;
    for (const auto& piece : pieces)
    {
        if (!piece.link.empty()) result += "<a xlink:href=\"" + escape(piece.link) + "\">";
        const auto name = piece.creatorName.empty() ? piece.name : piece.name + " · " + piece.creatorName;
        label(utf8str_truncate(name, editorial ? 44 : 84), y, 19,
            piece.link.empty() ? "" : "fill=\"" + color(accent) + "\" text-decoration=\"underline\"");
        if (!piece.link.empty()) result += "</a>";
        y += 36;
    }
    return result + "</g></svg>\n";
}

class Floater final : public LLFloater
{
public:
    explicit Floater(const LLSD& key): LLFloater(key) {}
    bool postBuild() override
    {
        const auto bind = [this](const char* name, auto callback)
        { getChild<LLButton>(name)->setClickedCallback([callback](LLUICtrl*, const LLSD&){ callback(); }); };
        bind("outfit_photo", [this] { choosePhoto(); });
        bind("outfit_load", [this] { requestOutfit(); });
        bind("outfit_metadata", [this] { auto* panel=getChild<LLPanel>("metadata_panel");panel->setVisible(true);sendChildToFront(panel); });
        bind("metadata_done", [this] { getChild<LLPanel>("metadata_panel")->setVisible(false); });
        getChild<LLComboBox>("metadata_maturity")->setCommitCallback([this](LLUICtrl*,const LLSD&)
        {
            if(getChild<LLComboBox>("metadata_maturity")->getValue().asString()!="general")
            {
                getChild<LLComboBox>("outfit_audience")->setValue(LLSD("private"));
                getChild<LLCheckBoxCtrl>("outfit_listed")->setValue(false);
                status("This rating stays private until account maturity grants are supported.");
            }
            updateShare();
        });
        bind("outfit_save", [this] { save(); });
        bind("outfit_select_all", [this] { setAllIncluded(true); });
        bind("outfit_clear_all", [this] { setAllIncluded(false); });
        bind("outfit_store", [this] { linkPiece(); });
        bind("outfit_clear_store", [this]
        {
            if (auto* piece = selected())
            {
                piece->link.clear();
                piece->free = false;
            }
            getChild<LLLineEditor>("outfit_url")->clear();
            getChild<LLCheckBoxCtrl>("outfit_free")->setValue(false);
            getChild<LLCheckBoxCtrl>("outfit_free")->setEnabled(false);
            refreshCaption();
            status("Selected piece will be listed without a store link.");
        });
        bind("outfit_photo_studio", []{ LLFloaterReg::showInstance("aelo_photo_studio"); });
        bind("outfit_capture", [this]
        {
            const auto handle = getHandle(); const auto session = mSession;
            RPOutfitCards::openCapture(mFolder, [handle, session](const LLSD& spin, const LLPointer<LLImageRaw>& raw)
            {
                auto* self = dynamic_cast<Floater*>(handle.get());
                if (!self || self->mSession != session || session != gAgent.getSessionID()) return;
                const auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
                if (!main || !worker) return;
                const auto ticket = ++self->mPhotoTicket;
                main->postTo(worker, [raw] { return preparePhoto(raw); }, [handle, session, ticket, spin](const Photo& photo)
                {
                    auto* current = dynamic_cast<Floater*>(handle.get());
                    if (!current || current->mSession != session || session != gAgent.getSessionID() || current->mPhotoTicket != ticket || photo.encoded.empty()) return;
                    current->showPhoto(photo); current->mSpin = spin;
                    current->status("24-angle turntable attached. Review your pieces and upload consent before publishing.");
                });
            });
        });
        getChild<LLButton>("outfit_capture")->setVisible(gSavedSettings.getBOOL("AeloOutfitSpinCards"));
        bind("outfit_publish", [this] { publish(); });
        bind("outfit_copy_link", [this]
        {
            if (mHostedLink.empty()) return;
            const auto text = utf8str_to_wstring(mHostedLink);
            LLClipboard::instance().copyToClipboard(text, 0, static_cast<S32>(text.size()));
            status("Outfit link copied. Access follows this card's sharing setting.");
        });
        bind("outfit_catalog", [this]
        {
            RPOutfitCatalog::openMyUploads(mHostedCode);
        });
        bind("outfit_copy_code", [this]
        {
            if (!validCode(mHostedCode)) return;
            const auto code = utf8str_to_wstring(mHostedCode);
            LLClipboard::instance().copyToClipboard(code, 0, static_cast<S32>(code.size()));
            status("Outfit code copied.");
        });
        getChild<LLCheckBoxCtrl>("outfit_free")->setCommitCallback([this](LLUICtrl*, const LLSD& value)
        {
            if (auto* piece = selected(); piece && piece->link.starts_with("https://marketplace.secondlife.com/p/"))
                piece->free = value.asBoolean();
        });
        getChild<LLComboBox>("outfit_audience")->setCommitCallback([this](LLUICtrl*, const LLSD&) { updateShare(); });
        getChild<LLCheckBoxCtrl>("outfit_consent")->setCommitCallback([this](LLUICtrl*, const LLSD&) { updateShare(); });
        getChild<LLCheckBoxCtrl>("outfit_listed")->setCommitCallback([this](LLUICtrl*, const LLSD&) { updateShare(); });
        getChild<LLComboBox>("outfit_style")->setCommitCallback([this](LLUICtrl*, const LLSD&) { refreshCaption(); });
        getChild<LLCheckBoxCtrl>("outfit_transparent")->setCommitCallback([this](LLUICtrl*, const LLSD& value)
        {
            getChild<LLPanel>("outfit_preview_card")->setBackgroundVisible(!value.asBoolean());
        });
        getChild<LLLineEditor>("outfit_title")->setKeystrokeCallback([this](LLLineEditor*, void*) { refreshCaption(); }, nullptr);
        auto* rows = getChild<LLScrollListCtrl>("outfit_rows");
        rows->setCommitOnSelectionChange(true);
        rows->setCommitCallback([this](LLUICtrl*, const LLSD&)
        {
            const auto* piece = selected();
            auto* url = getChild<LLLineEditor>("outfit_url");
            const bool canLink = piece != nullptr;
            if (mSelected != selectedID())
            {
                mSelected = selectedID();
                url->setText(canLink ? piece->link : "");
            }
            url->setEnabled(canLink);
            getChild<LLButton>("outfit_store")->setEnabled(canLink);
            getChild<LLButton>("outfit_clear_store")->setEnabled(canLink);
            auto* free = getChild<LLCheckBoxCtrl>("outfit_free");
            free->setEnabled(piece && piece->link.starts_with("https://marketplace.secondlife.com/p/"));
            free->setValue(piece && piece->free);
            refreshCaption();
        });
        getChild<LLComboBox>("outfit_style")->setValue("lookbook");
        getChild<LLComboBox>("outfit_audience")->setValue("private");
        getChild<LLComboBox>("outfit_section")->setValue("other");
        getChild<LLComboBox>("outfit_expiry")->setValue("7");
        return true;
    }

    void onOpen(const LLSD& key) override
    {
        LLFloater::onOpen(key);
        if (mFolder == key.asUUID() && mSession == gAgent.getSessionID() && mFolder.notNull())
        {
            requestOutfit();
            return;
        }
        mFolder = key.asUUID();
        mAccount = gAgent.getID();
        mSession = gAgent.getSessionID();
        ++mPhotoTicket;
        mPhoto.clear();
        mSpin = LLSD();
        mHostedPhoto.clear();
        mHostedDigest.clear();
        mHostedLink.clear();
        mHostedCode.clear();
        ++mPublishTicket;
        mPublishing = false;
        mGalleryTexture = nullptr;
        mPhotoWidth = mPhotoHeight = 0;
        mTriedSavedPhoto = false;
        mFolderRequested = false;
        getChild<LLScrollListCtrl>("outfit_rows")->deleteAllItems();
        getChild<LLLineEditor>("outfit_title")->clear();
        getChild<LLLineEditor>("outfit_url")->clear();
        mPieces.clear();
        mIncludeNew = false;
        for(const auto* field:{"metadata_body_fit","metadata_occasion","metadata_season","metadata_tags"})getChild<LLLineEditor>(field)->clear();
        getChild<LLComboBox>("metadata_presentation")->setCurrentByIndex(0);
        getChild<LLComboBox>("metadata_maturity")->setCurrentByIndex(0);
        getChild<LLPanel>("metadata_panel")->setVisible(false);
        mSelected.setNull();
        getChild<LLCheckBoxCtrl>("outfit_consent")->setValue(false);
        getChild<LLCheckBoxCtrl>("outfit_listed")->setValue(false);
        updateShare();
        getChild<LLIconCtrl>("outfit_preview")->setImage({});
        getChild<LLTextBox>("outfit_photo_empty")->setVisible(true);
        getChild<LLButton>("outfit_save")->setEnabled(false);
        refreshCaption();
        requestOutfit();
    }

    void draw() override
    {
        const auto now = LLFrameTimer::getElapsedSeconds();
        if (mLoading && now >= mNextPoll && mSession == gAgent.getSessionID()) loadPieces();
        if (mGalleryTexture.notNull() && now >= mNextPhotoPoll)
        {
            mNextPhotoPoll = now + 0.25;
            updateSavedPhoto();
        }
        LLFloater::draw();
    }

    void onClose(bool quitting) override
    {
        ++mPhotoTicket; ++mPublishTicket; mPublishing=false; mGalleryTexture=nullptr;
        LLFloater::onClose(quitting);
    }

private:
    void status(const std::string& value) { getChild<LLTextBox>("outfit_status")->setText(value); }

    void updateShare()
    {
        const bool general=getChild<LLComboBox>("metadata_maturity")->getValue().asString()=="general";
        getChild<LLComboBox>("outfit_audience")->setEnabled(general&&!mPublishing);
        auto* listing = getChild<LLCheckBoxCtrl>("outfit_listed");
        const bool publicLink = getChild<LLComboBox>("outfit_audience")->getValue().asString() == "public";
        listing->setEnabled(publicLink && !mPublishing);
        if (!publicLink) listing->setValue(false);
        const bool catalog=publicLink&&listing->getValue().asBoolean();
        const bool privateCard=getChild<LLComboBox>("outfit_audience")->getValue().asString()=="private";
        getChild<LLButton>("outfit_publish")->setLabel(std::string(catalog?"Submit to catalog":privateCard?"Upload privately":"Create shared link"));
        getChild<LLTextBox>("outfit_share_hint")->setText(std::string(catalog?"Public catalog · Appears after review. Find it immediately under My uploads.":privateCard?"Private · Only you. Find uploaded cards under My uploads.":"Shared link · Awaiting review after upload. Not listed in the public catalog."));
        getChild<LLButton>("outfit_publish")->setEnabled(!mHostedPhoto.empty() && !mPublishing &&
            getChild<LLCheckBoxCtrl>("outfit_consent")->getValue().asBoolean());
        getChild<LLButton>("outfit_copy_link")->setEnabled(!mHostedLink.empty());
        getChild<LLButton>("outfit_copy_code")->setEnabled(validCode(mHostedCode));
    }

    void requestOutfit()
    {
        mRequestedItems.clear();
        mFolderRequested = false;
        mLoadUntil = LLFrameTimer::getElapsedSeconds() + 20.0;
        mLoading = true;
        loadPieces();
    }

    LLUUID selectedID() const
    {
        const auto* row = getChild<LLScrollListCtrl>("outfit_rows")->getFirstSelected();
        return row ? row->getUUID() : LLUUID::null;
    }

    void setAllIncluded(bool included)
    {
        mIncludeNew = included;
        for (auto* row : getChild<LLScrollListCtrl>("outfit_rows")->getAllData())
            row->getColumn(0)->setValue(LLSD(included));
        refreshCaption();
    }

    void refreshCaption()
    {
        const auto style = getChild<LLComboBox>("outfit_style")->getValue().asString();
        if (mPreviewStyle != style)
        {
            mPreviewStyle = style;
            const bool editorial = style == "editorial", portrait = style == "portrait";
            auto* holder = getChild<LLPanel>("outfit_photo_holder");
            const auto place = [](LLView* element, S32 x, S32 top, S32 w, S32 h)
            {
                element->setShape(LLRect(x, 501-top, x+w, 501-top-h));
            };
            place(holder, portrait ? 30 : 10, editorial ? 46 : 10, editorial ? 162 : portrait ? 262 : 302,
                editorial ? 400 : 378);
            place(getChild<LLTextBox>("outfit_preview_title"), editorial ? 183 : 14,
                editorial ? 180 : 405, editorial ? 125 : 294, 26);
            place(getChild<LLTextBox>("outfit_preview_pieces"), editorial ? 183 : 14,
                editorial ? 215 : 439, editorial ? 125 : 294, editorial ? 138 : 47);
            const auto rect = holder->getLocalRect();
            getChild<LLTextBox>("outfit_photo_empty")->setShape(LLRect(12, rect.getHeight()/2+45,
                rect.getWidth()-12, rect.getHeight()/2-45));
            fitPhoto();
        }
        const auto title = getChild<LLLineEditor>("outfit_title")->getText();
        getChild<LLTextBox>("outfit_preview_title")->setText(title.empty() ? "Outfit preview" : title);
        std::string caption;
        std::size_t included = 0;
        for (const auto* row : getChild<LLScrollListCtrl>("outfit_rows")->getAllData())
        {
            const auto found = mPieces.find(row->getUUID());
            if (!row->getColumn(0)->getValue().asBoolean() || found == mPieces.end()) continue;
            ++included;
            if (!caption.empty()) caption += " · ";
            caption += found->second.name;
            if (!found->second.link.empty()) caption += " · Store link";
        }
        getChild<LLTextBox>("outfit_preview_pieces")->setText(caption.empty() ? "Select pieces to add them to your card." : caption);
        getChild<LLTextBox>("outfit_selection_count")->setText(llformat("%zu of %zu selected", included, mPieces.size()));
    }

    void loadPieces()
    {
        const auto now = LLFrameTimer::getElapsedSeconds();
        mNextPoll = now + 0.35;
        auto* category = gInventory.getCategory(mFolder);
        if (mAccount != gAgent.getID() || mFolder.isNull() ||
            (category && (category->getOwnerID() != mAccount || category->getPreferredType() != LLFolderType::FT_OUTFIT)))
        {
            mLoading = false;
            status("Open Outfit Card from one of your saved outfits.");
            return;
        }
        if (!category)
        {
            mLoading = now < mLoadUntil;
            status(mLoading ? "Waiting for the saved outfit folder…" : "The saved outfit folder is unavailable. Try Refresh.");
            return;
        }
        auto* title = getChild<LLLineEditor>("outfit_title");
        if (title->getText().empty()) title->setText(category->getName());
        auto* rows = getChild<LLScrollListCtrl>("outfit_rows");
        const bool complete = gInventory.isCategoryComplete(mFolder);
        if (!complete && !mFolderRequested) mFolderRequested = category->fetch();
        LLInventoryModel::cat_array_t* folders = nullptr;
        LLInventoryModel::item_array_t* items = nullptr;
        gInventory.getDirectDescendentsOf(mFolder, folders, items);
        bool missing = !complete;
        uuid_vec_t fetch;
        std::set<LLUUID> current;
        LLUUID photo = category->getThumbnailUUID();
        if (items)
            for (const auto& link : *items)
            {
                if (!link) continue;
                const auto* item = gInventory.getItem(link->getLinkedUUID());
                if (!item || !item->isFinished())
                {
                    missing = true;
                    if (mRequestedItems.insert(link->getLinkedUUID()).second) fetch.push_back(link->getLinkedUUID());
                    continue;
                }
                const auto type = item->getType();
                if (type == LLAssetType::AT_TEXTURE && photo.isNull()) photo = item->getAssetUUID();
                if (type != LLAssetType::AT_CLOTHING && type != LLAssetType::AT_OBJECT && type != LLAssetType::AT_BODYPART) continue;
                current.insert(item->getUUID());
                if (mPieces.contains(item->getUUID()) || mPieces.size() >= 100) continue;
                const auto& perm = item->getPermissions();
                mPieces.emplace(item->getUUID(), Piece{item->getName(), {}, item->getCreatorUUID(),
                    !perm.allowCopyBy(mAccount) || !perm.allowModifyBy(mAccount)});
                if(item->getCreatorUUID().notNull())
                {
                    const auto handle=getHandle();const auto session=mSession;const auto itemID=item->getUUID();
                    LLAvatarNameCache::get(item->getCreatorUUID(),[handle,session,itemID](const LLUUID&,const LLAvatarName& name)
                    {
                        auto* self=dynamic_cast<Floater*>(handle.get());
                        if(!self||self->mSession!=session||session!=gAgent.getSessionID())return;
                        if(auto found=self->mPieces.find(itemID);found!=self->mPieces.end())found->second.creatorName=name.getDisplayName();
                    });
                }
                LLSD row;
                row["value"] = item->getUUID();
                row["columns"][0]["column"] = "include";
                row["columns"][0]["type"] = "checkbox";
                row["columns"][0]["value"] = mIncludeNew;
                row["columns"][1]["column"] = "name";
                row["columns"][1]["value"] = item->getName();
                rows->addElement(row);
            }
        if (!missing)
            for (auto entry = mPieces.begin(); entry != mPieces.end();)
            {
                if (current.contains(entry->first)) { ++entry; continue; }
                const auto index = rows->getItemIndex(entry->first);
                if (index >= 0) rows->deleteSingleItem(index);
                entry = mPieces.erase(entry);
            }
        if (!fetch.empty()) LLInventoryFetchItemsObserver(fetch).startFetch();
        if (photo.notNull() && mPhoto.empty() && !mTriedSavedPhoto)
        {
            mTriedSavedPhoto = true;
            mGalleryTexture = LLViewerTextureManager::getFetchedTexture(photo);
            if (mGalleryTexture.notNull())
            {
                mGalleryTexture->forceToSaveRawImage(1, 35.f);
                mGalleryTexture->addTextureStats(262144.f);
                mSavedPhotoUntil = now + 25.0;
            }
        }
        mLoading = missing && now < mLoadUntil;
        getChild<LLTextBox>("outfit_load_status")->setText(mLoading ? "Loading saved pieces…" :
            missing ? "Some pieces are unavailable. Use Refresh to retry." :
            mPieces.empty() ? "This outfit has no saved wearable pieces." : llformat("%zu outfit pieces", mPieces.size()));
        refreshCaption();
    }

    Piece* selected()
    {
        const auto* selected = getChild<LLScrollListCtrl>("outfit_rows")->getFirstSelected();
        if (!selected) return nullptr;
        const auto piece = mPieces.find(selected->getUUID());
        return piece == mPieces.end() ? nullptr : &piece->second;
    }

    void linkPiece()
    {
        auto* piece = selected();
        if (!piece) { status("Select the piece to link first."); return; }
        auto url = getChild<LLLineEditor>("outfit_url")->getText();
        LLStringUtil::trim(url);
        if (!storeLink(url)) { status("Use a confirmed Marketplace or Second Life Maps HTTPS link."); return; }
        piece->link = std::move(url);
        piece->free = false;
        auto* free = getChild<LLCheckBoxCtrl>("outfit_free");
        free->setValue(false);
        free->setEnabled(piece->link.starts_with("https://marketplace.secondlife.com/p/"));
        refreshCaption();
        status("Store link saved for the selected piece.");
    }

    void showPhoto(const Photo& photo)
    {
        mSpin = LLSD();
        auto texture = LLViewerTextureManager::getLocalTexture(photo.pixels.get(), false);
        if (!texture) { status("Choose a smaller image for the card."); return; }
        mPhoto = photo.encoded;
        mHostedPhoto = photo.hosted;
        mHostedDigest = photo.hostedDigest;
        getChild<LLCheckBoxCtrl>("outfit_consent")->setValue(false);
        auto* preview = getChild<LLIconCtrl>("outfit_preview");
        mPhotoWidth = photo.pixels->getWidth();
        mPhotoHeight = photo.pixels->getHeight();
        fitPhoto();
        preview->setImage(new LLUIImage("aelo-outfit-photo", texture.get()));
        getChild<LLTextBox>("outfit_photo_empty")->setVisible(false);
        getChild<LLButton>("outfit_save")->setEnabled(true);
        updateShare();
        status("Photo ready. Choose the pieces to include.");
    }

    void fitPhoto()
    {
        if (mPhotoWidth <= 0 || mPhotoHeight <= 0) return;
        const auto rect = getChild<LLPanel>("outfit_photo_holder")->getLocalRect();
        const auto scale = std::min(static_cast<float>(rect.getWidth()) / mPhotoWidth,
            static_cast<float>(rect.getHeight()) / mPhotoHeight);
        const S32 w = ll_round(mPhotoWidth * scale), h = ll_round(mPhotoHeight * scale);
        const S32 x = (rect.getWidth() - w) / 2, y = (rect.getHeight() - h) / 2;
        getChild<LLIconCtrl>("outfit_preview")->setShape(LLRect(x, y + h, x + w, y));
    }

    void updateSavedPhoto()
    {
        if (mSession != gAgent.getSessionID() || mGalleryTexture->isMissingAsset() ||
            LLFrameTimer::getElapsedSeconds() >= mSavedPhotoUntil)
        {
            mGalleryTexture = nullptr;
            return;
        }
        auto* raw = mGalleryTexture->getSavedRawImage();
        if (!raw || raw->isBufferInvalid()) return;
        const auto main = LL::WorkQueue::getInstance("mainloop");
        const auto worker = LL::WorkQueue::getInstance("General");
        if (!main || !worker) return;
        const auto handle = getHandle();
        const auto ticket = ++mPhotoTicket;
        auto copy = raw->duplicate();
        mGalleryTexture = nullptr;
        main->postTo(worker, [copy] { return preparePhoto(copy); }, [handle, ticket](const Photo& photo)
        {
            auto* owner = dynamic_cast<Floater*>(handle.get());
            if (!owner || ticket != owner->mPhotoTicket || owner->mSession != gAgent.getSessionID() || photo.encoded.empty()) return;
            owner->showPhoto(photo);
        });
    }

    void choosePhoto()
    {
        const auto handle = getHandle();
        LLFilePickerReplyThread::startPicker([handle](const std::vector<std::string>& paths, auto, auto)
        {
            auto* owner = dynamic_cast<Floater*>(handle.get());
            if (!owner || paths.empty() || owner->mAccount != gAgent.getID()) return;
            const auto main = LL::WorkQueue::getInstance("mainloop");
            const auto worker = LL::WorkQueue::getInstance("General");
            if (!main || !worker) return;
            const auto ticket = ++owner->mPhotoTicket;
            owner->mGalleryTexture = nullptr;
            owner->mTriedSavedPhoto = true;
            owner->status("Opening local photo…");
            main->postTo(worker, [path = paths.front()] { return readPhoto(path); }, [handle, ticket](const Photo& photo)
            {
                auto* floater = dynamic_cast<Floater*>(handle.get());
                if (!floater || ticket != floater->mPhotoTicket || floater->mAccount != gAgent.getID()) return;
                if (photo.pixels.isNull() || photo.encoded.empty()) { floater->status("Choose a readable PNG up to 4096 pixels per side and 16 MB."); return; }
                floater->showPhoto(photo);
            });
        }, LLFilePicker::FFLOAD_IMAGE, false);
    }

    bool selectedPieces(std::vector<Piece>& included)
    {
        for (const auto* row : getChild<LLScrollListCtrl>("outfit_rows")->getAllData())
        {
            if (!row->getColumn(0)->getValue().asBoolean()) continue;
            const auto piece = mPieces.find(row->getUUID());
            if (piece == mPieces.end()) continue;
            if (included.size() >= 100) { status("An outfit card can show up to 100 pieces."); return false; }
            auto entry = piece->second;
            LLAvatarName creator;
            if (LLAvatarNameCache::get(entry.creator, &creator)) entry.creatorName = creator.getDisplayName();
            included.push_back(std::move(entry));
        }
        return true;
    }

    void publish()
    {
        if (mPublishing || mHostedPhoto.empty() || mAccount != gAgent.getID()) return;
        const auto token = AurexaShopAccount::token();
        const auto base = AurexaShopAPI::endpoint();
        if (token.empty() || base.empty())
        {
            status("Sign in to the catalog to publish your outfit card, then return here and choose Publish.");
            RPOutfitCatalog::openSignIn();
            return;
        }
        if (!getChild<LLCheckBoxCtrl>("outfit_consent")->getValue().asBoolean())
        {
            status("Confirm the upload before creating a link.");
            return;
        }
        auto title = getChild<LLLineEditor>("outfit_title")->getText();
        LLStringUtil::trim(title);
        if (title.empty()) { status("Enter an outfit name first."); return; }
        std::vector<Piece> included;
        if (!selectedPieces(included)) return;
        LLSD body;
        body["title"] = title;
        body["layout"] = getChild<LLComboBox>("outfit_style")->getValue();
        body["style"] = getChild<LLComboBox>("outfit_section")->getValue();
        body["audience"] = getChild<LLComboBox>("outfit_audience")->getValue();
        body["days"] = getChild<LLComboBox>("outfit_expiry")->getValue().asInteger();
        body["listed"] = body["audience"].asString() == "public" && getChild<LLCheckBoxCtrl>("outfit_listed")->getValue().asBoolean();
        body["consent"] = true;
        LLAvatarName publisher;
        if (LLAvatarNameCache::get(gAgent.getID(), &publisher)) body["publisher"] = publisher.getDisplayName();
        body["maturity"] = getChild<LLComboBox>("metadata_maturity")->getValue();
        if(body["maturity"].asString()!="general") { body["audience"]="private";body["listed"]=false; }
        body["body_fit"]=getChild<LLLineEditor>("metadata_body_fit")->getText();
        body["presentation"]=getChild<LLComboBox>("metadata_presentation")->getValue();
        body["occasion"]=getChild<LLLineEditor>("metadata_occasion")->getText();
        body["season"]=getChild<LLLineEditor>("metadata_season")->getText();
        body["tags"]=LLSD::emptyArray();
        std::istringstream tags(getChild<LLLineEditor>("metadata_tags")->getText());
        std::string tag;
        while(std::getline(tags,tag,',')&&body["tags"].size()<16)
        { LLStringUtil::trim(tag);if(!tag.empty())body["tags"].append(utf8str_truncate(tag,32)); }
        if (mSpin.isMap()) body["spin"] = mSpin;
        body["pieces"] = LLSD::emptyArray();
        for (const auto& piece : included)
        {
            LLSD row;
            row["name"] = utf8str_truncate(piece.name, 160);
            row["creator"] = utf8str_truncate(piece.creatorName, 80);
            row["url"] = piece.link;
            row["free"] = piece.free;
            body["pieces"].append(row);
        }
        std::ostringstream fingerprint;
        LLSDSerialize::toNotation(body, fingerprint);
        body["request"] = AurexaShopAPI::sha256(mHostedDigest + fingerprint.str()).substr(0, 32);
        body["photo"] = mHostedPhoto;
        const auto handle = getHandle();
        const auto ticket = ++mPublishTicket;
        const auto session = gAgent.getSessionID();
        mPublishing = true;
        updateShare();
        status("Creating your outfit link…");
        AurexaShopAPI::request(base, "/v1/outfits/publish", token, body, [handle, ticket, session](const LLSD& result)
        {
            auto* self = dynamic_cast<Floater*>(handle.get());
            if (!self || ticket != self->mPublishTicket || session != gAgent.getSessionID()) return;
            self->mPublishing = false;
            const auto code = result["card"]["code"].asString();
            if (validCode(code))
            {
                self->mHostedCode = code;
                self->mHostedLink = RPOutfitCatalog::Policy::viewerLink(code);
                self->getChild<LLCheckBoxCtrl>("outfit_consent")->setValue(false);
                const auto& card=result["card"];
                const auto visibility=RPOutfitCatalog::Policy::visibility(card["audience"].asString(),card["review"].asString(),card["listed"].asBoolean());
                self->status("Upload succeeded · Code "+code+" · "+visibility+". Choose My uploads to view it.");
            }
            else
            {
                const auto error = result["error"].asString();
                const auto http = result["http_status"].asInteger();
                if (http == 413) self->status("The catalog server rejected the photo upload. Try again after the service is updated.");
                else if (http == 404) self->status("Hosted cards are unavailable on this account server. You can still save the image locally.");
                else self->status(error.empty() ? "Couldn't publish the card. Save the image locally or try again." : error);
            }
            self->updateShare();
        });
    }

    void save()
    {
        if (mPhoto.empty() || mAccount != gAgent.getID()) return;
        auto title = getChild<LLLineEditor>("outfit_title")->getText();
        LLStringUtil::trim(title);
        if (title.empty()) { status("Enter an outfit name first."); return; }
        std::vector<Piece> included;
        if (!selectedPieces(included)) return;
        const auto palette = AurexaThemePalette::current();
        const bool transparent = getChild<LLUICtrl>("outfit_transparent")->getValue().asBoolean();
        const auto style = getChild<LLComboBox>("outfit_style")->getValue().asString();
        const auto handle = getHandle();
        LLFilePickerReplyThread::startPicker([handle, included, title, photo = mPhoto, palette, transparent, style]
            (const std::vector<std::string>& paths, auto, auto)
        {
            if (paths.empty()) return;
            const auto main = LL::WorkQueue::getInstance("mainloop");
            const auto worker = LL::WorkQueue::getInstance("General");
            if (!main || !worker) return;
            main->postTo(worker, [path = paths.front(), included, title, photo, palette, transparent, style]
            {
                auto file = fsyspath(path);
                if (file.extension() != ".svg") file += ".svg";
                const auto contents = svg(title, photo, included, style, transparent, palette.surface, palette.text, palette.accent);
                llofstream output(file, std::ios::binary);
                output.write(contents.data(), static_cast<std::streamsize>(contents.size()));
                output.close();
                return static_cast<bool>(output);
            }, [handle](bool ok)
            {
                if (auto* floater = dynamic_cast<Floater*>(handle.get())) floater->status(ok ? "Outfit image saved locally." : "Could not write the outfit image.");
            });
        }, LLFilePicker::FFSAVE_ALL, "aelo-outfit.svg");
    }

    LLUUID mAccount, mSession, mFolder, mSelected;
    LLSD mSpin;
    U64 mPhotoTicket = 0, mPublishTicket = 0;
    bool mPublishing = false, mLoading = false, mTriedSavedPhoto = false, mFolderRequested = false;
    bool mIncludeNew = false;
    F64 mLoadUntil = 0., mNextPoll = 0., mNextPhotoPoll = 0., mSavedPhotoUntil = 0.;
    S32 mPhotoWidth = 0, mPhotoHeight = 0;
    LLPointer<LLViewerFetchedTexture> mGalleryTexture;
    std::set<LLUUID> mRequestedItems;
    std::string mPhoto, mHostedPhoto, mHostedDigest, mHostedLink, mHostedCode, mPreviewStyle;
    std::map<LLUUID, Piece> mPieces;
};
}
