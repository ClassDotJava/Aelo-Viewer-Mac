/** Aelo decorations. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llfloater.h"
#include "llaurexatextfx.h"
#include "lluuid.h"
#include "lluiimage.h"
#include "v4color.h"
#include <set>
#include <vector>
class LLVector3;
namespace AurexaShop {
std::string roleLabel(const LLUUID& avatar);
LLSD roleStyle(const LLUUID& avatar);
std::string musicLabel(const LLUUID& avatar);
void drawMusicIcon(const LLVector3& origin,const LLVector3& xAxis,const LLVector3& yAxis,F32 x,F32 y,F32 alpha);
void updateExperience();
void syncThemes();
bool ownsTheme(const std::string& style);
std::string themeStatus();
void applyTheme(const std::string& style);
void acceptThemeAccount(const LLSD& account);
LLUIImagePtr chatImage();
LLColor4 chatInk();
void drawChatBubble(const LLRect& rect,F32 age,bool own,F32 alpha=1.f);
bool chatStyled();
LLColor4 chatSurface(bool mine=false);
LLColor4 chatText(bool mine,F32 age);
AurexaTextFX::Settings chatGlyphEffect(const LLUUID& sender,bool dark);
F32 chatTextShift(bool mine,F32 age);
F32 chatArrival(F32 elapsed);
F32 chatFade(F32 elapsed);
void notifyChat();
void nameEffect(const LLUUID& avatar,LLColor4& color,bool light=false);
bool nameTagsEnabled();
bool nameTagPortraitEnabled();
bool drawNameTag(const LLUUID& avatar,const LLVector3& origin,const LLVector3& xAxis,const LLVector3& yAxis,const LLRect& rect,F32 alpha);
void drawCardBackground(const LLUUID& avatar, LLView* panel);
void drawCardFrame(const LLUUID& avatar, LLView* panel);
void drawProfile(const LLUUID& avatar, LLView* panel, LLView* banner, LLView* picture);
}
class LLFloaterAurexaShop final : public LLFloater {
public:
 explicit LLFloaterAurexaShop(const LLSD& key):LLFloater(key){}
 bool postBuild() override;
 void onOpen(const LLSD& key) override;
 void draw() override;
 void connectCode(const std::string& code);
private:
 void request(const std::string& path, const LLSD& data=LLSD(),bool quiet=false);
 void result(const std::string& path,const LLSD& data,bool quiet=false);
 void refreshList();
 void status(const std::string& text);
 LLSD selected() const;
 bool owns(const std::string& id) const;
 LLSD mCatalog,mAccount;
 std::vector<LLSD> mVisible;
 std::set<std::string> mFavorites;
 std::string mGiftStatus;
 std::string mSelected,mPendingCode,mTab="featured";
 int mPage=0,mLastFrame=-1;
 F64 mPreviewBirth=-100.;
 std::string mPreviewStyle;
 F64 mNextRefresh=0;
 LLUUID mOwner,mAgent;
 std::string mToken,mEndpoint;
 bool mBusy=false, mPayDialog=false;
 std::set<std::string> mPaymentSent;
};
