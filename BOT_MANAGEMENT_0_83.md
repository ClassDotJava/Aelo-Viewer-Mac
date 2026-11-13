# Website bot and terminal controls · 0.83

Sign into `/admin` as the owner and open **Bot & terminal**. Managers, moderators,
creators and customers cannot use these controls. SL login credentials remain in the
Railway worker's private environment and are never returned to the browser.

## Avatar

- View the avatar's current region/coordinates and recent command results.
- View its reported L$ balance and send owner-approved avatar payments with a custom
  reason in **AurexaViewer wallet**. See [wallet controls](BOT_WALLET_0_83.md).
- Bring the hosted avatar online, take it offline, or reconnect it. Taking it offline
  closes new linking and checkout; the Railway process stays available to receive the
  website's next online request.
- Teleport to a region and X/Y/Z or paste a Second Life map link. Go home is also
  available. New checkout pauses during a teleport or reconnect.
- Save named destinations and choose **last**, **home**, or a saved/custom location for
  the next login. Reconnect to apply a changed login location immediately.

The Railway `AELO_BOT_ENABLED` flag remains a master switch. Website controls do not
override an operator who disabled or stopped the worker at the hosting layer.

## Terminal

For the original terminal, first choose **Update terminal integration**. The bot visits
the terminal, verifies its ownership and installed script against the trusted template,
and compiles the updated script in place. Existing linkset payout data is retained.
Only that known script may have its existing debit permission restored by the bot.
Other scripts and permission requests are never automatically approved.

Move inside the same region with the coordinate form. The object moves itself with
`llSetRegionPos`; parcel restrictions and physics can prevent movement. The website
reports the actual result instead of assuming the requested position was reached.

For another region, explicitly allow carrying the terminal and restoring its payout
permission. Choose land where AurexaViewer can enter, rez and run scripts. The workflow:

1. Blocks new payout dispatch/checkout and refuses to begin with unresolved transfers.
2. Quiesces the terminal and saves a one-time relocation identity in linkset data.
3. Takes the original object into the receiving account's inventory, preserving scripts
   and saved data, then teleports the bot and re-rezzes that inventory item.
4. Verifies the new object's authenticated nonce, owner, destination and debit status.
5. Registers its new UUID and forwards only undispatched jobs/late receipts to the
   same receiving account's replacement terminal. Completed transaction history remains
   attached to its original object and an audit record links the move.

The old environment UUID stays as an anchor; the active UUID is stored in the shop
database. Future moves and new quotes use the active UUID. Do not manually replace the
anchor or clear the redirect records to work around an incomplete operation.

An interrupted relocation requires **Resume safely**. The worker uses its persistent
journal and inventory identity; it does not blindly repeat a rez whose outcome is
unknown. If neither the original inventory item nor a verified replacement can be
found, inspect/recover the object before resuming normal sales. No invented receipt
or automatic retry of an uncertain money transfer is introduced by this workflow.

## Deployment and checks

Deploy the matching Python backend, website assets, trusted public LSL templates and
headless worker. A viewer rebuild is unnecessary. The original v1 public template is
retained solely to verify and upgrade the existing private terminal; it contains no
live credential. Downloaded/runtime scripts contain the private credential and stay
outside Git.

Backend fixtures use temporary databases and cover owner authorization, lease fencing,
coordinate validation, command idempotency, transfer blocking, nonce/owner/destination
proofs, permissions and UUID rebinding. Worker fixtures use fake HTTP/grid sessions.
Browser fixtures cover owner controls, explicit region-change consent, text safety and
desktop/mobile layouts. A real cross-region move needs an operator-selected destination;
fixtures do not imply that every parcel permits rezzing or that a real sale was tested.
