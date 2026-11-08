/** Origin-bound Watch bridge and window modes. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "rpwatchtogether.h"
#include "llagent.h"
#include "llfloater.h"
#include "llmediactrl.h"
#include "llpluginclassmedia.h"
#include "llviewercontrol.h"
#include "lluicolortable.h"
#include "llsdjson.h"
#include "lluri.h"
#include "llbase64.h"
#include "llfloateravatarpicker.h"
#include "llvoiceclient.h"
#include "llspeakers.h"
#include "llcommandhandler.h"
#include <set>
#include <sstream>

namespace
{
// Dispatching this SLAPP has no effect. Only the observer of the actual Watch
// browser may act, after checking its origin, document nonce and feature flags.
class WatchBridgeMarker final : public LLCommandHandler
{
public:
    WatchBridgeMarker() : LLCommandHandler("aelo_watch_bridge", UNTRUSTED_ALLOW) {}
    bool handle(const LLSD&, const LLSD&, const std::string&, LLMediaCtrl*) override { return true; }
} gWatchBridgeMarker;
}

RPWatchTogether::RPWatchTogether(LLFloater* owner, LLMediaCtrl* browser)
    : mOwner(owner), mBrowser(browser)
{
    mBrowser->addObserver(this);
}
RPWatchTogether::~RPWatchTogether() { *mAlive = false; close(); mBrowser->remObserver(this); }
void RPWatchTogether::invalidate()
{
    ++mGeneration; mReady = false; mNonce.setNull(); mNames.cancel(); mTheme.clear(); mObserved.clear();
}
void RPWatchTogether::open(const std::string& origin)
{
    invalidate(); mOrigin = origin; mAgent = gAgentID;
}
void RPWatchTogether::close()
{
    mode("Floating"); invalidate(); mOrigin.clear(); mAgent.setNull();
}
bool RPWatchTogether::allowed() const
{
    if (!gSavedSettings.getBOOL("RPWatchTogetherV2Enabled") || mAgent.isNull() || mAgent != gAgentID || mOrigin.empty()) return false;
    const auto url = mBrowser->getCurrentNavUrl();
    const auto base = mOrigin + "/";
    return url == base || (url.size() > base.size() && url.compare(0, base.size(), base) == 0 && url[base.size()] == '#');
}
void RPWatchTogether::send(const std::string& method, const LLSD& value)
{
    if (!mReady || !allowed()) return;
    const auto json = boost::json::serialize(LlsdToJson(value));
    const auto encoded = LLBase64::encode(reinterpret_cast<const U8*>(json.data()), json.size());
    // Only fixed method names and base64 are executable. Names remain JSON data.
    mBrowser->executeJavaScript("window.RPWatchNative&&window.RPWatchNative." + method +
        "(JSON.parse(new TextDecoder().decode(Uint8Array.from(atob('" + encoded + "'),c=>c.charCodeAt(0)))));");
}
LLSD RPWatchTogether::theme() const
{
    LLSD value;
    const std::pair<const char*, const char*> colors[] = {
        {"background", "PanelDefaultBackgroundColor"}, {"surface", "AurexaControl"},
        {"text", "AurexaText"}, {"muted", "AurexaMuted"},
        {"accent", "AurexaSelected"}, {"accentInk", "AurexaSelectedInk"},
        {"focus", "AurexaFocus"}};
    for (const auto& token : colors)
    {
        const LLColor4 color = LLUIColorTable::instance().getColor(token.second).get();
        value[token.first] = llformat("rgb(%d,%d,%d)",
            ll_round(llclamp(color.mV[0],0.f,1.f)*255.f),
            ll_round(llclamp(color.mV[1],0.f,1.f)*255.f),
            ll_round(llclamp(color.mV[2],0.f,1.f)*255.f));
    }
    return value;
}
void RPWatchTogether::initialize()
{
    if (!allowed()) return;
    mReady = true; mNonce.generate(); mRateWindow.reset(); mBatches = 0;
    LLSD config;
    config["nonce"] = mNonce.asString();
    config["nativeNames"] = bool(gSavedSettings.getBOOL("RPWatchTogetherNativeNamesEnabled"));
    config["mode"] = mMode;
    config["nameMode"] = gSavedSettings.getString("RPWatchTogetherNameMode");
    config["theme"] = theme();
    mTheme = boost::json::serialize(LlsdToJson(config["theme"]));
    send("initialize", config);
}
void RPWatchTogether::handleMediaEvent(LLPluginClassMedia* media, EMediaEvent event)
{
    if (event == MEDIA_EVENT_NAVIGATE_BEGIN) { invalidate(); return; }
    if (event == MEDIA_EVENT_NAVIGATE_COMPLETE) { initialize(); return; }
    if (event != MEDIA_EVENT_CLICK_LINK_NOFOLLOW || !media || !mReady || !allowed()) return;
    const auto raw = media->getClickURL();
    if (raw.size() > 3000) return;
    const std::string prefix = "secondlife:///app/aelo_watch_bridge/";
    if (raw.compare(0,prefix.size(),prefix) != 0) return;
    // Use CEF's existing secondlife scheme. Parse only the validated suffix;
    // neither this URI nor the artificial HTTPS parsing origin is fetched.
    const LLURI uri("https://bridge/" + raw.substr(prefix.size()));
    const auto path = uri.pathArray();
    if (path.size() != 2 || path[0].asString() != mNonce.asString()) return;
    const auto query = uri.queryMap();
    if ((path[1].asString() == "mode" || path[1].asString() == "pick-avatar") && media->getClickNavType() != "clicked") return;
    if (path[1].asString() == "mode") { mode(query["value"].asString()); return; }
    if (path[1].asString() == "pick-avatar" && gSavedSettings.getBOOL("RPWatchTogetherNativeNamesEnabled"))
    {
        const auto alive = mAlive; const auto generation = mGeneration;
        LLFloaterAvatarPicker::show([this, alive, generation](const uuid_vec_t& ids, const std::vector<LLAvatarName>&) {
            if (!*alive || generation != mGeneration || !allowed() || ids.empty()) return;
            LLSD response; response["avatar"] = ids.front().asString(); response["nonce"] = mNonce.asString();
            send("picked",response);
        },false,true);
        return;
    }
    if (path[1].asString() == "name-mode")
    {
        const auto value = query["value"].asString();
        if (value == "display" || value == "username" || value == "both")
            gSavedSettings.setString("RPWatchTogetherNameMode", value);
        return;
    }
    const bool observing = path[1].asString() == "observe";
    if ((!observing && path[1].asString() != "names") || !gSavedSettings.getBOOL("RPWatchTogetherNativeNamesEnabled")) return;
    if (mRateWindow.getElapsedTimeF32() >= 1.f) { mRateWindow.reset(); mBatches = 0; }
    if (++mBatches > 4) return;
    const auto request = query["request"].asString();
    if (!observing && !LLUUID::validate(request)) return;
    std::vector<LLUUID> ids; std::set<std::string> unique;
    std::istringstream input(query["ids"].asString()); std::string id;
    while (std::getline(input,id,','))
    {
        if (!LLUUID::validate(id) || ids.size() >= 64) return;
        if (unique.insert(id).second) ids.emplace_back(id);
    }
    const auto generation = mGeneration;
    if (observing) { mObserved = ids; return; }
    mNames.request(ids, [this, generation, request](const LLSD& row) {
        if (generation != mGeneration || !allowed()) return;
        LLSD response; response["request"] = request; response["nonce"] = mNonce.asString(); response["row"] = row;
        send("names", response);
    });
}
void RPWatchTogether::mode(const std::string& value)
{
    if (value != "Floating" && value != "Docked" && value != "Fullscreen" && value != "Mini") return;
    if (value == mMode) return;
    if (mMode == "Floating") mFloatingRect = mOwner->getRect();
    mMode = value;
    mOwner->setCanResize(value == "Floating" || value == "Mini");
    if (value == "Floating") { if (mFloatingRect.isValid()) mOwner->setRect(mFloatingRect); }
    else if (value == "Mini") mOwner->reshape(560, 660);
    else if (auto* parent = mOwner->getParent())
    {
        const auto bounds = parent->getLocalRect();
        mOwner->setRect(value == "Fullscreen" ? bounds : LLRect(llmax(0,bounds.getWidth()-600),bounds.getHeight(),bounds.getWidth(),0));
    }
    LLSD state; state["mode"] = value; send("mode", state);
}
bool RPWatchTogether::escape()
{
    if (mMode == "Floating") return false;
    mode("Floating"); return true;
}
void RPWatchTogether::tick()
{
    if (!gSavedSettings.getBOOL("RPWatchTogetherV2Enabled"))
    {
        if (mMode != "Floating") mode("Floating");
        if (mReady) invalidate();
        return;
    }
    if (!mReady || !allowed() || !mOwner->getVisible() || mUpdate.getElapsedTimeF32() < .5f) return;
    mUpdate.reset();
    if ((mMode == "Docked" || mMode == "Fullscreen") && mOwner->getParent())
    {
        const auto bounds = mOwner->getParent()->getLocalRect();
        const LLRect target = mMode == "Fullscreen" ? bounds : LLRect(llmax(0,bounds.getWidth()-600),bounds.getHeight(),bounds.getWidth(),0);
        if (mOwner->getRect() != target) mOwner->setRect(target);
    }
    const auto colors = theme(); const auto serialized = boost::json::serialize(LlsdToJson(colors));
    if (serialized != mTheme) { mTheme = serialized; send("theme", colors); }
    if (gSavedSettings.getBOOL("RPWatchTogetherNativeNamesEnabled") && !mObserved.empty())
    {
        LLSD rows = LLSD::emptyArray(); auto* voice = LLVoiceClient::getInstance();
        for (const auto& id : mObserved)
        {
            LLSD row; row["avatar"] = id.asString();
            const bool available = voice && voice->isVoiceWorking() && voice->isParticipant(id);
            row["voiceAvailable"] = available;
            row["speaking"] = available && voice->getIsSpeaking(id);
            const auto speaker = LLLocalSpeakerMgr::getInstance()->findSpeaker(id);
            row["typing"] = speaker.notNull() && speaker->mTyping;
            rows.append(row);
        }
        send("voice",rows);
    }
}
