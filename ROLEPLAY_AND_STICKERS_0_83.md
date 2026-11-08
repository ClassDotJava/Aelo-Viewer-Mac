# Roleplay and profile stickers · 0.83

This is a source update. The viewer has not been built, installed, pushed or deployed as part of this pass. Build the viewer yourself after committing the matching kit. The shop service also needs its matching backend update before sticker purchases, layouts and upload quotes are available online.

## Profile stickers

Open your profile and choose **Decorate**, or use **Decoration Shop → Decorate profile stickers**. Connect the shop to the avatar currently logged into the viewer. Buy a sticker pack, select one of its designs, and choose **Place selected sticker**. Drag it directly on the open profile; the controls also adjust position, size, rotation and layer order. **Save profile stickers** publishes the layout. Closing the editor discards unsaved changes. Reload resolves an edit conflict from another session.

There are 41 matching packs, covering the existing catalogue collections and native themes: **123 designs**, including **11 animated premium packs**. Owner packs start at **L$100 static / L$150 animated**. These are separate shop purchases; owning a theme or decoration preset does not grant its sticker pack. Creator stickers are bought from their creator's store at that creator's listing price. Existing bundles retain their original contents.

Layouts allow 12 placements, normalized positions, 16–128 logical-pixel sizes, rotation from −180° to 180°, and ordered layers. They appear on compatible Aelo profiles. The server checks the authenticated avatar, ownership, bounds, variants and revision before applying the entire layout. Revoked stickers disappear from public layouts. They are clipped to the profile, and normal profile input is unchanged outside the editor.

### Uploads and fees

The existing creator permission and store-issuance flow now accepts **Sticker**. Owner Desk also accepts stickers and an owner-only **Exclusive** marker. Approved personal uploads remain private and free. Public creator listings require an active issued store and follow the existing publish/checkout/commission flow.

Owner Studio → Marketplace rates has a static and animated upload fee for each item type. Blank cells inherit the base fee; zero means free. Sales commission remains separately configurable. The server determines animation from the decoded file and quotes the actual fee before upload. An invalid file or quote does not deduct credit. Retrying a successful upload with the same request ID does not charge twice. No real payment or upload was performed while implementing/testing this update.

Recommended sticker source: transparent 256×256 PNG, or a short looping GIF. Sticker inputs are limited to **2 MiB**, 4096 pixels per dimension, 64 source frames and 64 million decoded source pixels. Output uses 256-pixel cells, up to 16 frames at 1–12 fps, and a lossless PNG atlas capped at **1 MiB**. Static uploads are 256×256; animated uploads use a 1024×1024 atlas. Native packs hold three designs: static atlases are 256×768; animated packs are 1024×1536 with eight frames per design at 8 fps. The largest delivered atlas is 334,659 bytes. Reduced Motion freezes animations on their poster frame. No per-frame network requests are made; texture wrappers are cached with a 12-entry limit.

## Roleplay mode

Use **World → Roleplay Mode**, the **Roleplay** toolbar button, or **Preferences → Roleplay**. The enable state and options are per account. The Afterlight Survival presentation uses charcoal/forest panels, pale green edges, native hover/press states, a separate minimal toolbar layout and a compact needs HUD. Normal theme selection remains saved underneath RP. Turning RP off restores that presentation and toolbar file, hides the HUD, releases the wardrobe guard and keeps the stats.

**Settings** controls AFK pause, warning sounds, critical visual effects, automatic food, decay multiplier, HUD scale, wardrobe range and exceptions. Drag the HUD by its title bar; its normalized position is saved. The HUD uses a monospaced face, value tweening, a subtle entrance fade/slide and warning pulses; ordinary control text retains the viewer's readable font metrics. Reduced Motion stops pulses/tweening. Mouselook hides HUD drawing.

Health, Food, Hygiene and Sanity are local values from 0 to 100. The manager runs at 1 Hz, caps delayed ticks at two seconds, pauses offline/while teleporting or loading the avatar, and optionally pauses when AFK. Food and Hygiene decay steadily; low needs accelerate Sanity loss; Health falls only under critical needs and slowly recovers when needs are healthy. Critical Health can show a vignette and a local “collapsed” label. It never teleports or changes simulator health. The Debug page changes these local values for testing.

### Home objects

Open **Home objects**, refresh the nearby list or choose **Pick a home object in world**. Choose Shower, Bed, TV, Toilet/Bath, Fridge/Kitchen, Wardrobe or Other and assign the object. Esc cancels a pending pick. Select an existing assignment to change its label, role, radius, preparation time and near/sit condition, or remove it. Other exposes four custom changes per second.

Stay near or sit on the assigned object to complete preparation; moving away cancels progress. Shower and Toilet/Bath restore Hygiene, Bed restores Health/Sanity, TV restores Sanity with a seated bonus, and Kitchen improves food efficiency. Only one restoration interaction runs at a time. Wardrobe is a proximity permission, rather than a stat source.

Assignments retain UUID, region, position and original object name. A loaded replacement with the same name near the saved location can recover a re-rezzed assignment; identical nearby duplicates may need manual reassignment. Cross-region matching is rejected. Name requests are queued at four per tick, and missing assignments trigger at most one nearby refresh every 15 seconds. The system does not scan the world every frame.

### Food

The Food page edits keyword or exact-item rules, restore values, cooldown, drink classification and optional custom animation UUID; import/export uses JSON. Exact item rules take precedence over keyword rules. Default rules cover common foods and drinks.

Automatic consumption requires a matched attachment worn by your own avatar **plus** a recent consumption signal from that attachment's script, or a recognized animation. Temporary food attachments are supported even when a restaurant retains ownership. A generic drinking animation is accepted only when a single matched drink can be identified; ambiguous choices stay manual. Merely attaching a burger does not consume it. A recognized animation is a rising-edge event, so a continuously looping animation does not repeatedly feed you. **Eat / Drink selected item** is the manual fallback and uses the same cooldown. Many SL foods have custom signals; add their animation/keywords or use the fallback. No script changes are required.

### Wardrobe

While RP is active and the lock is enabled, avatar position must be within the configured range of an assigned wardrobe. Moving only the camera does not qualify. Individual/batch wear, replace, detach and outfit paths are guarded, including delayed wearable and attachment confirmations. First-time HUDs whose saved attach point is unknown should be attached explicitly to a HUD point; the viewer cannot identify an unloaded object's intended HUD point in advance.

HUD changes, jewelry/accessories and taking off only are independent exceptions. Accessories are recognized by configurable whole-word names. **Unlock wardrobe for 5 minutes** handles temporary needs, and the lock can be disabled entirely. Missing wardrobe assignments produce a message directing you to the Objects page or temporary unlock.

This is a voluntary restriction on viewer-initiated actions. Simulator/script changes and automatic login/COF recovery are not a server enforcement boundary. Switching RP off, changing its preferences or using another viewer deliberately releases the restriction. Existing permission and RLV handling remain in place. RP data stays local; food inspects only attachments on your own avatar. This local design follows the scope described by the [Second Life Third Party Viewer Policy](https://go.secondlife.com/corporate/third-party-viewers); it is not a certification claim.

## Architecture, files and configuration

Implementation phases: toggle/preferences → local stats/save → HUD → home registry/interactions → food corroboration → wardrobe entry points → presentation/stickers/shop integration.

| Module | Responsibility |
| --- | --- |
| `llaurexarp.cpp/.h`, `llaurexarpstats.h` | Lifecycle, 1 Hz scheduling, local JSON, formulas, notifications, visual consequences |
| `llaurexarpobjects.cpp/.h` | Loaded objects, name cache, assignment/picking, re-rez fallback and interactions |
| `llaurexarpfood.cpp/.h`, `llaurexarpfoodpolicy.h` | Own-worn candidates, corroboration, cooldown and manual consumption |
| `llaurexarpwardrobe.cpp/.h` | Central optional clothing/attachment guard and exceptions |
| `llfloateraurexarp.cpp/.h` | Settings/Objects/Food/Debug and scaled needs HUD |
| `llaurexastickers.cpp/.h` | Verified ownership metadata, atlas rendering, placement drafts and profile editor |
| `llui/llaurexarpstyle.h` | Reusable RP surfaces, controls and configurable palette |
| `Decoration-Shop/stickers.py` | Authenticated layouts, ownership checks and optimistic concurrency |

Core hooks are limited to viewer idle/logout, world picking/overlay, object-property and own-item message delivery, profile drawing/input, floater registration and existing appearance/attachment entry points. `llappearancemgr.cpp`, `llagentwearables.cpp`, `llinventorybridge.cpp`, `llselectmgr.cpp` and `llvoavatarself.cpp` are delivered as guarded overlays against the pinned upstream files. Their ordinary behavior passes through when RP is inactive.

Default tuning lives in `app_settings/aurexa_roleplay.json`: rates and thresholds, object effect profiles, timing/ranges, food defaults/signals, seated/kitchen bonuses, accessory words and the named skin palette/HUD font. Replace its skin values to author another RP presentation; relog to reload installed defaults. Its schema is `aurexa_roleplay_config.schema.json`. The user account directory contains `aurexa-roleplay.json`, written using temporary/backup files; see `aurexa_roleplay_state.schema.json`. Food import/export follows `aurexa_roleplay_food.schema.json` and is limited to 128 rules / 64 KiB. UI input and runtime consumers apply bounds; schemas are supplied for authoring, not executed as a third-party validation dependency inside C++.

XUI adds `floater_aurexa_roleplay.xml`, `floater_aurexa_rp_hud.xml`, `panel_preferences_aurexa_roleplay.xml` and `floater_aurexa_stickers.xml`. RP uses `toolbars-aurexa-roleplay_survival.xml`, separate from normal/premium toolbars. Settings and commands use the existing viewer registries. RP control artwork and four custom 128×128 RGBA icons have editable SVG sources under `textures/aurexa/roleplay/`. The icons display at 24 logical pixels, supporting HUD scale 2× and 4K UI scale 2×. Sticker SVG sources and PNG atlases are under `textures/aurexa/stickers/`; `tests/generate_profile_stickers_083.py` regenerates packs with Inkscape.

Moonveil retains its monochrome palette and now has continuous button-gutter light sweeps, faster bats and animated text ink. Effects remain bounded to decorative space and respect Reduced Motion. Native OS dialogs are controlled by the operating system.

## Build and validation

New C++ units/headers are registered in `newview/CMakeLists.txt`; the shared RP style is listed in `llui/CMakeLists.txt`. Development staging copies local JSON; `viewer_manifest.py` includes `aurexa*.json` for installed Windows/Mac viewers. Packaging verifies these files against source. Source-lock hashes and the current overlay must travel together. Do not copy only a handful of C++ files into an old kit or package an older compiled viewer.

Run `python -m unittest discover -s tests -p test_roleplay_stickers_083.py -v` for portable policy, XUI, asset and lifecycle checks. Shop fixture tests are in `Decoration-Shop/test_stickers_083.py`; import `test_server` first so its temporary database configuration is installed before importing `server`. The Mac workflow includes the portable suite. Native SDK `/Zs` checks verify types without linking the viewer. They do not prove the resulting viewer runs correctly on Windows or Mac.

### Runtime checklist after your build

- At 1080p and 4K/200% UI scale, enable/disable RP repeatedly from menu, toolbar and Preferences. Check toolbar contents, colors, dock arrangement, HUD title/scale/drag, sound toggle and restored normal UI. Check scrollable settings and long labels. No off-mode wardrobe notifications or world scans should occur.
- Use Debug to set needs above/below 30/10. Verify slow decay, cross effects, regeneration, warning notices, Reduced Motion, cosmetic critical state, AFK pause, teleport, mouselook, relog/account separation and no overnight drain. Try a read-only account directory and confirm save errors are visible.
- Assign each home role by grid and world pick; test range boundary, sitting, preparation, move-away cancellation, moving/deleting/re-rezzing objects, same-name duplicates and crossing region boundaries.
- Wear a matched food without consuming: no automatic change. Test one drink, multiple ambiguous drinks, a configured eating animation, temporary worn restaurant food and an item-script message. Verify other people's items, unrelated chat and nameless unknown foods do not trigger. Test manual fallback, cooldown after reattach/relog, import rejection and export.
- Away from a wardrobe with all exceptions disabled, try inventory Wear/Add/Replace, multi-select, Outfits/My Appearance/Change Outfit, drag onto avatar, attachment menus, detach/drop/take-off and edit appearance. Start a confirmation near the wardrobe and leave before accepting. Then test each exception alone, the range boundary, no-assignment message, temporary unlock expiry and RP off. Confirm normal login outfit recovery still works.
- Buy static and animated packs separately from their matching themes. Test all three designs, drag over the profile, clipping, resize/rotate/layer, Save/Discard/reload, account switch during load/save, simultaneous saves and revocation. Check low-powered shop mode and Reduced Motion.
- In Owner Studio, set distinct item/animation fees, blank inheritance and zero overrides. Try free personal uploads, a draft, invalid files, stale quote, insufficient credit, retry and creator sales commission. Use fixture accounts/payments until reviewed; automated tests never contact the hosted shop.

The source checks are complete; an actual viewer build and in-world Windows/Mac testing remain with the person running the build.
