# Clean nametags · one artwork import

The black inset panel was baked into the PNG frames for 17 older collections. The native nametag renderer already suppresses its own background when a shop decoration is equipped. Changing the native opacity again would not remove those pixels.

These 17 sets have been recreated as animated vector artwork with continuous gradients, fine outlines and matching ornaments. There is no second rectangle behind the text. The six newer premium collections and Moonveil already have one continuous background and are preserved. No catalogue product, price or license has been renamed or replaced.

## What to upload

After deploying the included updated shop backend, open **Owner & Staff Studio → Uploads → Replace the older name-tag artwork**. Choose **`UPLOAD_NAME_TAG_REPAIRS.json`** from the `NameTag-Art-Repair-0.83` folder and press **Import clean name tags**.

That one import updates all 17 affected products. Customers keep their purchases, prices, creator relationships and equipped selections. There is no upload-credit deduction, listing payment or new grid texture upload for this artwork repair. Existing viewers fetch the changed artwork on their normal profile refresh, usually within about a minute. They do not need to buy, upload or re-equip the tags.

The backend import support is included in this update and must be deployed before the new import control exists. No production database, hosted service or viewer executable was changed during preparation. The local shop repository is `Decoration-Shop/Decoration-Shop`; the import file is also bundled there as `nametag-repair-pack.json`.

This is compatible with the existing uploaded-art renderer and the previously supplied fix that suppresses the native plate. A viewer older than that native fix still needs its normal viewer update: database artwork cannot remove geometry drawn by an older executable. The updated native fallback art is included for subsequent normal Windows/Mac builds. Older installed native Shop thumbnail previews may retain the old bundled art; the in-world replacement is served by the backend.

## How existing products are preserved

An owner-only `POST /admin/nametag-art` validates the complete pack before changing any product. The request body is bounded to 20 MiB, at most 64 entries, and validates unique target IDs, SHA-256 checksums, PNG RGBA dimensions, 1–16 frames, 1–12 FPS and empty unused atlas cells. Every target must already exist as a nametag. The supplied pack has 17 entries, 12 frames each at 8 FPS, using the viewer's existing 4×4 atlas format.

Only artwork metadata is merged into built-in product overrides or existing custom-decoration metadata. Owner-edited titles/prices/availability, purchases, equipped rows, credits, sales, upload stages and creator-product records remain intact. Re-importing the file is safe. Old image files are retained; new image hashes provide cache invalidation.

The public `/profiles/{avatar}` rendering response uses a stable uploaded-art alias for a repaired built-in tag. The server first checks ownership of the original product. `/me`, entitlements, purchases and database equipped rows retain the original ID. Aliases cannot be bought, equipped or used to claim ownership. Revoking the original product removes its rendering as usual. `canonical_equipped` in the public response identifies the original products for integrations.

The website preview uses the new immutable asset URL, and the legacy preview route serves the imported first frame. Standard future PNG/GIF uploads preserve their alpha; neither the uploader nor renderer adds the old inset. Deliberately dark pixels in someone else's artwork are preserved. Replacing an existing custom tag is supported by the same import format with that existing custom product ID; unknown products are rejected.

## Included artwork

Puppy Cloud, Ribbon Daydream, Love Letter, Peach Paws, Lilac Wishes, Sugar Bows, Gothic Eclipse, Sakura Starlight, Lofi Afterhours, Velvet Cathedral, Lunar Moth, Crimson Reverie, Sakura Shrine, Kitsune Twilight, Wisteria Dream, Rainy Day Records and Midnight Matcha.

The source generator is `tests/generate_clean_nametags_083.py`. It authors SVGs, renders the 204 native PNG frames using Inkscape, updates the 17 website previews and writes the import file and contact sheet. It does not rewrite the catalogue or touch any database. The legacy `generate_name_tags.py` delegates to this generator so it cannot recreate the old black panel or reset product prices.

## Verification

Checks cover the full supplied pack, owner/manager/customer access, invalid/corrupt/unknown entries, atomic rejection, repeat imports, price/ownership/equipped/fee preservation, revocation, old-viewer uploaded-art compatibility, new hashes without re-equipping, existing custom drafts, retained transparency and intentional black artwork. Asset checks cover all 204 frames, continuous color across the old inset boundaries, clear corners and animation. Browser checks exercise the single file upload at 1080p and 4K using loopback fixtures.

No viewer build, real payment, live upload, database import, Git push or deployment was performed. After the shop update and import, inspect a repaired tag in-world once the normal profile cache has refreshed.
