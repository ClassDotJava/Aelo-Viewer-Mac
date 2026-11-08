# Shop Buy request recovery · 0.83

Buy now checks the dedicated payment service before requesting an order. An offline service displays a clear native alert and does not open a payment dialog or send money. A public check during this repair found the live website healthy and the correct service-avatar UUID configured, but `payments_available` and `linking_available` were both false. A healthy Railway website does not mean the dedicated avatar service is online.

The native HTTP client previously inherited five automatic retries for failed requests. It now makes one bounded attempt, advertises JSON explicitly, and preserves structured backend error messages from 5xx responses. Application-level catalogue, entitlement and receipt polling retain their own existing schedules.

A purchase quote also has a 45-second UI deadline. Timeout, invalid response, expired session, wrong avatar/item, or offline service clears that request and displays an error. Late replies from an abandoned attempt cannot open a payment dialog. Repeated Buy clicks reuse the active attempt rather than starting several quotes. No automatic payment is sent by these recovery paths.

When a valid quote is ready, status changes to reviewing the Pay/Cancel confirmation. Cancel clears that state. A missing confirmation template reports a mismatched viewer installation instead of silently waiting. Existing OS-vault payment recovery markers remain in place, so an already submitted order is watched for its receipt instead of paid again.

This native fix requires a new viewer build. The source and current Mac source repository have been updated; no viewer build, website deployment, live order, payment or database change was performed during this repair.

For live purchases, run the dedicated service viewer signed into `c9830f5f-080f-4de1-b9ad-8ce5d71f854e`, with service mode enabled and the matching private `SHOP_SERVICE_TOKEN` saved to that operator computer's OS vault. Keep the private credential out of chat. See [the service setup guide](SHOP_WEBSITE_AND_ACCOUNT_FIX_0_83.md). `/v1/capabilities` should report `payments_available: true` before purchases are offered.

Validation uses the actual production HTTP/Buy/payment callbacks with queued fixture responses, a controlled clock, a notification stub and a payment counter. It covers success, 503/502 errors, malformed replies, exceptions, timeout, late responses, duplicate clicks, Cancel, missing UI, quote expiry, insufficient balance and failed recovery storage. These fixtures never connect to the grid or send a real payment. The two changed C++ units also pass real Windows SDK syntax checks; this is not a complete viewer build or an in-world payment test.
