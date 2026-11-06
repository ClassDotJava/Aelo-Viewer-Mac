/** Aelo local flycam. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llfloater.h"
#include "v3math.h"
namespace AeloFlycam {
bool active();
bool start();
bool handlesKey(KEY key, MASK mask);
bool beginWorldLook(S32 x, S32 y, MASK mask);
void stop();
void input(F32 forward,F32 left,F32 up,F32 yaw,F32 pitch);
void look(F32 dx,F32 dy);
LLSD capture();
bool restore(const LLSD& state);
F32 fieldOfView();
F32 focalDistance();
void update(LLVector3& position,LLVector3& focus,LLVector3& up);
}
class LLFloaterAeloFlycam final : public LLFloater {
public:
 explicit LLFloaterAeloFlycam(const LLSD& key):LLFloater(key){}
 bool postBuild() override;
 void draw() override;
 void onClose(bool app_quitting) override;
 bool handleKeyHere(KEY key,MASK mask) override;
private:
 bool mWasActive=false;
};
