# Decoration Shop performance — 0.83

This update reduces work when opening, browsing and leaving the in-game shop
open. The viewer and embedded storefront have separate source changes.

## Viewer changes

- The shop reuses its live browser document when reopened or returning from the
  native collection. This preserves creator drafts and avoids another page load
  and sign-in handoff. Switching avatar or backend clears the old document.
- Public native catalog data is reused for up to 60 seconds on reopen. **Refresh**
  still fetches it immediately. Checkout continues to request a fresh server quote.
- Native search waits 150 ms after typing. Search text, item lookups, ownership
  and filtered pages are cached; selecting a tile no longer sorts the catalog.
- **Low power previews** is on by default in the shop header. In the native
  collection it animates the selected tile while other tiles remain still.
  Turn it off to animate all visible tiles. Global reduced motion still applies.
  Equipped decorations retain their normal animation and appearance.
- Preview readiness is checked at 8 Hz in low power mode, up to 12 Hz otherwise,
  or 2 Hz with reduced motion. Offscreen tiles skip artwork updates. Stable image
  bindings, clip regions and text are reused. Uploaded atlas texture demand is
  based on tile size, and tile clips are independent of equipped decorations.
- The hidden native view does no tile work while the modern storefront is open;
  minimized windows skip shop updates. Ordinary closing preserves the browser
  session and any upload already in progress.

## Embedded storefront changes

Artwork loads near the viewport through a queue of at most two concurrent image
loads/decodes. Custom atlas backgrounds use the same queue. Search is debounced
and uses indexed text. Unchanged cards and images are reused when favoriting,
refreshing or changing pages; the retained card cache is limited to the current
page. Stores use cached item counts, and hidden store/studio pages are not rebuilt
on every route change. The embedded page also omits hover shadows, transitions
and dialog backdrop blur. Light and dark palettes remain available.

Both owned and personal item metadata are indexed, and signing out clears private
cards, product dialogs and creator rows. Account/CSRF checks, upload request IDs,
configurable fees, sales commission and native payment confirmation remain in place.

## Apply the update

1. Rebuild the viewer using your usual Windows or Mac workflow. The local prepared
   Mac repository contains the same native source and updated manifest.
2. Redeploy the existing Decoration Shop service from
   `Decoration-Shop/Decoration-Shop` to apply `marketplace.js` and
   `marketplace.css`. Preserve the existing data volume and configuration; this
   update needs no database migration. Reload an already-open storefront after
   deployment. A viewer rebuild alone cannot update the hosted page.

No viewer build, Git push, backend deployment or real transaction was run here.

## Verification and runtime check

Focused native tests exercise animation budgets, catalog expiry and a 30,000-item
index, including duplicate/private entries and account reset. SDK syntax checks
parse the affected native translation units without building or linking a viewer.
Existing command-routing, nametag, shoe-contact and camera/mesh regressions pass.
The source manifests and guarded overlay are validated for both local kits.

Run the browser fixture from the main kit with Node and Chrome:

```powershell
node tests/shop_browser_083.cjs
```

Set `CHROME_BIN` if Chrome is installed elsewhere. The test uses only a loopback
server with fictional accounts and 2,400 listings. It checks the two-image limit,
lazy loading, card/focus reuse, search, pagination, stores, personal items, creator
drafts, free privileged uploads, appearance toggling and private-data cleanup on
logout. It does not submit an upload or payment.

After your build and web deployment, compare opening, scrolling/searching and
leaving the shop open on your PC, with low power previews on and off. Also check
equipping and real vendor checkout in-world. Viewer FPS and CEF performance have
not been measured in a running build, so these checks do not establish a specific
FPS improvement.
