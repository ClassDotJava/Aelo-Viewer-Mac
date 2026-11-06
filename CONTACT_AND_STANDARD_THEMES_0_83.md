# Aelo 0.83: name-tag overlay, standard docks and rigged shoe contact

## Changes

- Removed the additional dark reading panel drawn over equipped name-tag artwork. The decoration, portrait, role badge, text effects and text shadows remain. Normal undecorated name-tag and speech backgrounds retain their behavior.
- Dark Matte now uses the clean outline dock previously assigned to Modern: transparent resting buttons, neutral glyphs and outlined selection/hover states. Modern uses its filled Control/Hover/Selected states with its own slate blue-gray assets. Each dock backing now resolves the active theme's Surface asset, rather than using a shared near-black fill. Modern Light retains its light outline treatment. Toolbar order, sizing, callbacks, drag/drop, auto-hide and premium themes are retained.
- Rigged shoe contact skins a bounded sample of loaded mesh vertices into agent space using the avatar's current joint palette and the mesh bind-shape transform. It no longer rejects a shoe simply because it exceeds 200,000 vertices, nor skins every vertex in a dense mesh just to inspect a sample. Samples are distributed across faces with deterministic jitter to avoid fixed-stride aliasing. Small foot/ankle/toe rigs are prioritized over unrelated attachment anchors.
- Shoe face visibility uses the resolved PBR material where present, including opaque PBR shoes with transparent legacy texture entries. Legacy hidden faces remain excluded. Missing or invalid skin weights wait for valid data. Existing movement, posing, floor-normal, full-body/tall-object, hover bounds and smoothing guards remain. A manual hover change also cancels a pending one-shot snap.

## Validation

Focused native policy checks cover dense/interleaved samples, sampling bounds, invalid weights, PBR/legacy face visibility, bounded hover response, and theme routing/material identity. The small policy harness uses MSVC C++17 `/W4 /WX`.

Results: both policy tests passed. All three production files (`llaurexashoes.cpp`, `llhudnametag.cpp`, `lltoolbar.cpp`) passed real-SDK syntax checks. All 3,034 prepared-source entries matched the updated manifest, and a read-only check found zero conflicts with the existing checkout's supported upgrade states. No source staging or viewer build was performed.

Real-SDK syntax checks use the cached viewer's C++20 configuration with `/Zs`, without precompiled headers, generated objects or linking. Baseline SDK header warnings are recorded in `build-work/contact-ui-sdk-syntax.log`; production compiler flags are unchanged.

The verified overlay accepts the previously shipped source hashes and preserves unrecognized local edits. Source and the prepared-source manifest are updated together; the user-run builder stages the changes. Before-edit files and the manifest are retained under `contact-ui-fixes-backup-083`.

## User verification after building

No viewer build or live account login was performed for these fixes. Build on the target Windows/Mac system, then check:

1. The example decorated name tag without the inner black panel; another decorated tag with/without a portrait; normal name tags and speech bubbles.
2. Switch Modern -> Dark Matte -> Modern Light -> a premium theme -> Modern. Confirm backing colors, rest/hover/selected/disabled states, keyboard focus and auto-hide.
3. Stand still on a level loaded surface with rigged shoes and enable Shoe contact. Test both legacy and PBR shoes, a dense model, and one linked pair. Check soles and the sample counts in the status message, then try moving, sitting and changing hover manually.

The detector remains conservative: uncertain ground, unloaded geometry, different foot levels, and full-body/tall-object candidates hold the current height. Texture-alpha silhouettes and unusual thigh-high/full-body outfits still require in-world checking; this is not a physics collision-mesh solver.
