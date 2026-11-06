/** Aelo AO state policy. SPDX-License-Identifier: LGPL-2.1-only */
#ifndef LL_AUREXA_AO_POLICY_H
#define LL_AUREXA_AO_POLICY_H
#include <array>
#include <set>
#include <string>
namespace AurexaAO
{
inline constexpr std::array<const char*, 17> states = {
    "Standing", "Walking", "Running", "Sitting", "Ground sitting", "Crouching",
    "Crouch walking", "Flying", "Hovering", "Flying up", "Flying down",
    "Jumping", "Falling", "Landing", "Turning left", "Turning right", "Pre-jump"
};
inline bool repeatable(const std::string& state)
{
    return state=="Standing" || state=="Walking" || state=="Running" || state=="Crouching" ||
           state=="Crouch walking" || state=="Flying" || state=="Hovering" || state=="Flying up" || state=="Flying down";
}
inline bool recover(const std::string& state, bool owned, unsigned attempts, float elapsed)
{ return owned && repeatable(state) && attempts < 3 && elapsed >= 3.f; }
inline bool validState(const std::string& state)
{
    for (const auto* value : states) if (state == value) return true;
    return false;
}
inline std::string chooseState(const std::set<std::string>& signals, bool seated, bool override_sits, bool suspended)
{
    if (suspended) return "";
    if (signals.count("Ground sitting")) return override_sits ? "Ground sitting" : "";
    if (seated || signals.count("Sitting")) return override_sits ? "Sitting" : "";
    for (const auto* state : {"Landing", "Pre-jump", "Jumping", "Falling", "Flying up", "Flying down",
                             "Flying", "Hovering", "Crouch walking", "Running", "Walking",
                             "Crouching", "Turning left", "Turning right", "Standing"})
        if (signals.count(state)) return state;
    return ""; // Never invent Standing during an unknown simulator state.
}
inline size_t cycleIndex(size_t current, size_t count, bool previous)
{
    if (!count) return 0;
    return previous ? (current % count + count - 1) % count : (current + 1) % count;
}
// Map a uniform draw in [0,count-2] to every index except the current one.
inline size_t randomIndex(size_t current, size_t count, size_t draw)
{
    if (count < 2) return 0;
    const size_t choice = draw % (count - 1);
    return choice >= current % count ? choice + 1 : choice;
}
}
#endif
