# Shop connections, direct payments and visibility · implementation plan

Decisions: dedicated always-online shop avatar integration; grid upload cost and shop listing charge are separate and shown together before continuing. Source changes only: no viewer build, production deployment, actual payment, upload or outbound message is performed during implementation.

## Root cause before changing upload code

`Decoration-Shop/marketplace.py::upload` authorizes uploads against `creator_credits`, subtracts a configured listing fee and reports that ledger's balance. `marketplace.js` displays/funds that balance. `/creator/funding` and the native shop checkout require a recently registered, locally loaded vendor object. None of this invokes `NewFileAgentInventory` or deducts the simulator's texture-upload charge. It is a prepaid shop listing system, not the stock grid upload mechanism. Replacing it requires both an actual grid upload and an independently verified merchant payment. Merely renaming credits or reducing the displayed L$ balance would not fix it.

Existing credit and sale records must be preserved. Vendorless mode stops new credit funding and uses per-listing orders; legacy balances remain visible for owner reconciliation. A completed grid upload cannot be rolled back by a failed website request: the UI must report each stage accurately and offer safe resume instead of pretending both charges were atomic.

## Architecture and files

New native modules in `source/indra/newview/`:

- `llaurexashopapi.h/.cpp`: HTTPS client, validated same-origin API, bounded responses, asynchronous requests, cached catalogue and retry policy.
- `llaurexashopcredentials.h/.cpp`: Windows Credential Manager and macOS Keychain, scoped to website origin plus avatar. Other platforms use memory-only sessions when no OS vault integration is available. Migrate shop tokens out of the old protected-data store only after a successful vault write; do not migrate unrelated viewer login credentials.
- `llaurexashopaccount.h/.cpp`: first-run welcome, passwordless shop-account linking, device-code polling, linked identity, disconnect/switch, entitlement synchronization and reminder state.
- `llaurexashopservice.h/.cpp`: explicitly enabled service-account mode. It observes standard incoming IM and trusted grid money notifications on the configured service avatar, reports verified events using a separate operator token, and sends bounded backend-requested link acknowledgements. Customer sessions cannot invoke service endpoints. No automated outgoing payments/payouts.
- `llaurexashopupload.h/.cpp`: listing preparation, native grid upload, separate fee breakdown/confirmation, balance refresh and resumable listing payment/finalization. Use stock grid capabilities and inventory permissions; do not invent an upload price.
- `llaurexavisibility.h/.cpp`: local, session-only category/subject allow-list, render-mask scope, reset and input policy, shared by Snapshot Studio and normal/RP camera operation.

New backend modules `Decoration-Shop/shop_sessions.py` and `shop_orders.py` hold device challenges, secure sessions, idempotent direct-payment orders, receipt verification, entitlements and upload stages. New website link page and native welcome/preferences XUI cover onboarding; new focused native/backend tests cover the protocols and visibility policies.

Existing files: `llaurexashop.cpp/.h`, `llaurexastickers.cpp`, `llappviewer.cpp`, `llviewermessage.cpp`, `llviewerwindow.cpp`, `llviewerfloaterreg.cpp`, `llaelophotostudio.cpp/.h`, `llaeloflycam.cpp`, existing render hooks in `pipeline.cpp`/`llviewerdisplay.cpp` and relevant avatar draw paths only if necessary, `CMakeLists.txt`, settings/commands/menu/notifications XML, shop/Preferences/Snapshot XUI, `viewer_manifest.py`, `source-lock.json`, `package_aurexa.py`, Mac workflow/docs; backend `server.py`, `marketplace.py`, `marketplace.js/.html/.css`, owner UI and isolated test fixtures. Additional stock upload source is delivered as a guarded overlay only if a stock callback hook is needed.

The existing native shop remains the primary browse/search/detail/Owned surface; the creator website remains the upload/listing dashboard. Embedded web content is limited to account linking and browser-only actions. Prices and entitlements are authorized by the backend. Digital decorations unlock in the decoration grid. Inventory delivery/Rez controls appear only for an actual inventory-delivery item, and use ordinary parcel/object permissions; UI stickers are not world objects.

## API contract

All `/v1` endpoints are same-origin HTTPS, JSON, with bounded payloads and structured errors. Customer private endpoints use `Authorization: Bearer <per-user-token>`. Service endpoints use a separate operator credential and check the configured service avatar. SL login passwords and simulator session IDs never go to the shop. Device tokens are PKCE-bound and challenge approval requires an IM received from the exact requested avatar by the service avatar.

| Method and endpoint | Request | Response / state |
| --- | --- | --- |
| GET `/v1/capabilities` | public | `{version:1, service_avatar, linking_available, payments_available, verification_uri, currency:"L$"}`; unavailable service disables charge/link actions clearly |
| POST `/v1/auth/device` | `{avatar, mode:"link"\|"create", code_challenge, code_challenge_method:"S256"}` | `{device_code,user_code,verification_uri,service_avatar,expires_in,interval}`; device secret never placed in a URL |
| POST `/v1/auth/token` | `{device_code,code_verifier}` | pending/slow-down/expired, or `{access_token,token_type:"Bearer",avatar,expires_in}` after exact-avatar proof |
| POST `/v1/auth/revoke` | authenticated | revoke the current token and clear vault data locally |
| GET `/v1/catalog` | optional `q,kind,creator,min_price,max_price,cursor,limit` | `{version,items:[{id,name,kind,creator,price,currency,preview,delivery}],next_cursor}`; cursor/limit bounded |
| GET `/v1/me/entitlements` | authenticated; optional revision | `{avatar,revision,owned,purchased,equipped,...}`; includes revocations/refunds through authoritative snapshots |
| POST `/v1/orders` | `{item,request_id}` | `{id,item,avatar,amount,payee,reference,expires_at,status,receipt?}`; frozen server price/commission/terms; repeated ID is idempotent |
| GET `/v1/orders/{id}` | authenticated owner of order | pending/fulfilled/expired, receipt and updated entitlements only after verified payment |
| POST `/v1/uploads/prepare` | authenticated creator, existing normalized image/listing fields plus `request_id` | staged normalized listing, actual shop fee/animation classification and resumable stage; no charge on quote |
| POST `/v1/uploads/{id}/grid` | `{grid_asset,inventory_item}` after native capability success | record references and advance stage; client references are not treated as proof of payment or ownership |
| POST `/v1/service/events` | service-only `{event_id,service_avatar,type:"link"\|"payment",...}` | idempotent acknowledgement. Link: `{sender,code}`. Payment: `{transaction_id,source,destination,amount,reference,success}`. Wrong payer/payee/amount/reference cannot fulfill an order |
| GET `/v1/service/status` | service-only heartbeat | heartbeat acknowledgement; no customer tokens or SL credentials |

Successful order receipt: `{id,status:"fulfilled",currency:"L$",gross,commission_bps,commission,creator_payout,item,avatar,transaction_id}`. Integer L$ amounts; commission rounding and creator settlement are backend-only. Creator registration requires accepting versioned terms disclosing commission, and the creator dashboard shows gross, percentage, platform amount and net. Preserve the configured owner percentage; do not put a new rate in C++.

Error envelope: `{error:{code,message,retry_after?},request_id?}`. HTTP 400 invalid schema, 401 missing/expired session, 403 wrong avatar/permission/terms, 404 unavailable resource, 409 stale quote/reused ID/conflicting stage, 410 expired device/order, 413 oversized upload, 429 throttled, 503 service offline. Device polling uses `authorization_pending` and `slow_down` with a minimum interval and deadline. Network uncertainty never causes an automatic duplicate payment. Trusted service callbacks are distinct from customer requests: a customer's claimed transaction success is never sufficient to unlock an item.

## Phases

1. OS credentials, welcome/Maybe later, passwordless device link and account Preferences. Website account creation is avatar-based; it does not create or change a Second Life account.
2. Native REST catalogue/detail filters and bounded cache. Anonymous users browse; Buy shows Connect to buy. Disk cache contains public catalogue data only, never tokens or authoritative cached ownership.
3. Standard direct L$ transfers to the service avatar, verified incoming receipts, immediate fulfillment/Owned update and 30-second entitlement refresh while logged in. Backoff on failures, pause unnecessary UI polling while hidden, invalidate on avatar/origin changes.
4. Creator terms and server commission disclosure. No automated payout authorization is added.
5. Stage uploads, show actual grid and shop charges separately, current/estimated balance after both, insufficient-balance Buy L$ action and opt-in confirmation threshold defaulting off. Perform grid upload via native capability, then the shop listing payment/finalization. Retain recovery state for successful grid upload plus pending listing so retries do not upload/charge the grid again.
6. Transparency starts with an empty visible set and a clean checkerboard; My avatar and other categories are explicit choices. Keep/exclude people/linksets/attachments independently. Category flags include sky, terrain, water and particles. Optional auto-add of selected/placed owned decorations. Hotkey and highlighted state; one-click reversal, logout/reset cleanup, no object or simulator mutation. Refresh affected render batches only when visibility changes; no per-frame world scans.
7. Route Alt-click/drag through the stock camera tool when flycam is off, including own avatar and transparent/empty custom overlay areas. Flycam wins while explicitly enabled; modifier clicks never activate object assignment/decoration placement. Restore normal input/capture on exit, focus loss and relog.
8. Type checks, portable policy/security/receipt tests, 1080p/4K geometry checks, source manifest/guarded overlays and local repository sync. No viewer build or deployment.

## Backend/operator requirements

Provision a dedicated SL service avatar, its UUID and a high-entropy operator token. Run an explicitly enabled service instance logged into that avatar; customer viewers never contain that token. Use the native viewer's standard SL login locally; the website never receives the SL password. Only events received by that trusted service are posted to the backend. Heartbeat expiry disables new payment quotes. Persist idempotent event/order records and recover pending events after restart; record unexpected/late/duplicate payments for owner reconciliation rather than gifting unrelated products. Existing vendor records and credits remain intact for migration/audit.

The ordinary user API cannot credit funds, fabricate verified events, change price/commission, grant creator privileges or claim another avatar. Admin operations retain existing access checks. TLS certificate verification stays enabled, redirect destinations are constrained, and account/origin generations reject late callbacks. Never put access/operator tokens in query strings, browser localStorage, ordinary settings XML, logs or catalogue caches.

## Test checklist

- Device code expiry/reuse, wrong-avatar IM, guessed UUID, PKCE mismatch, stolen/public code without device verifier, unknown/expired service token, service offline, cancel/Maybe later, disconnect/revoke, relog/account switch, vault unavailable, public browsing offline.
- Price/commission tampering, wrong payer/payee/reference/amount, duplicate and late receipts, callback replay, simultaneous orders, uncertain network after payment, failed/refunded entitlements and website purchases on another device. Failed or pending payment never marks Owned; successful fulfillment updates all views.
- Static/animated fees, personal listing exemptions versus non-waivable actual grid charge, zero-fee grid entitlements, insufficient balance, Cancel, confirmation threshold off by default, failed grid upload, paid grid plus failed listing, resume without re-upload/re-payment, quoted price changes and legacy-credit preservation.
- Empty scene with transparency on; each category independently; rigged attachments, particles, terrain/water/sky, selected object/linkset, shadows/reflection passes and exported PNG alpha. Toggle restoration, relog/crash-default reset, explicit keep/exclude and opt-in auto-add.
- Alt-click own avatar/object and drag with RP on/off, transparency on/off, decoration grid open/closed, transparent UI regions, constraints on/off, flycam on/off and focus loss. No action should be sent to the simulator merely to hide/show a local subject.
- Scrollable UI and long text at 1920×1080 and 3840×2160/200% scale; status badges and dialogs must not overlap. An actual in-world Windows/Mac run remains necessary after the user's build.

References: [TPV Policy](https://go.secondlife.com/corporate/third-party-viewers), [MoneyTransferRequest](https://wiki.secondlife.com/wiki/MoneyTransferRequest), [MoneyBalanceReply](https://wiki.secondlife.com/wiki/MoneyBalanceReply), [NewFileAgentInventory](https://wiki.secondlife.com/wiki/NewFileAgentInventory). The capability/protocol source shipped with the pinned viewer is the implementation authority; a stock upload charge and a merchant listing payment have different recipients and verification paths.

## Delivered contracts and operator guide

See `SHOP_CONNECTIONS_AND_TRANSPARENCY_0_83.md` for the implemented setup and manual post-build checklist and `Decoration-Shop/shop-api-v1.openapi.json` for JSON request/response schemas. Additional implemented routes are GET `/v1/me/orders`, GET `/v1/uploads/{id}`, POST `/v1/auth/browser`, POST `/v1/creator/register` and POST `/v1/creator/terms`. Native and paired website sessions revoke together. Invalid public proof events are acknowledged as rejected; unmatched payments are acknowledged for review. No outgoing payout job is implemented.

Additional isolated platform/UI files: `llaurexashopcredentials_mac.mm`, `floater_aurexa_upload_costs.xml`, `floater_aurexa_shop_receipt.xml`; existing native integration files include `llagentcamera.cpp`, `lltoolbar.cpp`, `llaelobulkmesh.cpp` and `llvoavatar.cpp`. Upstream camera/picking/upload files are `lltoolfocus.cpp`, `llspatialpartition.cpp`, `llviewermenufile.cpp`. The standalone Mac Keychain helper uses LocalAuthentication, avoiding deprecated authentication-UI constants.
