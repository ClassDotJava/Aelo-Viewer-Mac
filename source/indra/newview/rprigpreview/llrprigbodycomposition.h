// SPDX-License-Identifier: LGPL-2.1-only
#pragma once
#include "llrprigmodel.h"
#include "llrprigbodypolicy.h"
#include "llavatarappearancedefines.h"
#include <algorithm>
#include <cmath>
namespace RPRigPreview {
inline int bodySlot(const Surface& surface, const Vertex& vertex, const Rig& rig, int fallback)
{
    float best = 0.f;
    int slot = fallback;
    for (const auto packed : vertex.weights)
    {
        const auto index = static_cast<std::size_t>(packed);
        const float weight = packed - std::floor(packed);
        if (weight <= best || index >= surface.skin.size() || surface.skin[index].joint < 0) continue;
        const auto& name = rig.joints()[surface.skin[index].joint].name;
        best = weight;
        slot = BodyPolicy::region(name, fallback);
    }
    return slot;
}

inline void filterParts(Surface& surface, const Rig& rig, int slot, const BodyPolicy::Mask& hide)
{
    std::vector<U16> kept;
    kept.reserve(surface.indices.size());
    for (std::size_t index = 0; index + 2 < surface.indices.size(); index += 3)
    {
        int hidden = 0;
        for (std::size_t corner = 0; corner < 3; ++corner)
            hidden += hide[bodySlot(surface, surface.vertices[surface.indices[index + corner]], rig, slot)] ? 1 : 0;
        if (hidden < 2) kept.insert(kept.end(), surface.indices.begin() + index, surface.indices.begin() + index + 3);
    }
    surface.indices = std::move(kept);
}

inline BodyPolicy::Coverage coverage(const ImportedModel& model, const Rig& rig)
{
    BodyPolicy::Coverage result;
    for (std::size_t index = 0; index < model.surfaces.size(); ++index)
    {
        const auto& surface = model.surfaces[index];
        const int fallback = surface.skinLayer == LLAvatarAppearanceDefines::TEX_HEAD_BODYPAINT ? 0 : 1;
        for (const auto vertexIndex : surface.indices)
        {
            if (vertexIndex >= surface.vertices.size()) continue;
            const auto& vertex = surface.vertices[vertexIndex];
            auto& extent = result[bodySlot(surface, vertex, rig, fallback)];
            extent.add(vertex.position.x, vertex.position.y, vertex.position.z);
        }
    }
    return result;
}

}
