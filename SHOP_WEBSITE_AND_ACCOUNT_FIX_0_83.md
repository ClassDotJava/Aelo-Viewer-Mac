# Website storefront and account connection · 0.83

The website storefront is the main in-viewer Shop again. Its design, Discover, creator stores, collection, favorites, Creator Studio and light/dark toggle are retained. Purchases keep the website open while the normal viewer payment confirmation appears. The native collection grid is an explicit fallback through the footer or the advanced web-shop feature flag.

Connect/Create in the welcome window and Preferences now open the same website account flow used by the storefront. The current avatar UUID is filled in automatically inside Aelo. An unrelated ownership refresh no longer makes Connect silently return. The website shows progress immediately, validates missing UUIDs visibly, reports offline/older services, times out unreachable requests, and allows cancellation/retry.

## Normal account connection

1. Open Shop and choose Account, then Connect account or Create account. The welcome and Preferences buttons open this same page directly.
2. Click **Send verification from Aelo**, then approve the exact displayed code in the viewer. The native handler checks the current backend service identity before sending the proof IM.
3. Wait for verification, then click **Finish connecting in Aelo**. This explicit click exchanges a one-use handoff for the native token, stored in the OS vault. The shop returns to its website account/collection view with a separate HttpOnly browser session. No Second Life password is requested.

The private PKCE verifier and temporary access token stay in browser memory. Only the public avatar UUID and connection mode appear in the initial account-page URL. Native handoff codes are short-lived and single use. No private service credential is exposed to customers.

The website refreshes authoritative ownership every 30 seconds while visible. After a Buy click, it uses a bounded faster poll and updates the open product's Buy/Equip controls without rebuilding its artwork. Requests back off on failure and stop on page exit. Existing preview throttling and cached DOM cards remain in place.

The shop footer provides Open in browser, Reload website, an optional native collection and Connect/Create. API failures do not automatically switch the storefront back to the old grid. Native payment/status errors remain visible in that footer.

## Shop avatar configuration still required

The chosen public service avatar UUID is **c9830f5f-080f-4de1-b9ad-8ce5d71f854e**. It is now the native operator-field default and is included in the backend's non-secret `shop-service.json`. `SHOP_SERVICE_AVATAR_UUID` can override it when non-empty.

The public live capabilities check made during this repair reported an empty service avatar and both linking and payments unavailable. The source change is not a live deployment. Supplying a UUID does not turn on verification or make any payment.

For the service to work after deployment:

1. Set a private `SHOP_SERVICE_TOKEN` of 32–256 characters in the backend hosting environment. Keep it out of Git, URLs, website fields, logs and chat.
2. Run the dedicated service viewer logged into that avatar. In Preferences → Shop Account, check the matching service-avatar UUID, enable dedicated service mode, save the same private credential to that computer's OS vault, and inspect service status.
3. The viewer's authenticated heartbeat must reach the backend. Until that is working, Connect/Create clearly report that the account service is offline. Public browsing stays available.

No vendor object is required. Automatic creator payouts remain a separate pending change, as requested; this update does not add outgoing payouts or alter balances, fees, credits or purchases.

## Applying the update

- Deploy the updated local shop repository, including `link.html`, `link.js`, `marketplace.html`, `marketplace.js`, `shop_sessions.py` and `shop-service.json`.
- Build the viewer from the updated source for the welcome-button routing, website-first navigation, footer actions and proof-handler fixes. No viewer build, push or deployment was performed here.
- Complete the service configuration above. Browser/native syntax and fixture checks cannot substitute for an online shop avatar.

## Validation

Portable C++ harnesses exercise the actual website-opening and Connect/Create functions, including opening before catalogue data exists, an account refresh already in progress, correct link/create destinations and Buy leaving the website visible. XUI checks cover footer bounds and control collisions. Real Windows SDK checks parse the modified C++ units without producing a viewer build.

Loopback browser fixtures cover valid Connect and Create, empty/invalid UUIDs, prefilled viewer identity, PKCE, pending approval, offline service, retry, cancellation, HttpOnly cookies, one-use native handoff, and 1080p/4K layouts. The storefront fixture also checks automatic Owned state, preserved avatar context, search debounce, preview concurrency, theme switching, private-data clearing and stable cards. No fixture sends a real IM or activates a viewer payment URL.
