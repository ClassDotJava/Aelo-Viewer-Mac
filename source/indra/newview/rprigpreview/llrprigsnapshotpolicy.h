// SPDX-License-Identifier: LGPL-2.1-only
#pragma once
#include <cstddef>

namespace RPRigPreview::SnapshotPolicy
{
struct Counts
{
    std::size_t vertices = 0, indices = 0, surfaces = 0;
};
inline constexpr Counts perItem{150000, 540000, 48};
inline constexpr Counts perOutfit{400000, 1800000, 192};
inline Counts remaining(const Counts& limit, const Counts& used)
{
    const auto rest = [](std::size_t capacity, std::size_t count) { return count >= capacity ? 0 : capacity - count; };
    return {rest(limit.vertices, used.vertices), rest(limit.indices, used.indices), rest(limit.surfaces, used.surfaces)};
}
inline bool reserve(Counts& used, const Counts& limit, const Counts& next)
{
    const auto available = remaining(limit, used);
    if (used.vertices > limit.vertices || used.indices > limit.indices || used.surfaces > limit.surfaces ||
        next.vertices > available.vertices || next.indices > available.indices || next.surfaces > available.surfaces)
        return false;
    used.vertices += next.vertices; used.indices += next.indices; used.surfaces += next.surfaces;
    return true;
}
inline bool hiddenLegacyFace(float alpha, bool material) { return alpha <= .01f && !material; }
}
