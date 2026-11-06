# Aelo 0.83 theme source update

Modern now uses filled controls and its own slate blue-gray surface palette. Dark Matte takes the earlier clean outline Modern dock treatment. Modern Light (the existing White Matte choice) keeps its light outline controls. Each backing follows the moving dock and uses that theme's Surface asset. User toolbar order, size, auto-hide, drag/drop and command callbacks remain in place. See `CONTACT_AND_STANDARD_THEMES_0_83.md` for the requested swap, name-tag overlay removal and rigged shoe-contact fixes.

## Premium illustrated revamp

Cozy Breeze now has a coastal conservatory identity: warm ivory enamel, champagne brass rails, sea-glass insets, sculpted mother-of-pearl shell pediments, sea oats and arched dock keys. Its warm architectural shoreline background and slow breeze ribbons distinguish it from Seaside Reverie's turquoise wave styling.

Dreem now has a cloud atelier identity: sculpted **white** porcelain cloud tiles and a floating cloud cradle, blush glass recesses, lilac pearl rims, hanging pearl chains and four-point stars. Native cloud decorations drift gently at login; constellation glints stay in the bottom gutters of controls and chat. It does not reuse Sakura's flowers or Velvet's ribbons.

Both themes now use original illustrated material atlases in their native window frames, controls and docks. Fixed corner and center patches keep shells, pearls and jewels from stretching when windows resize. Frame centers are not drawn over reading areas. The generated artwork has no avatar imagery, text or baked-in toolbar icons. Native labels, commands and hit rectangles are retained. Frosting uses layered fills and baked material shading, not a new scene-blur pass.

Artwork was generated using the built-in `image_gen` tool. The full prompt set is saved in `source/indra/newview/tools/coastal-art-prompts.json`. Project-bound originals are:

- `source/indra/newview/skins/default/textures/aurexa/coastal/cozy_breeze/IllustratedAtlas.png`
- `source/indra/newview/skins/default/textures/aurexa/coastal/dreem/IllustratedAtlas.png`

`Premium-Previews/cozy_breeze_native.png` and `dreem_native.png` render the production drawing routines with illustrative labels and glyphs. They are component previews, not in-world screenshots. The Studio and shop thumbnails use the same dock artwork.

Both themes use the existing shop ownership and Studio apply flow. Studio now fits ten purchased cards. Theme IDs are `cozy_breeze_theme` and `dreem_theme`; catalog prices initially match existing premium themes (700), and remain configurable through the existing shop tools. Deploy the updated Decoration-Shop catalog and its two preview PNGs to make them available on the live service. No service deployment or purchase was performed here.

The theme supplies chat styling when chat packs are enabled and no separate chat pack is equipped. An equipped chat pack retains precedence. Reduced motion freezes the decorative edges; readable text remains stationary. Existing premium-motion, login-animation and dock settings remain in control of their respective paths.

## Build and staging

The user runs viewer builds: `BUILD_AELO.cmd` on Windows or `BUILD_MACOS.command` on Mac. No full viewer build was started for this revamp. Both builders use the common checksum-verified theme overlay after the original 0.83 upgrade. It now accepts the exact previously shipped theme hashes as an upgrade source, while rejecting unrecognized local changes before copying. Include `aelo_theme_update.py`, the updated `build_aurexa.py` and `source-lock.json`, and all changed source/assets when moving this kit. Keep build-work. The original version stays 0.83; no older upgrade patches were rewritten.

Original edited source files are backed up under `theme-update-backup-083`; the pre-revamp headers, staging helper and full manifest are preserved in `theme-revamp-backup-083`. The asset generator is `source/indra/newview/tools/generate_aelo_coastal.py`, with its companion `generate_aelo_coastal_materials.py`. The illustrated atlases are source inputs and are retained when regenerating assets. After intentional asset changes, refresh the overlay target hashes before building.

## Validation and native follow-up

Current revamp validation: five theme checks passed using a small MSVC C++17 `/W4 /WX` drawing harness (geometry and reduced motion, login motion freeze, transparent reading centers, texture/contrast checks and gallery bounds). Six guarded-staging tests passed, including upgrades from the previous shipped theme revision and rejection of unrelated edits. Changed Python and XML files parsed successfully. All prepared-source hashes were refreshed and a read-only preflight found no upgrade conflicts in the existing checkout. The checkout is left for the user's builder to stage. Full Windows/macOS compilation and in-world verification remain unperformed for this revision.

Prior revision's recorded checks, retained for context (not rerun or claimed as new revamp results):

- MSVC C++17 header harness compiled with /W4 /WX; three theme tests passed (native geometry, motion freeze, distinct shapes, assets, text contrast and gallery bounds).
- Existing macOS orchestration suite: 15 attempted on Windows, 7 passed and 8 failed/errored because fixtures require Unix executable bits or symlink privileges. No macOS build success is claimed; rerun on macOS.
- Changed Python, XUI and texture registry files passed parsing checks. Windows/Mac source export includes the new staging helper and theme preview assets.
- Four guarded-staging tests passed (apply/repeat, conflict preservation, payload integrity and interrupted-copy recovery).
- All 275 shop regression tests passed, including unowned rejection, grant/equip/revoke and existing pack/payment behavior.
- All 3,022 prepared-source manifest entries matched at validation, excluding the intentionally user-replaceable soft-pop.wav.
- Premium-Previews/cozy_breeze_native.png and dreem_native.png are native drawing-recorder previews with sample labels/glyphs, not viewer screenshots.

A full Windows viewer build/link, macOS build and live in-world visual/interaction tests remain required. Check login, resize, 100/125/150% UI scale, selected/hover/disabled/focus states, side and bottom docks, radial tools, long chat and semantic colors, reduced motion, theme switching, reconnect/restart, purchase and revocation. Verify custom chat packs and the chat-pack disable preference retain precedence. Do not distribute as a verified native release until those checks pass.
