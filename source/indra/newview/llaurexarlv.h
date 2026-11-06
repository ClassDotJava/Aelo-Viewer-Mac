/** Aelo experimental RLV controls. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_RLV_H
#define LL_AUREXA_RLV_H
#include "lluuid.h"
#include "llfloater.h"
namespace AurexaRLV {
bool enabled();
bool blocked(const char* command);
void reset();
void forget(const LLUUID& source);
bool receive(const LLUUID& source, const LLUUID& owner, const std::string& message);
}
class LLFloaterAurexaRLV final : public LLFloater {
public:
    explicit LLFloaterAurexaRLV(const LLSD& key):LLFloater(key) {}
    bool postBuild() override;
    void draw() override;
};
#endif
