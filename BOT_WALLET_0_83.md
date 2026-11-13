# Hosted-avatar balance and owner payments · 0.83

Open the [owner website](https://decoration-shop-production-94e1.up.railway.app/admin),
sign in as the owner, choose **Bot & terminal**, and scroll to **AurexaViewer wallet**.
The displayed L$ belong to the hosted AurexaViewer account, not your personal desktop
avatar. This update changes the website and hosted service; no viewer rebuild is needed.

The balance comes from simulator MoneyBalanceReply messages. The service requests a
refresh about every fifteen seconds and the owner page refreshes about every ten.
The page shows the report time and marks offline/stale values as last known. Payments
require a report from the current fenced worker session less than 45 seconds old.

To pay an avatar:

1. Paste the recipient's avatar UUID, enter whole L$, and enter your payment reason.
2. Choose **Review payment** and check the exact UUID, amount and transaction memo.
3. Choose **Confirm and send L$…**. History first shows queued/awaiting receipt and
   shows Confirmed only after the successful simulator receipt is recorded.

The reason is included in the normal L$ transaction description, together with an
`AELO-WALLET-…` tracking reference. Reasons may use up to 160 UTF-8 bytes; emoji can
use several bytes per character. Newlines/control characters are rejected. The bot
checks the target through SL's avatar-name lookup before dispatch. Friends status and
the recipient being online are not required by this interface.

The payment review expires after two minutes. An approved payment must dispatch
within five minutes. You can cancel a queued payment before its worker claims it.
Managers, moderators, creators and customers cannot view or use the wallet controls.

Reserved shop payouts and unpaid creator earnings are excluded from the available
amount. New automatic payout dispatch pauses while an owner payment is unresolved;
intake can continue. Pending automatic transfers must settle before approving a manual
payment. Bot moves, reconnect and website offline requests are blocked during an
unresolved owner payment so it can retain its receipt connection. The hosting master
switch still takes precedence. Manual payments are independent of creator earnings;
use the normal automatic payouts to settle creator balances.

Default manual-payment limits are L$10,000 per transfer and L$50,000 per UTC day.
They can be changed with `SHOP_WALLET_MAX_TRANSFER` and `SHOP_WALLET_DAILY_LIMIT`
on the shop Railway service. These are separate from the terminal's automatic-payout
limits. The browser never gets SL login credentials, service tokens or debit permissions.

If a receipt does not arrive, the history changes to **needs reconciliation**. There
is no automatic resend. Check Second Life transaction history, then record the actual
transaction UUID if sent, or explicitly record a verified not-sent outcome with a note.
Those actions only reconcile the record. A new payment requires another review and
confirmation. A delayed matching simulator receipt remains authoritative and can
correct an earlier manual not-sent assessment. Keep the worker's saved journals intact.

The backend uses transactions, immutable reviewed payloads, one-use dispatch permits,
instance fencing, and durable pre-send journals. A timeout cannot establish whether
the grid accepted a payment, so uncertain outcomes retain their reservation.

Validation uses isolated Python databases, fake grid/HTTP worker scenarios, a compiled
worker against the pinned SDK, and browser fixtures at desktop/mobile sizes. Deployment
verification requests the real balance only; no real L$ transfer is made by the tests.

Protocol references: [MoneyTransferRequest](https://wiki.secondlife.com/wiki/MoneyTransferRequest)
and [MoneyBalanceReply](https://wiki.secondlife.com/wiki/MoneyBalanceReply). Runtime
SDK is LibreMetaverse 3.3.0 at upstream commit `7f1cbd11ff110edbe494f98f1a9ff3cbcc187d91`.
