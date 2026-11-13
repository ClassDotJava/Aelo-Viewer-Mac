# Railway shop avatar setup · 0.83.3

The new `avatar-service` is a small headless SL client. Railway can run this separate
service alongside your existing Decoration Shop. After setup and a successful live
connection test, your PC and the creators' PCs can be off. The dedicated shop account
remains logged into SL on the hosted service. Your personal account can be offline.

Customers still browse, connect and pay inside Aelo. The hosted avatar handles
account-link IMs and incoming payments; your permanent private in-world terminal
sends creator net shares, operator commission, full Aurexa-store sale amounts and
shop listing fees. Store/artwork approval remains an owner/staff action. Linden Lab's
separate actual asset-upload charge is paid to Linden Lab.

Source is tested with isolated fixtures. Deployment health checks do not prove a live
SL connection or payment flow; complete the operator setup and live checks below.

## 1. Update the existing shop repository

Use this Git repository on your computer:

`C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1\Decoration-Shop\Decoration-Shop`

It contains the website/backend and the new `avatar-service` subfolder. Commit/push
these changes using your normal GitHub workflow. Keep both services on the matching
revision. Do not upload the whole viewer folder or replace the existing Railway
website with the avatar service. No viewer rebuild is needed for this addition.

Back up the shop database/artwork first. Existing accounts, products, ownership,
rates and payout records are preserved; the backend adds lease/connection tables.

## 2. Prepare the receiving SL account

The receiving account is **AurexaViewer**, UUID `d4148ea9-a46b-4fb1-80bc-6e53444d007f`.
The operator/commission recipient remains `c9830f5f-080f-4de1-b9ad-8ce5d71f854e`.
Use that account's **login name**, not display name. A single-name account uses
`Resident` as its last name. Its UUID must match `SHOP_SERVICE_AVATAR_UUID` in both
services. The worker refuses to operate if the actual logged-in UUID differs.

Designate this account as a Scripted Agent in its Second Life account settings.
Review/accept the current SL terms yourself; `SL_ACCEPT_TOS=1` records your explicit
authorization for the automated login. Choose a reliable permitted home region where
bots are allowed. This service does not move around, solicit users or run commands.
See [Linden Lab's Scripted Agent policy](https://wiki.secondlife.com/wiki/Linden_Lab_Official:Scripted_Agent_Policy).

## 3. Create a second Railway service

In the **same Railway project**, add a new service from your existing shop GitHub
repository. Name it something recognizable such as **Aelo Shop Avatar**.

Set its settings:

| Setting | Value |
|---|---|
| Root Directory | `/avatar-service` |
| Config File override | Leave unset; the service settings are configured directly |
| Builder | Dockerfile |
| Start Command | Leave unset; use the Docker entrypoint |
| Volume | Create a **new private volume**, mounted at `/data` |
| Replicas | `1`, in one region |
| Serverless / sleeping | Off |
| Health check | `/health/live` |
| Shutdown/draining time | `20` seconds (also in config) |

Leave the existing Python website's root/build settings unchanged. Do not mount its
database volume into the new service. No public domain is required for the avatar
worker. A health endpoint can be checked through Railway's private network/SSH if
needed; it is not a storefront or an administration page.

The included config records the `/data` mount and deployment defaults. On current
Railway, configure the service settings above directly; its API no longer accepts a
legacy Config File override. Dockerfile detection selects the worker's Docker build.
See [monorepo deployment](https://docs.railway.com/deployments/monorepo). Volumes persist
worker receipts across restarts; see [Railway volumes](https://docs.railway.com/volumes).

## 4. Set private variables in the NEW avatar service

| Variable | What to enter |
|---|---|
| `AELO_BOT_ENABLED` | Start with `0` |
| `SHOP_PUBLIC_URL` | Existing shop's HTTPS origin, with no path or query |
| `SHOP_SERVICE_AVATAR_UUID` | Receiving account UUID above |
| `SHOP_SERVICE_TOKEN` | The same existing private service token as the Python shop |
| `SL_FIRST_NAME` | Receiving account's login first name |
| `SL_LAST_NAME` | Login last name, usually `Resident` |
| `SL_PASSWORD` | Receiving account's SL password, entered privately here |
| `SL_START_LOCATION` | `home` (or `last`) |
| `SL_ACCEPT_TOS` | `1` after you review/accept the current terms |
| `OUTBOX_PATH` | `/data/outbox` |
| `MAX_OUTBOX_EVENTS` | `2048` |

Railway provides `PORT`. The private service token must be 32–256 URL-safe letters,
digits, underscores or hyphens. Do not reuse the admin, kiosk or terminal secret.
Never commit these values, send the password to chat, put them in a public page,
or put the SL password in the Python shop, LSL script or buyer's viewer. The password
is used by this private worker to log into Linden Lab's official HTTPS login service.

Deployment with `AELO_BOT_ENABLED=0` should show `service_disabled`. It serves health
checks but makes no SL login. Docker builds run isolated fixtures, never a real login.

## 5. Switch intake from your desktop to Railway

1. Disable **shop service mode** in your desktop Aelo and log the receiving account
   out. Keep it logged out of all other viewers while Railway runs it.
2. In the **existing Python shop backend**, retain its existing `SHOP_SERVICE_TOKEN`,
   `SHOP_SERVICE_AVATAR_UUID`, `OWNER_UUID`, volume and other secrets. Add
   `SHOP_SERVICE_HEADLESS_ONLY=1`, and deploy the matching updated backend first.
   This fences off old desktop heartbeats/receipts; checkout stays unavailable until
   the new hosted client connects.
3. In **Aelo Shop Avatar**, change `AELO_BOT_ENABLED=1` and deploy. The worker first
   obtains the backend's exclusive 90-second lease, then logs into SL, verifies the
   account UUID and starts heartbeats. Lease acquisition alone never opens checkout.
4. Confirm logs show `service_starting` and then `grid_connected`. Check
   `/health/ready` for HTTP 200, or check the existing shop's `/v1/capabilities` for
   `linking_available: true`. `payments_available` also requires a ready payout terminal.
5. After a replacement deployment, allow the old lease up to 90 seconds to expire if
   it could not release cleanly. The worker waits and retries; do not start another
   desktop instance to work around the lock.

No desktop **Service Mode** setting is required for the headless worker. Do not add
SL login variables to the browser or distribute them to creators/customers.

## 6. Keep the private payout terminal running

Follow [the terminal guide](SHOP_TERMINAL_0_83.md) for the single background object.
It must be owned by the **same receiving account** that the headless worker logs in.
The object holds the owner's granted debit permission and remains rezzed on reliable
script-enabled land. It runs even when the owner is offline. Set
`SHOP_TERMINAL_ENABLED=1` only once the matching script/identity/secret are provisioned.

The viewer buyer pays the service avatar; the avatar receipt unlocks the purchase;
the object pays the creator/operator shares from that receiving account's balance.
No creator or customer touches or visits the object. If the operator recipient is
the receiving account itself, its amount is retained without a self-transfer.

## 7. Test before opening normal sales

Use a **different buyer account**; the receiving avatar cannot pay itself. First test
account linking. Then make a small real test purchase and verify the exact buyer,
amount, transaction, entitlement and outgoing creator/operator shares. Check an
Aurexa item, a creator item and a listing fee. Confirm pending/paid status against
SL transaction history. Leave the PC off for a subsequent test.

Live SL login, simulator UDP connectivity and payment callbacks on Railway remain
unverified until this step. If the host cannot maintain the simulator connection,
the worker keeps checkout closed; inspect hosting/account/network settings before
accepting sales. A successful Docker build or `/health/live` alone is not sufficient.

## Recovery

- A transient backend outage retains already observed receipts on the worker volume.
  Delivery retries use the same event/transaction IDs, so acknowledgements lost in
  transit cannot create duplicate ownership or payout jobs.
- Renewal failure stops the SL circuit before its lease expires. A lost grid circuit
  clears readiness and attempts to mark intake offline. Reconnection uses backoff.
- Full/corrupt/unwritable outboxes stop intake. Inspect/back up the private volume;
  never clear receipt files or delete identity records as a quick fix.
- Payments received while the avatar was offline, or before a crash reached durable
  storage, cannot be reconstructed by this worker. Status expires to close checkout,
  but an in-flight or direct payment can still arrive. Reconcile against actual SL
  history before issuing any refund or entitlement; do not invent a receipt.
- A terminal transfer with an uncertain result remains **needs reconciliation**.
  Check actual grid history using the existing owner controls before retrying.
- To return to desktop intake: disable/stop the hosted worker, wait for its shutdown,
  then set backend `SHOP_SERVICE_HEADLESS_ONLY=0` and re-enable the desktop service.
  Preserve the outbox; reconcile pending receipts before changing configurations.

Automated fixtures use fake grid sessions and temporary databases. They do not move
real money or replace the operator's in-world terminal setup and end-to-end checks.
