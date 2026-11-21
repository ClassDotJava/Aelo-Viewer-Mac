// SPDX-License-Identifier: LGPL-2.1-only
#pragma once

#include "llaurexashoes.h"
#include "llbutton.h"
#include "llfloater.h"
#include "llframetimer.h"
#include "lltextbox.h"
#include "llviewercontrol.h"

class LLFloaterAeloShoeContact final : public LLFloater
{
public:
    explicit LLFloaterAeloShoeContact(const LLSD& key) : LLFloater(key) {}

    bool postBuild() override
    {
        getChild<LLButton>("snap_ground")->setClickedCallback([](LLUICtrl*, const LLSD&)
        {
            AurexaShoes::snapOnce();
        });
        return true;
    }

    void onOpen(const LLSD& key) override
    {
        LLFloater::onOpen(key);
        refreshStatus();
    }

    void draw() override
    {
        if (LLFrameTimer::getTotalSeconds() >= mNextRefresh) refreshStatus();
        LLFloater::draw();
    }

private:
    void refreshStatus()
    {
        mNextRefresh = LLFrameTimer::getTotalSeconds() + 0.25;
        auto* status = getChild<LLTextBox>("shoe_status");
        const auto& current = AurexaShoes::status();
        if (status->getText() != current) status->setText(current);

        auto* details = getChild<LLTextBox>("footwear_details");
        const bool detectionEnabled = gSavedSettings.getBOOL("AurexaFootwearDetection");
        details->setVisible(detectionEnabled);
        if (detectionEnabled && details->getText() != AurexaShoes::footwearDetails())
            details->setText(AurexaShoes::footwearDetails());
    }

    F64 mNextRefresh = 0.0;
};
