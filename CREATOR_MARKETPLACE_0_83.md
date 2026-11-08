# Decoration Shop creator marketplace — 0.83

The Decoration Shop now opens a minimal light storefront with separate Discover,
Creator stores, My decorations, Favorites, Creator Studio and Account pages.
Owner and staff sign-in has its own workspace with tabs for catalog, uploads,
creator stores, people, sales and payouts, events, and staff access.
The viewer's main login screen is unchanged by this update.

## Install the two parts

1. Deploy the updated **Decoration-Shop backend** first, from the existing local
   `Decoration-Shop/Decoration-Shop` Git repository. Include `marketplace.py`,
   `marketplace.html`, `marketplace.css`, `marketplace.js`, `owner-studio.css`,
   `owner-studio.js`, updated `server.py`, `admin.html` and `vendor.lsl`.
   Keep the existing `/data` persistent volume and environment variables.
   The schema migration creates new tables and preserves purchases and sessions.
   Keep the service on HTTPS; browser sessions use Secure, HttpOnly cookies.
2. Rebuild the viewer with your usual Windows or Mac build command. The native
   source changes and manifest are included in the prepared Mac repository.
   The full viewer has not been built or published as part of this update.
   The shop header is in the Windows ABI fingerprint, so the next build can
   invalidate incompatible old objects automatically.
3. Open the shop. Existing verified viewer accounts connect to the new page using
   a one-use handoff; saved bearer credentials are never placed in a page URL.
   Alternatively touch a platform vendor and use its private Connect Aelo link.
   The native collection view remains available in the sidebar, and older
   backend versions continue using that view.

## Owner setup

Open `/admin` and sign in with your existing owner staff account or recovery key.
In **Creator stores**, explicitly configure the upload fee in whole L$ and your
sales commission from 0–100% (two decimal places). Both remain unset until you
choose them. Zero upload fees are supported.

Issue a store using the creator's avatar UUID, name and description. One store is
issued per avatar. You can edit or pause it later. A paused store cannot upload
new listings or make new sales; existing customers keep their decorations.

Grant **Free personal uploads** separately by avatar UUID. Privileged personal
uploads are free, even if marketplace rates are unset. They are immediately in
that avatar's collection and cannot be listed, sold or gifted. Equipped artwork
is visible to other residents, as with other decorations. A display badge or
custom role does not grant upload or financial permissions. Existing authorized
staff uploads remain free, and marketplace financial controls require owner
access.

## Upload credit and sales

For a paid upload fee, download the **Upload-credit vendor script** from Creator
stores. Put it in the root prim of an object owned by the platform avatar in
`OWNER_UUID`. Its item ID is `aelo_upload_credit`; it uses the same private vendor
secret as existing vendors. Refresh the vendor if the configured fee changes.
Creators use **Creator Studio → Add credit** near this vendor and confirm the
native L$ payment. All received credit payments are recorded once. A listing
upload deducts the reviewed fee only after image validation succeeds. Retrying
the same upload request does not charge it twice. Personal uploads need no credit.

Creators upload PNG/GIF artwork, review their draft, then publish or pause their
own listings. Each paid listing still needs a **platform-owned product vendor**,
using that product's ID. The owner can download its script from the existing
catalog controls. The current vendor design uses one object per product; sellers
do not receive the platform vendor secret or become the payment recipient.
Replace vendor scripts with this version to show the correct credit messages and
finish paused-store receipts as owner-review cases. Preserve pending linkset
receipt data when updating scripts.

All sales payments go to the platform vendor owner. A fulfilled creator sale
records gross sales, your commission and the creator's share. The commission is
rounded down to a whole L$; the creator gets the remainder. A checkout quote
holds its commission for up to 15 minutes. Duplicate receipts do not create a
second sale. Wrong amounts, duplicate purchases and paused-store payments need
owner review/refund in Second Life.

## Creator payouts

Creators see earnings and unpaid balances and can request a payout. **Sales &
payouts** shows requests, balances and completed payout history.

**Payouts are manual:** send the creator their share in Second Life, verify the
completed transfer in transaction history, then record the amount and actual SL
transaction UUID. This page records the transfer and reduces the balance; it
does not send L$. Partial payments leave the request pending. The backend rejects
overpayments and reuse of already-recorded transaction IDs. Shop receipt IDs are
not SL transaction IDs. Manual upload-credit records likewise require a payment
you have already received and checked.

## Local checks

The backend tests use temporary databases and fictional receipts; they do not
transfer money. Run `python -m unittest discover -p "test_*.py" -q` inside
Decoration-Shop. Native checks use SDK syntax parsing and a focused command
routing harness, without building or linking the viewer. The Mac kit validation
checks current source hashes and guarded upgrades. Real in-world payments and
the complete Mac/Windows viewer build still need your testing after deployment.

## Website light and dark modes

Use the mode button at the top of the shop or owner studio to switch palettes.
The choice is remembered on this browser/device and shared between both pages.
The first visit follows the device appearance until you choose a mode. The saved
palette is applied before the page paints. Upload artwork keeps its original colors.
Deploy `appearance.css` and `appearance.js` with the updated pages and server.
This website change takes effect after backend deployment; no viewer rebuild is needed.
