# Aelo Theme Fix Playbook

## Premium artwork on the redesigned native GUI

The November 27 pass uses new `native-premium-gui-v2` PNG masters for all 23
native premium themes. Keep their purchase IDs and palette identities. The
original compass silhouettes and cursor source art remain in their existing
resources. Shared AeloRPDraw presenters must use the same native premium painter
as LLButton, including Profile, People and Roleplay controls.

Match the ordinary GUI's rounded control geometry and native label padding.
Use calm, readable wells; do not turn every nested panel into an ornate frame.
Fit complete small icon/close bezels uniformly. Keep crests intact and repeat
only quiet connecting material along long edges, with anchored material joins.
Do not repeat ears, crowns or paws as connector fragments. Material animation
must not move the control hit rectangle or label baseline.

Top bars have their own generated tile surrounding the OUTSIDE border, separate
from dock artwork. Preserve the complete painted caps; do not crop them to the
height of a straight middle strip. Align the artwork's measured reading band
with the live controls and reserve viewport clearance for its outside tips.
Fit the calm center panel inside that opening, underlapping the painted rim.
Never paint another full-width rounded bar over the frame: it can protrude
through transparent corners or slice off the artwork. Avoid extra location
backplates that form steps across the bottom border. Companion ornaments wrap
the lower corners. Check emitted native face/UV geometry against the actual
PNG silhouette for every premium theme at normal/wide sizes and multiple scales.
Dock ends reserve the outer subject only; the first/last key can use their calm
inner connectors. Do not add another blank spacer after the illustrated cap.
Measure connector joins from both end pieces so the middle material meets them.

`design/premium-gui-2026-11-27/artwork.json` records original generated hashes,
native crops, alpha geometry, header bands and dock joins. The per-theme JSON
files contain the built-in image_gen prompts and provenance. PNG masters are
unmodified. Re-measure after changing any source art, run the actual native
resizer and paint fixtures, review the browser source-art output, then register
only the changed payloads. These checks do not replace a native user build.

## Large-inventory searches and steady chat ink

Name search must not resolve creator-name metadata, including on empty queries.
Reuse the native filter and fetch queues; do not create another full-inventory
index or force refetch every folder. Parse query syntax once, preserve the user's
search scope/restrictions, and apply identical matching to list/gallery entries.
Do not scan a large fetch queue on every frame or every keystroke. Keep retries
bounded, and show that results are incomplete until native loading finishes.

Visible user searches are foreground work. Hidden windows stay on the background
budget. A foreground allowance must be shared across windows, reset once per
frame and charged by actual cost into Flow's existing meter/governor. A 120k-row
standalone test proves matching and lookup counts, not native download latency.

Text effects use steady glyph geometry, animated fill and subtle bounded accents.
Do not add glyph bobbing, four-pass outlines or embossed shadows to compensate
for poor contrast. Use paired readable ink for light/dark backdrops, preserving
the theme recipe, clock, glyph-local phase and DPI normalization everywhere.
Keep native link/selection/emoji behavior and the visible-animation repaint path.
Test actual emitted vertices/colors, reduced motion and all 17 recipes. The
2026-11-23 steady-letter choice supersedes the earlier glyph-motion treatment.

## Spaces and streaming coordination

A live window handle is not a durable content snapshot. Reuse the mode/layout
owner and declare typed restore capabilities; keep dirty editors alive. Mark
geometry-only windows honestly. Portable layouts must not contain conversation
targets, inventory selections, private hints, drafts or cached screen images.

An overview of twelve windows must not trigger twelve synchronous draws. Reuse
Origin capture/composition, admit bounded card refreshes and show placeholders
until ready. Only focus/hover cards update; use actual texture allocation bytes
and displayed device density. Share the existing blur and opaque fallback.

Measure full-frame and task work before identifying loading stalls. Render-scope
CPU duration is not the whole frame, and GPU-only adaptation cannot describe
inventory or upload spikes. Use one effective governor with native crowd/asset
policies, preserving explicit user limits and emergency memory relief. A passing
browser fixture or one GPU cannot certify native performance on other platforms.
See `docs/spaces-flow/` for phase scope, evidence and the still-unmeasured gates.

## Compact overhead decorations and photo review textures

Nameplate padding must come from the renderer's optical reading well, with normal
padding as a floor. Do not stack another 48px onto the content. Measure and draw
the portrait, text and social badges through the same content rectangle, including
asymmetric artwork insets. At overhead sizes, a continuous rim avoids mirrored
ornament chains along the sides. Retain source sampling detail when shrinking
the geometry. Check every authored name tag and both portrait settings; changes
must preserve plain-tag defaults, speech gaps and shared collision bounds.

LLImageGL still requires power-of-two local texture dimensions. A captured PNG
may legitimately be 2048x2560, so never upload that original directly for review.
Prepare a separate bounded texture, pad its canvas, crop its UVs, and fit using
the original photo aspect in both review interfaces. Verify actual upload state
before showing success. Keep CPU originals available for PNG saving if preview
upload fails. Do not mutate or reuse an alias returned by LLImageRaw::duplicate
for resizing, since duplicate may return the original when its reference count
is low. Resource/policy checks do not certify native GL rendering.

## Windows compiler PDB ownership

For C1041/D8050 build failures, inspect the current build log and query owners of
the exact PDB with Windows Restart Manager before treating it as a viewer crash
or deleting caches. Confirm an old compiler's creation time and abandoned parent
chain before stopping it. An idle MSPDBSRV is legitimate and must not be treated
as an abandoned compiler. Keep process termination out of the build launcher.

Hold OS-backed leases before rotating build logs and before preparing a shared
checkout. File existence is not a lease: recovery must work after a killed
launcher without deleting the lock file. Guard against orphan compiler children
separately, since their parent lease ends when the launcher dies. Explicit /FS
serializes PDB writers but cannot release an abandoned process's file handle.
Verify with temporary-file ownership and process-exit fixtures; no viewer build
is needed to test these policies.

## Native Photo Studio integration

Check actual UI method signatures as well as header names. The pinned factory's
`create<T>` takes a mutable `T::Params&`, so give it a named parameter object.
LLTextBox text and LLView tooltip methods take LLStringExplicit: wrap literal or
conditional const-char arguments in std::string. EEP inventory items expose
`getSettingsType()`, not `getSubType()`. Exercise the presenter's exact calls
against those pinned signatures and the real enum before the user's next build;
standalone policy tests alone cannot catch these SDK mismatches.

Keep the previous capture and camera adapters reachable while replacing chrome.
Use the SDK's real reflection levels (static, static/dynamic, realtime); matching
control names alone does not prove that invented values describe renderer behavior.
Record every temporary graphics setting before callbacks can edit it, and snapshot
visibility masks and subject sets rather than only its enabled checkbox. Own pose
playback by generation so closing one tool cannot stop another tool's animation.
An Origin transition on a root-hosted workspace needs the shared surface compositor;
the ordinary floater-view wrapper does not cover it. Permit that workspace's motion
and clear its inherited floater opening when reparenting to avoid two input maps,
without permitting UI animation during snapshot rendering. Guard late replies by
account, region and request kind, and cancel capture/encoding as exit begins.
Use one repeated checkerboard texture for a full-screen review; thousands of small
rectangle calls add unnecessary UI work. Test the actual layout/state headers in
isolation, and keep native renderer timings and screenshots marked pending until
the user's viewer build runs. Worker encoding does not make GPU readback async.

## Native render primitive compatibility

Use `LLRender::TRIANGLES`, `TRIANGLE_STRIP`, or `TRIANGLE_FAN` from the pinned
SDK's `llrender.h` when painting a surface. This viewer has no `LLRender::QUADS`.
Draw a rectangle as two triangles with matching winding. Check the actual SDK
geometry-mode enum as well as the standalone pixel/geometry fixtures; those
fixtures do not prove that a renderer API exists in the viewer. Refresh the
source payload checksum after the fix, without modifying the prepared checkout.

## Photo Studio: preserve state and prove the final pixels

Treat camera, EEP, graphics, visibility, input and temporary UI changes as one
owned transaction. Record before the first mutation and journal persistent
overrides before applying them. A helper window must use the same transaction;
a partial settings list cannot promise exact restoration of a full graphics tool.

Do not capture, encode or write a photo inside a UI draw method. GPU commands
still need their graphics-context thread; use bounded submission/readback and
worker encoding rather than moving arbitrary GL calls to a generic worker.
Guard callbacks by account, region, context and Studio/capture generations.

Use dirty-event layout and stable list models. Repeated visibility scans, control
lookup, shape writes and member-list rebuilding can recreate an unfinished feel.
Headerless root workspaces need explicit Origin transitions; a normal floater's
animation does not prove their drawers or enter/exit path animate correctly.

Alpha output and transparency presentation are separate tests. Checkerboards,
matte views and preview backdrops never enter the saved image. Keep straight RGB
and coverage consistent through grading, freeze the scene across matte passes,
and test tile coordinates/overlap before promising 8K parity. Preserve real source
detail in previews and use the same tokens and focus geometry at every UI scale.

Record native CPU/GPU/capture/memory baselines with an actual running viewer.
Browser mockups, calculated buffer sizes and historic aggregate FPS are not
measurements of the Studio. Keep new controls disabled until their renderer,
restrictions, capture parity and cost are implemented. See
`design/photo-studio-redesign-2026/audit.txt` and its evidence/baseline records.

## Native outfit tools

- Use active-theme XUI tokens for catalog, capture and metadata surfaces. Scene lighting is separate from interface colors.
- Fit each thumbnail inside its original image box. Fitting inside the previous image's fitted rectangle can progressively shrink images of different aspect ratios.
- Reserve thumbnail space before loading, choose a tier using physical UI size, and detach offscreen icon references so the LRU can reclaim memory.
- Put lengthy studio settings in a scroll container. Validate every C++-bound control against XUI, including controls named through arrays. Compilation cannot catch a missing child control.
- Keep metadata editing and filtering out of crowded toolbar rows. Recheck spacing after adding consent and quality controls.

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
| A settings label opens a different tool or the same settings have several homes | Shoe Contact was mixed into Experience Studio and three Avatar Tools layouts. Give a distinct tool one label and one owner, then use Orbit's searchable/pinnable route for entry. Reuse existing setting keys during relocation. | Verify one XUI owner for each setting, remove callbacks to deleted controls, and open the tool from Orbit Menu, search, and a pinned dock. | Theme-independent tool navigation. |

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

### Profile cards

The decoration fitting revision in `docs/decoration-quality/` retains broad
profile ornaments instead of treating every frame as 12px trim. Schema 1 keeps
the older thin-frame contract; schema 2 declares a verified clear opening and
individual content insets, with genuine source-resolution tiers. The renderer
and Showcase content layout reserve the same capped ornament gutters. Never
solve a density warning by erasing the resident's existing illustrated frame.
Keep the warning honest when the original source lacks detail.

Fit atlas previews to both axes of their reserved slot. A square atlas cell
sized only to a landscape card's width loses its lower edge to overflow. Keep
centering independent of hover scaling. Validate animated cells and rotated
sticker extents, not only their static centers. Shared text effects need a common
clock, glyph-relative density units and contrast from the actual reading surface;
window coordinates or per-preview clocks create different-looking effects.

- Give text a measured surface even when the resident equips artwork. Keep backdrop and decoration placement separate from content layout. Showcase has a compact identity panel with its own backing and a scrollable body. Its free-placement path keeps the saved coordinates and masks on-top art around the content, controls, and scrollbar. Keep the 12-placement banner-zone view as the Legacy option. Use **Readable** or **… → Hide stickers on this profile** to inspect the same layout without stickers.
- Validate the bitmap coverage and insets of each frame independently. The Legacy profile still uses the original Moonveil corners and shop frame proportions. A frame accepted for the redesigned view also needs a content-safe region at every tested size and scale.
- Use the audit's matrix when checking the redesign. Verify foreground contrast over the actual rendered pixels before enabling translucent surfaces. Test at 1080p, 1440p, and 4K at 60%, 100%, 125%, and 150%, including with large artwork and Reduced Motion. [Profile audit](profile-card-redesign-audit.md)

Hosted profile frames use the decoration upload route, separate from the HUD ZIP. Eligible static PNGs generate 1×, 2× and 4× resources from the decoded original, with a transparent opening and an independently verified content hash per resource. A 512×768 original covers 2× if the transparent opening and both dimensions qualify. Hosted metadata stores the available tier, real unpadded size, left/top/right/bottom margins in source pixels, and logical content insets. The viewer chooses the nearest tier at or above the UI scale and snaps the nine-slice edges to device pixels. Thin frames that cannot meet density use the theme trim under the sharp-frame flag. Existing animated atlases and wide ornamental artwork need a new source or an expanded frame format for high-density rendering.

The private validation job now checks published frame metadata, file digests, backing sizes, protected centers and density coverage across its scale matrix. Its warnings identify assets that still need original masters. This check validates source geometry and metadata. Captured native pixels are still required for edge sharpness, contrast, and animation checks. [Profile frames and graphics audit](profile-graphics-outfit-audit.md)

On Railway, set `SHOP_THEME_AUDIT_ENABLED=1` in the existing Decoration Shop service. The optional worker checks its own private database at startup and every 24 hours, including the offline matrix for hosted versions. It writes results keyed by pack and version and does not export paid ZIPs, purchases, screenshots of paid art, or resident data. Owner Studio shows the validation messages for that version.

To add hosted results to GitHub Actions, set a dedicated random secret of at least 32 ASCII characters as `SHOP_THEME_REPORT_TOKEN` in the shop and `HOSTED_THEME_REPORT_TOKEN` in GitHub Actions. Set the Actions variable `HOSTED_THEME_REPORT_URL` to the shop's HTTPS `/internal/theme-validation` endpoint. Use a credential dedicated to theme reports. The workflow only receives read-only validation summaries. When a version fails, publish a corrected ZIP with the same pack ID to restore downloads.

To run the same private check manually inside the shop service, use `python validate_theme.py --database /data/aurexa-shop.sqlite3` (or the configured database path). It updates report rows only.

## Creator workspaces

- Creator workspace containers now use the registered `rp_creator_surface` token-driven role; the inspector paints its own plain surface while retaining native themed buttons and title controls. Do not apply a premium window atlas across the editable property sheet.
- A mode is independent of a theme. Key saved dock/window profiles by mode, preset and display; never select a different theme to enter Creator Mode or overwrite the theme's normal layout.
- Use a shared plain inspector surface role with active ink/control/error tokens. Premium themes retain button and icon families, but ornamental frames must not consume or overlap editable-property space.
- Keep layout invalidation separate from selection-value updates. The current Edit Studio already guards width/visibility reflow and throttles UV drags; preserve those guards when extracting shared components.
- One target classifier must account for clip bounds, scroll transforms, Origin Animation coordinates, enabled state, capture and modal ownership. Test both halves of Alt-camera gestures after scaling and animation.
- Reserve the creator dock, right inspector, bottom strip and notification access together. Moving each panel independently recreates HUD collisions.
- Measure native text and target alignment at 1080p/1440p/4K and 60–150% UI scale. A themed HTML wireframe is a design reference, not evidence that native controls or animations pass the matrix. See [Creator Mode audit](creator-mode/audit.md).

## Release check

1. Check Grouped, Framed, Compact, and Legacy in **Aelo Studio → Themes** with a light and dark theme. Make sure old and new transcript messages still copy and search correctly.
2. Verify cold-cache arrivals and scripted messages don't print IDs. Confirm system and location rows stay compact.
3. Test a group notice, friend request, inventory offer, teleport offer, and wallet receipt. Check that typing focus stays in chat unless you click a control. Resize the viewer, switch docks, and check overflow.
4. Try an invalid update and a corrected version in a shop test account. Confirm the last usable selection survives a failed preview in the active session.
5. Measure HUD update and draw time in both modes before declaring performance parity. Record OS, resolution, UI scale and theme version with visual issues.

For Conversations, test avatar, group, and unread badges alongside long names and a long last message. Reserve label space while artwork loads. Use the active ink, muted, and accent colors so the unread indicator remains legible across light and dark themes. Check notice focus with the keyboard while another window owns chat input, and test both collapsed and expanded previews. Check GIF card dimensions before and after decode, and rerun the same cases with reduced motion enabled.

For Edit Outfit, use the theme's accent for the insertion line and its error color with a written reason for a blocked drop. Check the shared toolbar and Vault entry points with a light and dark theme. Verify both pointer and keyboard actions with a small outfitter window, including selection focus after undo and the take-off confirmation.

For Cinematic Graphics, keep world costs and interface readability separate. Compare the same camera and scene with the governor disabled and enabled, record shadows, lighting/AO and post-processing timings, and check that the HUD keeps its native pixel size. An offline shader compile validates syntax and linking. Use live captures for image parity and frame costs. [Graphics and Outfit checks](profile-graphics-outfit-audit.md)

For creator previews, preserve a photo's aspect ratio in both the picker preview and the exported card. Test transparent photos against light and dark backgrounds. Keep current and prior meshes in the same camera during revision comparisons to avoid making a framing change look like a fit improvement. Check the scrollable Rig Preview controls and Home Tool at the smallest supported window size and largest UI scale before shipping.


## Creator Stores: preserve sources, approval and focus

Store heroes must never reuse a tiny decoration-atlas cell. Keep the original,
generate only real 1x/2x/4x crops, check both physical axes and decoded dimensions,
and use a clean accent fallback when a tier is too small. Size the animation
atlas for its actual slot as well; otherwise the sharpness gate correctly keeps
showing a still and the creator thinks animation is broken. Never enlarge a small
loop just to make it move.

Separate uploaded assets, editable drafts, immutable review snapshots and live
pointers. A team editor must not gain publishing rights by changing a JSON field.
A replace-everywhere action changes the current draft and requires fresh review;
it must not mutate a source used by an approved design. Scheduled looks select a
temporary approved pointer and expire back to the normal one.

Keep native list population commits suppressed. Rebuilding a selection list on
every text keystroke can destroy the active input and reproduce the old Edit
Studio focus bug. Read optional LLSD fields through const references: a display
read through a non-const index can silently add invalid JSON fields.

Invalidate pending-download markers on navigation, not just their callbacks.
Otherwise a rejected old-generation reply leaves the new page waiting forever.
Retain in-flight artwork during a same-version metadata refresh, but discard it
when account, audience or approved version changes. Timed identity checks must
not reset their deadline on every frame. Show full clipped names in tooltips.

Use actual opaque text/control surfaces rather than claiming an average artwork
color proves contrast. Mask foreground stickers around the content and controls;
keep them click-through. Name every badge from the server's granted label, never
infer a Verified badge from the mere presence of another admin badge.

A protected image origin cannot become public-cacheable without moving audience
checks to a trusted edge. Hashes and randomized filenames are not authorization.
The source/permission/browser/geometry checks and remaining native acceptance
cases are in docs/creator-stores/.

For responsive store artwork, nominal slot sizes are not a density proof. Observe
the displayed width and height, including cropped mobile banners, before choosing
a tier. Use both axes and DPR; keep a clean surface while the correct tier loads.
A scrolling page image must not be enlarged to the full height of a long product
catalog. Size it for the viewport, or use the explicit fixed/tile modes.

The native viewer rejects non-power-of-two GL texture sizes. Preserve store
pixels with padded strips, repeat edge/neighbor texels into gutters and map the
original crop coordinates to the padded texture. Count allocated bytes, not
logical source bytes, against the LRU. Clip geometry before rotation so a split
sprite does not gain a seam or an axis-aligned clipping error. Downsample an
optional animation only while its cells still satisfy the actual slot density.
Keep the validated still tier as a fallback when an atlas exceeds the budget.

## Shop-wide design consistency

Audit platform shells as well as creator art. Independent token vocabularies and
reset/control rules made the main shop, Creator Stores and owner desk look like
different products even though they share an origin and vanilla JavaScript.
Keep one token source and one ordered component layer contract. Select Legacy
as a separate stylesheet entrypoint: unlayered old rules can override a layered
new system even when the new selectors look more specific.

Reserve authenticated-header space before sign-in finishes. In the store audit,
“Account connected” wrapped mobile navigation and shifted the page by about
56 px. Placeholder geometry must match loaded controls and thumbnails; a correct
image aspect ratio alone does not guarantee low CLS. Keep platform control
fonts/sizes stable while allowing curated branding fonts inside the store.

Record measurement scope. A real-source loopback capture with synthetic accounts
is useful for layout/permission-state reproducibility; it is not an authenticated
production screenshot. Sampled Event Timing is not field INP, and short rAF hover
probes do not certify native or sustained target-GPU performance. Candidate
duplicate/unused rules need coverage and reviewed visual baselines before removal.
See `docs/shop-design-system/` for the audit, screenshots and approval proposal.

The implemented shared shop now generates hashed CSS, scripts and native Origin
defaults from one token source. Include the generator itself in the bundle
fingerprint: changing code splitting or asset URLs must never change the bytes
behind an already immutable URL. Compare current outputs and payload hashes in
CI. Keep Legacy entirely separate rather than mixing specificity systems.

Handle View Transition `ready` rejections when an interaction interrupts another
transition. Closing a dialog must release modal input immediately; animate an
inert snapshot and remove it when reopening or signing out. Test the lazy editor's
guided actions after splitting, not only whether its first panel renders.

Count optional creator fonts in the initial route budget. Renamed, licensed
Latin WOFF2 subsets keep a complete store under 120 KiB while preserving original
native fonts and falling back for other scripts. Do not preload full TTF files.
Private nightly store checks also verify the shared asset hashes and size/contrast
contract; CI artifacts use synthetic accounts and artwork only.

Treat deployment identity as part of a design rollout. A Railway variable change
can rebuild the connected GitHub source rather than retain a newer CLI upload.
Use `--skip-deploys` while preparing configuration, deploy the verified bundle
explicitly, and compare the live version with the reviewed manifest. Verify all
public entrypoints without preview cookies, including fresh visits and both
ends of the cohort range. Preserve explicit personal Legacy preferences. A
successful Railway deployment alone does not prove the intended design shipped.

## Spaces, Flow and native ownership

Use the shared mode snapshot executor for layouts. Capture minimized windows'
expanded geometry, sample current Origin motion on interruption and use a
monotonic close ticket. Exclude overview/cards/status from their own snapshots.
Reflow geometry without replaying folders, conversations or mode/theme bindings.
Unchanged windows should not restart motion. Hide live editors to preserve drafts.

LLFrameTimer is cached for animation: use LLTimer to measure task work. Reuse
the existing GPU query ring/governor, label stale/unavailable samples and charge
actual work against one admission budget. Reserve aged progress without inventing
driver-call preemption. Count shared snapshot allocations in the card cache cap.

Bound/type-check XML before the native parser: its depth argument alone is not
an envelope check. Export a layout/tab whitelist, never a copy of private state
with a blacklist. Use UTF-8 paths and asynchronous atomic replacement/backup.
A saved single selection anchor is not a restored multi-selection.

Separate proof scopes: SDK syntax is not a linked viewer; browser geometry is
not native GL/input; repeated policy solves are not live switches. Require
complete paired scene/cache/profile coverage for broad performance gates.
Preserve negative runs and unknown measurements. A single GPU or synthetic
fixture cannot certify universal smoothness, latency or feature-off parity.

## Overview layering and effect identity

Native refresh can raise a full-screen search owner above sibling cards. Repair
the overlay draw/input order after refresh, keeping keyboard focus intact. Check
existing Z order first: native remove/push-front ordering can allocate list nodes.
Browser geometry does not exercise native focus/layers. Filter internal overlays
both during discovery and when restoring old saved memberships.

Adaptive motion fallback must not permanently disable bounded Overview previews.
Throttle independent capture and back off each failure so an oversized first
window cannot starve the remaining cards.

Dark/light effect palettes are not visually identical. Preserve the canonical
foreground and glyph-local phase across composer, history and speech. Supply
light-surface contrast with bounded trim. Exercise the actual font emitter with
bold, alpha, reduced motion and maximum batch bounds, including native exclusions
for links, selected text and emoji; color-function tests alone are insufficient.

## Text motion after the composer loses focus

A per-glyph color function changing by 0.5% is not evidence of a visibly animated
message. Check emitted glyph frames at real chat sizes, including monochrome
recipes and light-surface trim. Keep any glyph displacement bounded and separate
from advances, wrap, selection and hit testing; move matching accents with it.

Do not couple text playback to the theme-art toggle. Give it an explicit setting
and preserve reduced motion. The retained UI buffer also needs a repaint signal
from visible animated UI text; clearing that signal at the start of the next
pass lets it expire when the last animated segment is hidden or paused. World
speech should not force an unrelated UI-buffer redraw. Keep the aura's original
six-pixel bound even when a moving glyph pushes its accents toward an edge.
