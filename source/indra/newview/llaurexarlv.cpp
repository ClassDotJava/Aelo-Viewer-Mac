/** Aelo experimental RLV controls. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexarlv.h"
#include "llaurexarlvpolicy.h"
#include "llagent.h"
#include "llviewercontrol.h"
#include "llframetimer.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "lltextbox.h"
#include "lltexteditor.h"
#include "llchat.h"
#include <sstream>
extern void send_chat_from_viewer(const std::string&, EChatType, S32);
namespace {
struct Context {
    AurexaRLVPolicy::State rules;
    LLUUID session;
    std::string result = "No commands received.";
    boost::signals2::connection settingConnection;
};
Context& context() {
    // Agent and object cleanup can run during static destruction. Keep this
    // small, bounded context alive for the process lifetime to avoid order bugs.
    static Context* value = new Context;
    return *value;
}
F64 sReplyWindow = 0.;
U32 sReplyCount = 0;
void reply(S32 channel,const std::string& text) {
    const F64 now=LLFrameTimer::getElapsedSeconds();
    if(now-sReplyWindow>=1.) { sReplyWindow=now;sReplyCount=0; }
    if(sReplyCount++ < 16 && gAgent.getRegion()) send_chat_from_viewer(text.substr(0,1000),CHAT_TYPE_NORMAL,channel);
}
}
void AurexaRLV::forget(const LLUUID& source) { context().rules.clear(source.asString()); }
void AurexaRLV::reset() { context().rules.rules.clear();context().result="Restrictions cleared."; }
bool AurexaRLV::enabled() {
    // Observe even Debug Settings changes; toggling off always clears old state.
    auto setting = gSavedSettings.getControl("AurexaRLVEnabled");
    if (!setting) return false;
    if (!context().settingConnection.connected())
        context().settingConnection = setting->getSignal()->connect(
            [](LLControlVariable*, const LLSD&, const LLSD&) { AurexaRLV::reset(); });
    if(context().session!=gAgent.getSessionID()) { reset();context().session=gAgent.getSessionID(); }
    return gSavedSettings.getBOOL("AurexaRLVEnabled");
}
bool AurexaRLV::blocked(const char* command) { return enabled() && context().rules.blocked(command); }
bool AurexaRLV::receive(const LLUUID& source,const LLUUID& owner,const std::string& message) {
    if(!enabled() || source.isNull() || owner!=gAgent.getID() || message.empty() || message[0]!='@') return false;
    if(message.size()>4096) { context().result="Command message too long; ignored.";return true; }
    std::istringstream input(message.substr(1));std::string part;U32 count=0;
    bool failed=false;
    while(std::getline(input,part,',')) {
        if(++count>64) { failed=true;break; }
        const auto c=AurexaRLVPolicy::parse(part); bool accepted=false;int channel=0;
        if(c.valid && c.name=="clear" && c.option.empty()) {
            context().rules.clear(source.asString(),c.param);accepted=true;
        } else if(c.valid && AurexaRLVPolicy::channel(c.param,channel)) {
            if((c.name=="version" || c.name=="versionnew") && c.option.empty()) {
                // Never impersonate a complete RLV API implementation.
                reply(channel,"Aelo Viewer experimental RLV subset 0.1 (not full RLV/RLVa)");accepted=true;
            } else if(c.name=="versionnum" && c.option.empty()) {
                reply(channel,"0");accepted=true;
            } else if(c.name=="getstatus" || c.name=="getstatusall") {
                const auto split=c.option.find(';');
                const auto filter=c.option.substr(0,split);
                const auto sep=split==std::string::npos?"/":c.option.substr(split+1);
                reply(channel,context().rules.status(c.name=="getstatus"?source.asString():"",filter,sep));accepted=true;
            }
        } else if(context().rules.change(source.asString(),c)) {
            accepted=true;
            if(c.name=="fly" && context().rules.blocked("fly")) gAgent.setFlying(false);
        }
        failed |= !accepted;
    }
    context().result=failed?"Unsupported or invalid commands ignored. This is a limited RLV subset.":"Last commands accepted.";
    return true;
}
bool LLFloaterAurexaRLV::postBuild() {
    getChild<LLButton>("release")->setClickedCallback([](LLUICtrl*,const LLSD&) {
        gSavedSettings.setBOOL("AurexaRLVEnabled",false);AurexaRLV::reset();
    });
    getChild<LLCheckBoxCtrl>("enabled")->setCommitCallback([](LLUICtrl* control,const LLSD&) {
        AurexaRLV::reset();gSavedSettings.setBOOL("AurexaRLVEnabled",control->getValue().asBoolean());
    });
    return true;
}
void LLFloaterAurexaRLV::draw() {
    const bool on=AurexaRLV::enabled();
    getChild<LLCheckBoxCtrl>("enabled")->setValue(on);
    std::string info=on?"ON — owned-object commands can apply the restrictions below.":"OFF — RLV commands have no effect.";
    info+="\n"+context().result;
    auto* status=getChild<LLTextBox>("status");if(status->getText()!=info) status->setText(info);
    std::string rows;
    for(const auto& [source,list]:context().rules.rules) {
        rows+=source+"\n";for(const auto& rule:list) rows+="  "+rule;rows+="\n\n";
    }
    if(rows.empty()) rows="No active restrictions.";
    auto* text=getChild<LLTextEditor>("restrictions");if(text->getText()!=rows) text->setText(rows);
    LLFloater::draw();
}
