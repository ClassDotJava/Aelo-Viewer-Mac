/** Local scene cameras. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llfloater.h"
namespace AeloPhoto { bool playing(); bool hidingTags(); void tick(); void pause(); void stop(); }
class LLFloaterAeloPhotoStudio final : public LLFloater {
public:
 explicit LLFloaterAeloPhotoStudio(const LLSD& key):LLFloater(key){}
 bool postBuild() override;
 void onOpen(const LLSD& key) override;
 void draw() override;
 void onClose(bool quitting) override;
private:
 void refresh() override;
 void saveFrame();
 void recall();
 void play();
 void transfer(bool importing);
 void status(const std::string& message);
 std::string mCaptureFile;
 F64 mCaptureAt=0.;
};
