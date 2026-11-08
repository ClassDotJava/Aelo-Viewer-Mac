# Shop-avatar self-checkout · 0.83

The dedicated service avatar is the recipient of shop payments. Its receipt observer ignores incoming transactions whose source is that same avatar. A purchase attempted from that account therefore cannot validate the normal buyer-to-shop payment flow. The viewer's “payment requested once” status means that it submitted a request, not that the grid accepted it or the backend verified a receipt.

To test checkout, keep the dedicated shop avatar online with its service mode enabled and use a different buyer avatar for the purchase. Verification should then unlock the item on the buyer. To give the service avatar a decoration for its own use, use the existing owner grant tools; this is an audited grant rather than a paid purchase.

The viewer now rejects self-checkout before creating a quote and also checks the payee before showing or sending a payment. The backend returns a clear `409 self_purchase` error instead of creating or reusing a self-purchase order. Existing receipts, pending records and vault recovery markers are retained; this update does not mark an old attempt paid, grant an item automatically or submit any new payment.

Deploy the shop changes for the server guard. Build the updated viewer for the early native explanation. A normal checkout test using a separate buyer can be performed on the current compatible build while the service is online; these guards are not a requirement to perform that test.

Native callback fixtures cover the self-avatar preflight, direct payee validation and retention of old payment-recovery markers. Backend temporary-database fixtures cover new self-orders and pre-update pending self-orders, with no receipts or ownership grants created. No live payment, live database operation, viewer build or deployment was run during this repair.
