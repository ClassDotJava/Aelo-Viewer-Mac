# Viewer checkout with background payouts · 0.83

Implemented in source; deployment and the one-time in-world setup are separate. This update
changes the website/backend and adds a private LSL script. Viewer C++ and the source
manifest are unchanged; buyers do not need a viewer rebuild for these payout changes.
An actual Second Life script compile and grid payment test remain required.

## Customer experience

Customers browse, connect, authorize payment, get receipts and unlock ownership inside
Aelo as before. No terminal visit, teleport, touch, manual terminal Pay dialog or
terminal verification code is part of checkout.

The confirmed arrangement has three parts:

1. Railway runs the existing shop backend and persistent database/artwork volume.
2. A separate headless Railway service keeps the dedicated receiving avatar logged
   into SL. It verifies incoming payments and account-link IMs. Follow
   [Railway avatar setup](SHOP_AVATAR_RAILWAY_0_83.md); no hosted desktop is required.
3. One private, rezzed background terminal sends outgoing shares. It belongs to the
   **same receiving service avatar**, so it can pay from the account that received L$.

Your personal operator account and creators may be offline. The receiving service
avatar still needs its hosted session online. Railway's existing Python service alone
does not log an avatar into SL; the new `avatar-service` runs separately alongside it.

## Routing

| Verified purchase | Creator receives | Operator receives |
|---|---|---|
| Creator-store sale | Gross minus frozen commission | Frozen commission |
| Aurexa catalogue sale | None | Full selling price |
| Shop upload/listing fee | None | Full listing fee |
| Linden Lab asset-upload charge | Not routed here | Charged by the grid, not paid to the operator |

Commission uses the existing whole-L$ rounding. Example: L$100 at 10% creates a L$90
creator job and L$10 operator job. Jobs are created atomically with a verified incoming
receipt, never a buyer's claimed success. Recipients, commission, source account and
terminal identity are frozen with the quote. Repeated receipt acknowledgements do not
create another payout. Old manual quotes/earnings are not backfilled automatically.
The old per-product vendor flow is not converted to this receiving account; retire
old sales vendors and use the current in-viewer checkout for automatic disbursements.

If a recipient is already the receiving account, that amount is marked **retained**;
no self-payment or invented grid transaction is created. Creator earnings become
**paid** after successful grid confirmation or an explicit owner reconciliation.
Queued and unknown transfers remain reserved against overlapping manual payouts.

## One-time operator setup

Back up the production database and artwork volume, then deploy the matching contents
of `Decoration-Shop/Decoration-Shop`. Do not replace it with an older folder.

Keep existing `OWNER_UUID`, `ADMIN_TOKEN`, `KIOSK_SECRET`, `SHOP_DB`, HTTPS
`SHOP_PUBLIC_URL`, `SHOP_SERVICE_AVATAR_UUID` and `SHOP_SERVICE_TOKEN` settings.
`OWNER_UUID` is your operator/commission recipient; the service avatar is the receiving
account. Neither backend nor terminal should receive that avatar's SL password.

Add these Railway environment variables:

| Name | Value |
|---|---|
| `SHOP_TERMINAL_ENABLED` | Start with `0`; switch to `1` after provisioning |
| `SHOP_TERMINAL_SECRET` | Separate random URL-safe secret, 32–256 characters; do not reuse admin, kiosk or service tokens |
| `SHOP_TERMINAL_OBJECT_UUID` | UUID of the permanent root object |
| `SHOP_TERMINAL_MAX_TRANSFER` | Maximum outgoing transfer in whole L$; default `10000` |
| `SHOP_TERMINAL_DAILY_LIMIT` | Daily UTC dispatch budget in whole L$; default `50000` |

1. Sign into the receiving service avatar for initial setup. Rez a permanent object
   on reliable script-enabled land. Keep it owned by that avatar; do not group-deed it.
   Copy its root object UUID into the Railway setting above.
2. In **Owner & Staff Studio → Sales & payouts → Background payout terminal**, choose
   **Download private payout script**. Paste it into the object's root prim and save.
   The download fills in the HTTPS shop origin, private terminal credential and per-
   transfer ceiling. Keep this script private/no-mod; never distribute it to creators.
3. Grant the script's debit permission. Only the terminal owner grants this; customers
   never grant debit permission to the terminal. The script has no customer purchase
   menu and does not accept incoming object payments.
4. Log the service avatar out of the setup computer, then enable the separate headless
   Railway worker using [the avatar setup guide](SHOP_AVATAR_RAILWAY_0_83.md). It needs
   a private receipt volume and matching intake token. Do not log the same avatar into
   a second viewer and disconnect the hosted instance.
5. Set `SHOP_TERMINAL_ENABLED=1` and redeploy/restart the backend configuration. The
   script retries its heartbeat. Check that the terminal is **ready** and the hosted
   avatar service is online before opening purchases.
6. Test with a different buyer avatar. Verify payer, gross receipt, entitlement,
   creator amount, commission and actual outgoing SL transaction IDs. Check a creator
   sale, an Aurexa sale and a listing fee before opening normal sales.

Once ready, normal payouts are automatic. If you raise the per-transfer limit, download
and install the matching script ceiling after reconciling pending work. New prices
above the transfer ceiling are rejected before payment. The daily budget can defer
outgoing jobs until the next UTC day without marking them paid.

## Failure and recovery

- Terminal heartbeat expires after 90 seconds, or missing debit permission/pause:
  new checkout stops; account linking and browsing can remain available while the
  receiving service is online. Previously paid receipts still create durable jobs.
- A definite failure such as insufficient funds stays **failed** until the owner
  resolves the cause and chooses retry. It is not reported as paid.
- A lost grid result or script reset around dispatch becomes **needs reconciliation**.
  It is never leased back or transferred again automatically. A backend response lost
  before dispatch can be recovered using the same saved attempt identifier.
- Use the owner terminal table and reconciliation form. Check the exact source,
  recipient, amount and grid history before recording a completed transaction or
  explicitly confirming that no transfer occurred. Pause payouts before manually
  settling an undispatched queued/failed job.
- Do not clear linkset data, delete unresolved jobs, guess transaction UUIDs or retry an
  unknown transfer blindly. A backend write and grid transfer are not one atomic action.
- To retire/replace a terminal, pause, reconcile its claimed work and settle remaining
  frozen jobs before switching the pinned object/source identity. New purchases must
  not silently move money out of a different receiving account.
- Owner/staff approval of stores and artwork remains separate from the money executor.

## API and validation

Private terminal routes: POST `/v1/terminal/heartbeat`, `/claim`, `/result`, `/status`.
They require a separate bearer credential plus the pinned Production object and owner.
Owner-only routes: GET/POST `/admin/terminal`, POST `/admin/terminal-script`.
Customer, manager and moderator sessions cannot command payouts or download secrets.

The executor uses [llTransferLindenDollars](https://wiki.secondlife.com/wiki/LlTransferLindenDollars)
and its actual asynchronous grid result. It persists intent before dispatch; uncertainty
stops that job rather than claiming exactly-once execution across a simulator crash.

Automated tests use temporary databases and isolated loopback browsers. They cover
verified intake, frozen splits/recipients, static and listing fees, retention, duplicate
receipts/results, lost replies, limits, paused/offline behavior, manual overlap, private
credentials, owner controls and text safety. The LSL ordering checks are source checks;
they do not replace compiling/saving the script and testing it in Second Life.

These fixtures never log into SL or send real money. Check your deployed service
and terminal status separately before enabling normal checkout.
