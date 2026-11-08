# Shop source audit and Moonveil portrait repair · 0.83

The current website/backend source is `Decoration-Shop`. Its nested `Decoration-Shop` directory is the Git repository used for shop deployment. Their website, backend, catalogue and preview files were compared by content and matched. Public reads of the hosted `/shop`, `/shop.js`, `/shop.css`, `/link`, `/link.js` and `/link.css` also matched the current local source. The live capabilities response contains the chosen shop-avatar UUID, but linking and payments report unavailable while the dedicated service is offline.

Use these folders:

| Purpose | Local folder |
| --- | --- |
| Main viewer source kit | `C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1` |
| Website/backend Git repository | `C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1\Decoration-Shop\Decoration-Shop` |
| Current Mac viewer Git repository | `C:\Users\ethan\Desktop\Aurexa-Mac-083-GitHub-20261106` |

Commit the current shop repository as it stands; copying code from older ZIPs can undo the fixes. The shop repository's old Mac-build workflow and four misplaced viewer build/patch files have been backed up and removed. Current README and start instructions identify the deployment root. The previous setup text is retained as `LEGACY_SETUP_PRE_083.txt` for historical reconciliation.

Moonveil's avatar border is a complete circular illustration. The old native draw path treated it as fixed-size corner slices, so its large texture corners consumed the small profile portrait and only fragments remained visible. Portrait borders now scale the whole illustrated ring into the portrait rectangle and respect the texture's padded-content UV region. The original artwork and transparent center remain intact. Profile-card frames and uploaded atlas handling keep their existing rendering paths.

A focused regression exercises the actual production border draw path at 16, 32, 122, 132, 256 and 512 pixels, including padded texture regions, reduced motion and missing-art fallback. It fails against the old path. The repaired source is synchronized into the current Mac repository and recorded in the guarded source manifest.

Build the updated viewer to receive the native border repair. No viewer build or deployment was run during this audit, and no live accounts, purchases or database records were changed. For the shop service configuration, follow `Decoration-Shop/SHOP_WEBSITE_AND_ACCOUNT_FIX_0_83.md`.
