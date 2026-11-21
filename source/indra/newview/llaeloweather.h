// SPDX-License-Identifier: LGPL-2.1-only
#pragma once
#include "llfloater.h"
class LLGLSLShader;
namespace AeloWeather
{
void tick();
bool bind(LLGLSLShader& shader,bool permitted);
LLSD snapshot();
bool restore(const LLSD& value);
class Floater final:public LLFloater
{
public:
    explicit Floater(const LLSD& key):LLFloater(key){}
    bool postBuild() override;
    void draw() override;
};
}
