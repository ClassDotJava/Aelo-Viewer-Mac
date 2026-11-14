# Aelo Theme Fix Playbook

Start here when a theme loses its shape, detail, contrast, or spacing at a new window size. The gallery can show **Art warning** or **Needs update**. A warning allows the viewer's simplified surface. A failure blocks downloads of that version and keeps owners' purchase records.

| Symptom | Root cause and rule | Verification | Affected artwork |
| --- | --- | --- | --- |
| Chat corners, tabs, or orange accents stretch | A chat atlas cell was drawn as one image. Shared pack windows used a percentage crop. The safe renderer uses authored pixel margins, unscaled corners, and one-axis edge strips. Unknown margins, insufficient space, or an out-of-range shape use a flat themed surface. | Native slice-axis checks and offline corner comparisons. In the viewer, resize a short and a multiline conversation. | Arcade Cabinet, Paper District, Sample Room, Night Service catalog chat; legacy hosted window/drawer assets. |
| Text touches frame details or every line looks like its own card | Message rows used fixed body offsets and separate plates. Chat reserves space for the frame and joins adjacent rows from the same sender in Grouped mode. Framed uses a shorter grouping window. Short system and location messages use the compact surface. | Fixture label padding across the matrix; exercise long messages, emoji, timestamps, location links, and inline media in the viewer. | Shared chat layout, including both light and dark themes. |
| Arrival notice prints a UUID | The region watcher used the UUID when the name cache missed. Use the name cache with a short deadline. A failed lookup displays “Someone”; generic system labels redact identifier text at the chat presentation boundary. | Native ID scan. Replay a cold-cache arrival, depart before the cache responds, and relog. Test teleport and object chat and verify interaction still uses the original data. | Theme-independent local UI. |
| Newer borders and stickers look soft | A single 4×4 atlas makes one usable frame a quarter of the texture width and height. Sampling at tile boundaries can pick up adjacent pixels. The viewer insets atlas UVs, checks device-pixel density, and uses token trim or a simple sticker marker when art is too small. Standalone art uses mipmaps and trilinear filtering where appropriate. Keep independent frames or add mip-safe gutters to future atlases before enabling atlas mipmaps. | Check a stationary profile and a rotating sticker at 100%, 125%, 150%, 175%, 200%; move the viewer to a monitor with different DPI. Inspect soft edges against the original PNG. | Uploaded profile borders and frames and smaller standalone atlas cells. |
| Notice competes with a dock or compass | Events shared a fixed preview lane. Contextual badges try adjacent positions around an existing HUD control. They keep the single bell count and the native notification lane for offers and messages without a usable anchor. | Native obstacle and edge test. Move docks, enter DND and Snapshot Studio, then click a badge and accept or decline a real offer from the tray. | Shared Orbit HUD. |
| Text effect flashes off while typing or after sending | Drafts and message history draw through different controls; the local effect used the same short presence timer as another resident’s. Chat composers now share a local, account-bound equipment recipe. The viewer leaves selections, links, emoji and the caret on their normal path. | In each theme, compare Quick Chat, Nearby, direct and group drafts with the sent message. Verify Reduce Motion, setting off, unequip, stale presence refresh, relog, and account switching. | All shipped glyph effects, independent of chat packs. |
| GIF stays on a button or fetches from the original provider | The former GIF path tried direct loading, then a browser fallback. Use one reserved rectangle with honest loading and action states. Automatic previews are opt-in and currently limited to Aelo-hosted reactions; external URLs are explicit opens until a privacy relay is available. | Start with consent off; confirm no preview request. Enable it, send an Aelo reaction, and check that a third-party link still waits for a click. | Shared chat and active theme; room chat is separate. |

The viewer renders this chrome locally. Existing Second Life event, name cache, permission, and payment paths stay in use. This work does not change what another resident sees or sends. See the [Third Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers).

## Author and validate a pack

Keep schema 1. Add a `quality` block for new artwork. The four margins are **source pixels**, in left, top, right, bottom order. Aspect limits are percentages of width / height. Tier is 1, 2, or 4. At runtime a frame never stretches its corners to compensate for low density. Provide enough transparent/text-safe space after the last ornament; don't put letters in the middle tile. A chat margin must fit within the inset at 60%.

```json
{
  "quality": {
    "source_dpi": 192,
    "icon_slot": [24, 24],
    "chat_inset": 8,
    "frames": {
      "chat": {"margins": [8, 8, 8, 8], "tier": 2, "min_aspect": 100, "max_aspect": 1800}
    },
    "decorations": {
      "compass": {"anchor": "top", "size": [256, 64], "tier": 2}
    }
  }
}
```

Declare every role used by the pack and all layout metrics. The example declares a chat frame and compass only. Decoration anchor and icon metadata are validated by the shop; the viewer continues to use the existing dock and decoration placements. A pack supplies one raster per role in this format. Prefer source artwork with enough pixels to cover 200%, and do not upsize a smaller raster to claim a higher tier. Use original or properly licensed artwork.

```text
python Decoration-Shop/validate_theme.py --strict path/to/Theme.zip
python Decoration-Shop/theme_visual_fixtures.py path/to/Theme.zip --output theme-results
```

Without `--strict`, older packs without metadata get a warning and keep their listing. The shop rejects incomplete or invalid quality sections. The viewer can open archived packs and uses native shape fallback when it cannot safely draw a frame. A preview retains the same package ID and ownership as before.

## Backfill and nightly checks

Local baseline: Arcade Cabinet, Night Service, Paper District, Sample Room, Chromaforge, Lumen Grove, Sunstone Relay. Their offline layouts pass at 1920×1080, 2560×1440, and 3840×2160 at 60%, 100%, 125%, 150%, 175%, and 200%. Night Service now declares its HUD frame margins and passes strict validation. The other six retain their legacy warnings. New ornament-friendly chat trim is needed for all four hosted collections before the original decorative detail can be used safely at the new scales. For Night Service, Paper District, and Sample Room, check small atlas stickers against 200% before declaring a higher tier.

The **Theme quality** GitHub Actions workflow runs the offline fixture matrix and uploads its report and sample or failure images. The report is not a captured viewer session. Built-in skins, OS DPI transitions, GPU blending, real-window clipping, notice actions, and measured frame rates still require a viewer session.

On Railway, set `SHOP_THEME_AUDIT_ENABLED=1` in the existing Decoration Shop service. The optional worker checks its own private database at startup and every 24 hours, including the offline matrix for hosted versions. It writes results keyed by pack and version and does not export paid ZIPs, purchases, screenshots of paid art, or resident data. Owner Studio shows the validation messages for that version.

To add hosted results to GitHub Actions, set a dedicated random secret of at least 32 ASCII characters as `SHOP_THEME_REPORT_TOKEN` in the shop and `HOSTED_THEME_REPORT_TOKEN` in GitHub Actions. Set the Actions variable `HOSTED_THEME_REPORT_URL` to the shop's HTTPS `/internal/theme-validation` endpoint. Use a credential dedicated to theme reports. The workflow only receives read-only validation summaries. When a version fails, publish a corrected ZIP with the same pack ID to restore downloads.

To run the same private check manually inside the shop service, use `python validate_theme.py --database /data/aurexa-shop.sqlite3` (or the configured database path). It updates report rows only.

## Release check

1. Check Grouped, Framed, Compact, and Legacy in **Aelo Studio → Themes** with a light and dark theme. Make sure old and new transcript messages still copy and search correctly.
2. Verify cold-cache arrivals and scripted messages don't print IDs. Confirm system and location rows stay compact.
3. Test a group notice, friend request, inventory offer, teleport offer, and wallet receipt. Check that typing focus stays in chat unless you click a control. Resize the viewer, switch docks, and check overflow.
4. Try an invalid update and a corrected version in a shop test account. Confirm the last usable selection survives a failed preview in the active session.
5. Measure HUD update and draw time in both modes before declaring performance parity. Record OS, resolution, UI scale and theme version with visual issues.

For Conversations, test avatar, group, and unread badges alongside long names and a long last message. Reserve label space while artwork loads. Use the active ink, muted, and accent colors so the unread indicator remains legible across light and dark themes. Check notice focus with the keyboard while another window owns chat input, and test both collapsed and expanded previews. Check GIF card dimensions before and after decode, and rerun the same cases with reduced motion enabled.
