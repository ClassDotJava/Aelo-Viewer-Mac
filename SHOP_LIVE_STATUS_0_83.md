# Live shop setup · 8 November 2026

Both Railway services are deployed from GitHub revision
`54ce263ff132da59084458d8d1ccb085f1390d85`.

- Website: https://decoration-shop-production-94e1.up.railway.app/shop
- Hosted receiving avatar: **AurexaViewer**, `d4148ea9-a46b-4fb1-80bc-6e53444d007f`.
- Operator/commission recipient: `c9830f5f-080f-4de1-b9ad-8ce5d71f854e`.
- Private payout object: `69c94843-8d0f-2912-9a90-8f547376bc67`, owned by AurexaViewer.
- Hosted start location: **last**. SL uses the account's last saved location.
- Separate worker volume: `/data`, with receipt storage in `/data/outbox`.
- One worker replica, sleeping disabled, intake fencing enabled.
- Payout terminal authenticated and reporting debit permission and ready status.
- Existing shop database, artwork, ownership, stores and rate settings preserved.

## Normal operation

Customers browse, link accounts and purchase through the viewer or website. The
hosted avatar verifies account-link IMs and incoming payment receipts. The private
object pays the configured creator/operator shares. Operator and creator desktop
viewers can be offline; the receiving avatar remains online on Railway.

Keep the object rezzed on reliable script-enabled land. Do not delete its saved
linkset data, distribute its private script or group-deed/change its owner. The
configured dispatch limits are L$10,000 per transfer and L$50,000 per UTC day.
Existing listing fees and commission settings were preserved.

Do not log AurexaViewer into another viewer while the hosted worker is enabled.
For maintenance, stop/disable the worker first, use the account, log it out, then
restart the worker. Desktop Aelo Shop Service Mode is separate and can stay off.

The private installation script is at
`C:\Users\ethan\Desktop\Aelo-Private-Shop-Setup\shop-payout-terminal.lsl`.
It contains a private terminal credential. It was not committed to GitHub.

## Verification and recovery

Live checks confirmed successful deployments, worker readiness, authenticated
terminal readiness, and public linking/payment availability. The backend's fenced
lease acquire/release was checked without sending a heartbeat or fake payment.
The Docker build ran the isolated service fixtures. Native viewer source and its
manifest were unchanged; no viewer was built.

No real purchase, creator payout or operator transfer was initiated as a test.
Make a small ordinary purchase to check the complete payment/entitlement/split flow
against actual SL transaction history. Unknown outgoing results must be reconciled
before retrying; never invent a grid transaction UUID.

Production backups are retained privately on the existing website volume:

- `/data/backups/pre-hosted-avatar-20261108-173919.sqlite3`
- `/data/backups/pre-hosted-avatar-art-20261108-173919.tar.gz`

One obsolete unpaid quote addressed to the previous receiving account was expired
during the account switch. Paid orders and entitlement records were not reset.

Use the owner Sales & payouts page to inspect terminal status and queued/confirmed
shares. A stale avatar or terminal heartbeat closes new checkout automatically.
The deployment metadata (no credential values) is recorded in
`build-work/railway-deployment-083.json`.
