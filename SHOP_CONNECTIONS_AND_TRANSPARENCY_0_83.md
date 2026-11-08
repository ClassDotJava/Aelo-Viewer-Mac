# Direct shop accounts, payments and transparency · 0.83

This is a source update. No viewer executable was built, no live payment/upload/IM was sent, and nothing was deployed or pushed. The API service and dedicated shop avatar must be configured before linking or checkout can work. Actual Windows/macOS viewer runtime checks remain on the checklist below.

## What changed

- The in-viewer website storefront is the default browsing surface; the native collection grid is an explicit fallback. See `SHOP_WEBSITE_AND_ACCOUNT_FIX_0_83.md`. Both provide category, creator and price filters, details with fitted previews, My Items/Owned states, and a public catalogue cache for offline browsing. Checkout remains disabled until a fresh catalogue is available. Current digital products unlock in the decoration collection; stickers open the profile placement editor. They are not rez objects. Inventory references created by an artwork upload refer to its ordinary grid texture.
- Connect/Create/Maybe later onboarding opens the website account flow with the current avatar prefilled and links it through a short-lived, PKCE-bound code. The dedicated shop avatar verifies an IM sender UUID. Preferences → Shop Account provides Connect, Disconnect and Switch. An unlinked Shop button has a quiet reminder dot.
- Customer tokens, operator credentials and charge-recovery markers use Windows Credential Manager or macOS Keychain. The website uses an HttpOnly cookie. Tokens never go into settings XML, public caches, URLs or browser localStorage. Linux currently offers session-only customer tokens and blocks charges that cannot save durable recovery state.
- Server-verified receipts update Owned immediately; authoritative entitlements refresh every 30 seconds with backoff on failure. Failed/pending payments do not unlock products. Admin revocation is reflected in the next snapshot. The latest receipt shows gross, platform commission and creator net payable.
- Creator registration requests owner approval. Upload/listing and purchase authorization require acceptance of the current commission terms. Changing the configured commission requires renewed acceptance. Existing store/rate/payout administration stays in Owner & Staff Studio.
- Uploading artwork now prepares a stage, opens the viewer's cost review, performs the stock grid texture upload, then requests the separate shop listing payment. Both fees and the balance estimate appear before approval. Authorized personal listings have no shop fee; any actual grid charge still applies. Paid grid uploads are retained if the listing stage fails. Ordinary resource uploads and bulk-mesh confirmation share the fee-warning preferences, defaulting to always ask.
- Transparency starts empty. Show only offers my avatar, other avatars, decorations, selected objects, terrain/trees/grass, water, sky/clouds and particles. Snapshot → Export retains individual people, objects or attachments and supports exclusions. Auto-add selected/placed objects is opt-in. Ctrl+Alt+Y restores the world; state resets on relog and is not persisted through crashes. Closing Snapshot preserves active transparency within the same session.
- Alt-click/drag uses the native camera tool through custom overlays, including rigged avatar picking. Explicit flycam takes precedence. Snapshot without free navigation follows the ordinary camera rather than overwriting its orbit every frame.

## Upload-credit bug and migration

The previous creator upload endpoint spent a SQLite `creator_credits` balance funded through vendor objects. It did not call the grid upload capability or deduct Linden Lab's asset-upload charge. The previous displayed credit balance therefore described a different ledger from the resident's L$ balance.

The new path does not spend those credits. Existing credits, orders and sale records are preserved for owner reconciliation. With direct service credentials configured, legacy `/creator/upload` and new credit funding are blocked in favor of staged uploads. Legacy receipt processing remains available to reconcile older transactions. Owner Studio's web-catalogue asset administration is still server-side administration, not a grid upload or a proof of grid payment.

A successful grid upload cannot be rolled back if the later listing payment fails. Reopen the same stage with its retained “Continue in Aelo” link; the viewer resumes the remaining stage without re-uploading the texture. If a grid response is uncertain, the viewer blocks automatic retries and asks you to check inventory/balance. Never assume “no confirmed response” means “no charge.” A changed or unavailable returned grid fee pauses the listing stage for another review.

## Dedicated shop-avatar setup

1. Keep the existing backend's `OWNER_UUID`, private `ADMIN_TOKEN`, `SHOP_DB`, asset volume and `SHOP_PUBLIC_URL`. Use HTTPS for the public URL. Back up the production SQLite database and artwork volume before deploying this source. Startup only adds tables/columns; it does not clear credits or entitlements.
2. The included `shop-service.json` selects service avatar `c9830f5f-080f-4de1-b9ad-8ce5d71f854e`. A non-empty `SHOP_SERVICE_AVATAR_UUID` overrides it. Set `SHOP_SERVICE_TOKEN` to an independently generated secret of 32–256 characters. Do not reuse an admin/customer token, commit it, or distribute it to customers.
3. Run a separate Aelo viewer instance on a reliable operator computer, logged into that dedicated avatar through the normal Second Life login. The website never receives its Second Life password. In Preferences → Shop Account → advanced service settings, enter the matching service avatar UUID, enable service mode, enter the operator token, and save it to that computer's OS vault. Enable this only on the operator instance.
4. The service sends a heartbeat every 20 seconds. The backend stops new link/payment quotes after 90 seconds without a heartbeat. Incoming proof IMs and successful incoming L$ receipts enter a 128-event durable outbox. Restarting the service resumes acknowledgements. A rejected public link code is acknowledged and audited so it cannot block later payment receipts. Outbox/vault failure stops heartbeats; inspect the operator status before accepting further payments.
5. In Owner & Staff Studio, configure the base listing fee, per-kind static/animated fee overrides, and sales commission. These rates live in the backend database. Approve requested creator stores; grant personal-upload access separately. Privileged personal listings are free. Creators accept the current displayed percentage before selling.
6. Use the manual checklist below with test accounts before opening purchases. Registration as a scripted agent and operation of that account must follow Linden Lab's current [Scripted Agent Policy](https://wiki.secondlife.com/wiki/Linden_Lab_Official%3AScripted_Agent_Policy). Review the [Third Party Viewer Policy](https://go.secondlife.com/corporate/third-party-viewers) for distribution and operation. This implementation does not certify compliance on the operator's behalf.

The service integration observes its own normal viewer connection; it does not use a remote bot login API. It verifies only personal, non-group IMs and successful, non-group incoming transactions addressed to the configured service avatar. Customer-claimed transaction success and uploaded asset UUIDs are never payment proof. Incoming payment transaction IDs and service event IDs are independently deduplicated.

Payments use ordinary grid transfers to the dedicated avatar with an `AELO-…` order reference. The recipient, payer, amount, reference and quote expiry must all match. Unexpected or late payments remain `review_required` in audit/receipt storage for owner reconciliation. The integration cannot reconstruct missed offline grid receipts automatically. Keep the service online; reconcile transaction history manually after outages. Do not replay guessed payment data.

Creator net amounts are payables recorded by the backend. Outgoing creator payouts and refunds remain owner-operated Second Life transfers recorded through the existing admin tools. No unattended payout or debit authorization is added. A revoked entitlement is removed by the existing admin revoke action; it does not itself send a monetary refund.

## Backend and API requirements

The implementation is in `Decoration-Shop/shop_sessions.py` and `shop_orders.py`, routed by `server.py`. The machine-readable contract is `Decoration-Shop/shop-api-v1.openapi.json`; the earlier design and rationale are in `SHOP_CONNECTIONS_TRANSPARENCY_PLAN_0_83.md`.

Use one backend process with the existing SQLite lock/transaction behavior and durable volumes. The existing Dockerfile uses one Gunicorn worker with four threads. Use a shared transactional store/queue before scaling to multiple workers/hosts. Restrict service/operator credentials to the backend and dedicated instance; regular user sessions cannot post receipt events, change rates, approve stores or grant ownership.

| Endpoint | Authentication and behavior |
| --- | --- |
| GET `/v1/capabilities` | Public service availability and terms version. |
| POST `/v1/auth/device` | Public, rate-limited, exact-avatar and S256-bound, 10-minute challenge. |
| POST `/v1/auth/token` | Device secret + verifier; minimum 5-second polling, pending/slow-down/single-use success. |
| POST `/v1/auth/browser` | Customer bearer token → Secure, HttpOnly, SameSite cookie + CSRF value. |
| POST `/v1/auth/revoke` | Customer; revoke the linked native/browser session family. |
| GET `/v1/catalog` | Public, 64 items/page; query/category/creator/price filters. Native cache contains public data only. |
| GET `/v1/me/entitlements` | Customer; full authoritative snapshot and revision. |
| GET `/v1/me/orders` | Customer; latest 50 order/receipt records scoped to that avatar. |
| POST `/v1/orders`, GET `/v1/orders/{id}` | Customer; authoritative price, frozen commission, idempotent request ID, scoped polling. |
| POST `/v1/creator/register`, `/v1/creator/terms` | Customer; disclosed terms, pending store approval, renewed consent when rates change. |
| POST `/v1/uploads/prepare`, GET `/v1/uploads/{id}`, POST `/v1/uploads/{id}/grid` | Authorized customer/creator; normalized artwork, fee classification, resumable stock-grid-then-listing flow. |
| GET `/v1/service/status`, POST `/v1/service/events` | Separate service bearer credential; heartbeat, exact-avatar link approval, verified grid payment receipts. |

Private browser mutations retain the existing CSRF and origin checks. The creator dashboard also uses existing `/creator/me`, `/creator/product`, `/creator/payout-request`, `/shop/session` and one-use `/shop/handoff` / `/verify/exchange` routes. Owner administration retains its independent authorization. Public `/assets/{sha256}.png` artwork is normalized and content-addressed; the native upload bridge verifies the downloaded hash and decodes within grid texture limits.

All new error responses use `{ "error": { "code": "…", "message": "…" } }`. Typical statuses: 400 schema/payment data, 401 expired customer session, 403 permission/terms/proof, 404 scoped resource missing, 409 conflicting idempotency/transaction/stage, 410 expired device proof, 413 oversized image, 429 retry limit, 503 service offline. Invalid public link events are successful acknowledgements with `status: "rejected"`, not ownership grants. Payments without an exact match acknowledge `status: "review_required"`. These cases must remain visible to operator reconciliation.

Order creation and service fulfillment run inside database transactions. Price, fee classification, store permissions and commission never come from client assertions. Keep audit/event/payment/stage records for reconciliation; archive them deliberately rather than deleting unresolved charges. New upload stages freeze the listing fee. Grid references are inventory metadata, not cryptographic proof that a grid upload charge occurred. Actual grid inventory delivery and charges come from the standard `NewFileAgentInventory` capability.

## Implementation files

New native modules: `llaurexashopapi`, `llaurexashopaccount`, `llaurexashopcredentials` (plus `llaurexashopcredentials_mac.mm`), `llaurexashopservice`, `llaurexashopupload`, `llaurexavisibility` and `llaurexavisibilitypolicy`. New XUI covers onboarding, account Preferences, cost review, upload stage, details, receipts and visibility categories.

Integration points: native shop, viewer idle/logout, incoming IM and money receipt handlers, toolbar reminder, floater registry, native camera focus/picking, rigged attachment picking, Snapshot/Flycam synchronization, standard resource uploads, bulk mesh confirmation, settings/menu/notifications and CMake. `lltoolfocus.cpp`, `llspatialpartition.cpp` and `llviewermenufile.cpp` are delivered as guarded upstream overlays. Existing source hashes remain accepted as migration baselines; unexpected upstream changes stop preparation rather than being overwritten.

## Validation and post-build checklist

Automated checks use temporary databases and loopback browser fixtures only. They do not contact Railway, touch the default development database, send IMs, transfer L$, upload grid assets or build the viewer.

- Backend fixtures: wrong-avatar/PKCE/expired proof, token revocation and paired browser sessions, customer/service separation, server price authorization, offline checkout, duplicate/conflicting transaction receipts, unmatched payments, commission freeze/renewed terms, Owned revocation, staged upload isolation/recovery and preserved legacy credits.
- Native source harnesses: empty scene and each render category, nested render-mask restoration, shadow/reflection passes, parent/attachment exclusions, terrain selection, Alt/flycam input policy, existing camera/mesh/shop/RP/sticker regressions, XUI bounds/collisions at 1080p and 4K logical scale.
- Browser fixtures: 2,400 catalogue items, two-preview concurrency cap, debounce, card reuse, private-item logout clearing, creator draft preservation, appearance toggle and 1080p/4K creator layouts. New account-link fixtures verify PKCE/pending approval and token storage boundaries.
- Windows real-SDK syntax-only checks cover new C++ modules and core integration points. No object/link step is performed. macOS Keychain uses the modern LocalAuthentication context and links Security/Foundation/LocalAuthentication; an actual Xcode compile/runtime check remains required.

After your build, check these in-world on both Windows and Mac:

1. Guest → Maybe later → browse → Connect/Create; correct avatar proof, expired code, service offline, disconnect/switch/relog, locked/unavailable vault, quiet reminder dot. Reject an unsolicited website code.
2. Buy exactly once; correct payee/reference/amount, insufficient funds/Buy L$, offline after send, service restart, delayed/wrong/duplicate receipt. All grids/details/My Items must update only after backend verification. Purchase on another device and wait for the poll; revoke and verify removal.
3. Static/animated upload fees, permitted personal listing exemption, actual grid charge and returned balance, Cancel before send, warning threshold disabled/enabled, fee change, failed/uncertain grid response, paid-grid/failed-listing recovery. Resume the same stage without paying either charge twice. Confirm bulk-mesh queue/session/quote guards remain active.
4. Toggle transparency with nothing checked: no sky, terrain, water, objects, avatars or particles. Choose each category; keep/exclude self/others/rigged attachments/linksets. Check selected-object auto-add off/on. Capture an empty PNG and selected-subject PNG and inspect alpha in an image editor. Restore the world, close/reopen Snapshot, relog and restart after a forced close.
5. Alt-click/drag own avatar and objects with RP off/on, visibility off/on, shop open/closed, empty overlay regions, camera constraints off/on and flycam off/on. Check normal mouse capture, keyboard typing, focus loss and controller isolation.
6. Resize/scale through 1920×1080 and 3840×2160 at 100%/200%; inspect long labels, scroll content, cost dialogs, status badges, details and receipts. Compare frame timing with features off/on in a busy region; automated source tests do not measure live FPS.

Source preparation/export and local repository sync are checked separately from a viewer build. Use the updated local Mac repository for your next GitHub run; rerunning an old commit does not include this update.
