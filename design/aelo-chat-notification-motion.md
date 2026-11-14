# Aelo chat, notifications, and anchored motion

The reference is a guide to visual rhythm: quiet surfaces, clear type, and actions close to the content. Keep Aelo’s dock positions, conversation layout, original icons, and art. The examples below use Lo-fi Cafe and Dark Matte to show how one component can feel consistent without imposing a new skin.

## Before changes: source audit

| Area | What the viewer does today | Why that feels wrong |
| --- | --- | --- |
| Notification delivery | `llrptopbar.cpp` builds counts from the native Unique channel and reads one aggregate `getNumberOfUnreadIM()` count. Category zero never contributes a notification object or sender to the Orbit previews. Native `llnotificationofferhandler.cpp` and the notification well still own actionable forms. | A direct message cannot show a sender, picture, or typing state in this branch. Its bubble opens Conversations as a whole. Other categories can show a text preview, but they are counted and placed by category rather than merged by source. Keep the native callbacks; add per-source presentation before the aggregate is computed. |
| Portrait and sheets | `Orbit::show()` switches the page, rebuilds rows and lays them out immediately. The Profile drawer owns status rows; Activity and Switch Accounts are separate floaters. `llfloater.cpp` applies ordinary window motion to eligible floaters, with several exclusions and no portrait-level transition. `lltooltip.cpp` uses its own fade. | The portrait itself has no opening or closing timeline. Motion from the child row can also look unrelated to the portrait. A low frame rate or Reduce Motion can simplify motion further, but neither explains the missing portrait transition. There is no shared blur resource for these surfaces. |
| Inline GIF | `llchathistory.cpp` reserves a GIF rectangle and displays **Open GIF** until a decode or browser succeeds. It requests original bytes directly, allows three image slots, and discards decoded frames when offscreen. Failures can leave a button on screen, and the KLIPY fallback can still load from the provider in the browser. The Watch Together app currently serves a picker/player shell; room chat renders text separately. | The button also represents loading, preview capacity, a rejected rendition, and policy restrictions. These states need distinct labels, and autoplay must not use the existing direct provider path. Fast scrolling can cause repeated fetch and decode work. |
| Effects while typing | `lltextbase.cpp` gates glyph effects to three named read-only widgets and Quick Chat uses a separate `LLLineEditor`. `llaurexashop.cpp` uses the same expiring presence gate for your own equipped decoration and other people’s. All 16 shipped text-effect IDs have a renderer recipe. | The editor was never wired, and your own sent text can go plain temporarily while a heartbeat or cache refresh is pending. Emoji are intentionally unmodified. Contact Sheet is designed as a moving underline with static body ink, so it looks subtler than the gradient styles. Transcripts in Plain Text mode use the native text renderer. |
| Interaction and layout | The normal button handles hover, focus, press and cursor; Orbit and some popups draw their own surfaces and labels. Orbit already reports update/draw CPU and layout passes. Chat history reserves media space but uses real inline child views. IM lists already construct avatar/group icon controls. | There are different visual feedback paths, and the history isn’t a virtualized list. Source inspection can tell which paths differ; it cannot measure a frame late press, GPU cost, or full accessibility support. Capture those baselines before claiming a performance or accessibility pass. |

### Reachability checks

| Feature | Current route / issue | Target |
| --- | --- | --- |
| Inventory, Friends and Groups, places | Left rail → destination menu → tool (two). | Keep the rail and add searchable aliases; respect the preferred inventory. |
| Profile, status, Activity, Switch Accounts | Portrait → status row or floater (two for the latter actions); the full Profile still needs an explicit link in that drawer. | Keep the portrait as the anchor; make each destination available from the drawer and searchable. |
| Wardrobe & Vault, Pose Studio, Snapshot Studio, shop, environment tools | A pinned item can be one click. Unpinned tools can require Menu → All Tools → a category or result → tool (at least three). | Search tools directly with Ctrl+Alt+K or orbit search and launch from a single result. Ctrl+K remains Camera Controls; Ctrl+Shift+K stays Go To. |
| Watch Together, Bulk Mesh, Rig Preview, Notifications and media preferences | Some routes are nested in native menus or preferences; they are not guaranteed to be in the active dock preset. | Add route aliases that call the existing actions, keep existing shortcuts and permission checks, and open the right preference tab when linked. |
| Accept, decline, pay, teleport, publish, edit operations | Context and confirmation can add steps. | Keep those steps. Reachability measures finding the tool, never completing a consequential action. |

## Motion and component tokens

| Token | Standard | Reduced and adaptive behavior |
| --- | --- | --- |
| `popover.open` | 240 ms perceived, critical spring, stiffness 320 s⁻² and damping 36 s⁻¹. Scale .92 → 1 about the nearest safe anchor, opacity .40 → 1. | Reduced: 80 ms opacity only. Adaptive: same anchor, no blur; lower cost when frame budget is tight. |
| `popover.close` | 150 ms back toward anchor, sample current state on interruption. | Reduced: 80 ms fade; disable hit testing when dismissed. |
| `popover.switch` / `row.reveal` | 180 ms crossfade with cached old visual; reveal new rows in up to four 24 ms steps, up to 4 logical px. Freeze final geometry for hit testing. | No row movement in Reduce Motion; switch focus to the new panel only when the user initiated the change. |
| `interaction.hover` / `press` | Highlight within one frame, blend over 100 ms. Press .97 scale on visual only and release over 150 ms. `Tab` focus ring uses the actual silhouette. | Keep feedback and focus when motion is off. Hand for clickable controls, caret in text, native cursor for camera tools. |
| `notice.pulse` | Quiet: static. Normal: soft 1 Hz ring, Lively: 1.5 Hz; hard limit 2 Hz and 10 s default expiry. Static unread marker afterward. | Static ring and count in Reduce Motion; never modulate the whole screen. |
| `material` / `ink` | Use active surface, edge, ink, muted, accent, focus and radius tokens. 4.5:1 for normal text, 3:1 for actionable borders and indicators. Snap raster edges in device pixels. | Reduced transparency uses opaque theme surfaces. Increased contrast strengthens edges and text against the actual surface. |

## Storyboard and state rules

```text
LO-FI CAFE · warm card, coffee-ink text, thin copper ring       DARK MATTE · charcoal card, pale ink, quiet silver ring

 (◉)   Jordan           IM   2                                 (JR)  Jordan           IM   2
 (◉)   Riverside Club   Group 1                                 (RC)  Riverside Club   Group 1
 (◉¢)  Riley           +L$250                                  (RI¢) Riley           +L$250
 (▣)   Inventory offer     1                                   (▣)   Inventory offer     1

 arrival: ring eases in → unread: soft ring → settle: [Chat 2] [Groups 1] [Wallet 1] [Inventory 1]
 focus/hover:             Jordan · IM · 2   ×
                          “Are we still meeting tonight?”
                          [Open conversation]
 focus/hover an offer:   Inventory offer · 1   ×
                          “Riley sent Glass Lamp”  [Accept] [Decline]
 overflow:                [+3] → Notification Center
```

The initials show while the image or name cache loads; use “Message” or “Someone” when no verified name is available. Collapse to sender and count by default. Show the snippet only on hover or keyboard focus. A visible stack caps at three, stays inside the safe area, and reserves the active docks, compass, gauges and center; overflow uses the bell. Clicking the picture or label opens that exact source. Opening or dismissing a preview preserves the actual notification. Hover/focus pauses the timeout. The same open/decline actions and global DND/mute/Photo/mouselook rules continue to come from the viewer.

```text
PORTRAIT                    OPEN · 0 → 240 ms                  SWITCH · 180 ms         ESC / OUTSIDE · 150 ms
 (avatar)   ↘  [ .92 ]   →   ╭ Profile & status ─── × ╮   →   ╭ Availability ── × ╮   →   [ .92 ]  ↖ (avatar)
                            │ View profile          │       │ ✓ Available      │
                            │ Availability  ›       │       │   Away           │
                            │ Activity · Accounts   │       │   Do not disturb │
                            ╰───────────────────────╯       ╰─────────────────╯

GIF · reserved slot                FIRST FRAME                         CLICK / ENTER ON CARD
╭────────────────────╮            ╭────────────────────╮              ╭– media title –   ↗   × –╮
│ Loading preview    │   ─────→   │  live frame     GIF│  ─────────→  │  same image · fit/scale  │
╰────────────────────╯            ╰────────────────────╯              ╰─────────────────────────╯
 consent off/unavailable           “Load preview” on eligible card — no direct request until a deliberate open

CONVERSATIONS
╭ Aelo Conversations ───────────────────────────────────────────────────── × ╮
│ Find people or chats… │ Jordan · online                     Call  Find   │
│ Contacts / Groups     ├───────────────────────────────────────────────────┤
│ Nearby               1│ (JR) Jordan  7:12pm · Ready to go?                 │
│ (JR) Jordan     •    2│      [ GIF card stays in the message column ]       │
│      Typing…          │                                                   │
│ (RC) Riverside       1│ (You) Yes!                                         │
│                       ├───────────────────────────────────────────────────┤
│                       │ Emoji  GIF    Write a message…             Send   │
╰───────────────────────┴───────────────────────────────────────────────────╯
```

## Implementation order and file map

The viewer source includes expanded conversation rows, chat search, a session header and composer, picture notifications, anchored portrait transitions, and opt-in GIF previews. Ctrl+Alt+K opens the searchable command palette. Chats, Friends, and Groups still open their native lists. Draft effects and displayed messages share the existing text effects. Conversation row summaries refresh on model updates and sample typing and online state at a bounded cadence.

Open **Notification Center → Notification options** to set the attention level, pulse duration, and expanded picture limit. The IM or Groups category can override picture previews for its latest unread conversation. A category set to Off or a global block takes precedence. One picture slot per category represents its latest source. Other notifications remain available in the native tray. Friend requests, standard teleport offers, and group invites can use the same actions as their native popups. The wallet can display an incoming amount separately from the private message preview.

Open **Preferences → Chat Media** to allow inline previews. The default audience after consent is Friends and groups. Aelo reactions and Google Noto animated emoji are eligible. The Watch Together service relays the Google rendition using an emoji code, with attribution. KLIPY and GIPHY remain explicit opens under their standard integration terms. Deploy the Watch Together service update to enable the relay and room chat previews.

The current implementation uses normal theme surfaces, the existing avatar and group image caches, and the native notification history. Per-theme spring settings, cached blur, staggered rows, full history virtualization, and a global accessibility and reachability pass remain open. The offline theme matrix does not exercise a running viewer.

1. **Effects and shared tokens.** `indra/llui/lltextbase.cpp`, `indra/llrender/llfontvertexbuffer.cpp`, `indra/newview/{llaurexashop.cpp,llfloaterimnearbychat.cpp,app_settings/settings.xml}`. Thread a local recipe into the composer and immediate verified equipment cache. Keep text byte-for-byte, selection/caret and emoji native. Add `AeloChatDraftEffects` as a rollback and continue to honor the main text-effects toggle. Document the theme cases and verification in `docs/theme-fix-playbook.md`; lock the overlay for both kits.
2. **Anchored windows and portrait drawer.** `llui/{llaeloappearance.h,llfloater.cpp,lltooltip.cpp,llmenugl.cpp}` and `newview/llrptopbar.cpp`. Sample a reusable analytic spring from a monotonically increasing clock. Keep anchors and final rects in the layout manager. On reopen during exit, reverse from the current sampled progress. Add crossfade/blur only after measuring retained surfaces; draw standard opaque surfaces when effects are unavailable. Keep native focus and settings, and offer Legacy transitions.
3. **Notification model.** `newview/{llrptopbar.cpp,llrphudlayout.h,lltoast.cpp,llnotificationofferhandler.cpp,llfloaterimcontainer.cpp,llfloaternotificationstabbed.cpp}` and notification XUI/settings. Subscribe to existing IM, typing and toast events using the native notification/session IDs. Merge only by account, source and event type; use the existing avatar properties/texture cache and group insignia control, with a bounded visible LRU. Preserve native offer forms, money handling and existing read state. Add a flag for picture notifications and preserve the current native stack when off.
4. **GIF privacy and playback.** `newview/{llaelochatmedia.h,llchathistory.cpp,skins/default/xui/en/panel_aelo_preferences_chat_media.xml}` and `Watch-Together/{app.py,static/watch.js,static/chat-player.js}`. Apply MIME, size, and decoded-pixel limits. The relay builds the upstream URL from a validated emoji code and refuses redirects. It makes a separate request without client cookies or identifiers. Consent starts off. Keep playback within four slots and retain the card rectangle when a preview pauses.
5. **Conversations and reach.** `newview/{llaurexaconversation.cpp,llfloaterimcontainer.cpp,llfloaterimsessiontab.cpp,llchathistory.cpp,llrptopbar.cpp,llrptoolcatalog.h}` and corresponding XUI. Use present conversation rows, buttons and named empty states. Provide direct search from the active HUD and add Ctrl+Alt+K without overriding other accelerators. Keep existing messages, links, logs, native action paths, and Legacy view. Inspect the native accessibility tree before deciding which controls need platform-level support.
6. **Validation and rollout.** `tests/`, `docs/theme-fix-playbook.md`, and the Windows/Mac source manifests. Run the offline matrix on local themes and the private held-out job for paid hosted versions. Measure GPU and CPU in a built viewer before enabling more effects by default. Keep the feedback window, photo/mouselook exclusions, and notification privacy separate from theme authorship.

## Test checklist for the built viewer

- Test cold and warm avatar/group caches, no avatar image, missing display name, and a busy arrival burst. Verify exact-source opening, per-source grouping, wallet labels, native Accept/Decline/Join callbacks and keyboard focus. Check all dock edges, the +N chip, 10 s pulse cutoff, Quiet mode, DND, mouselook, focus mode, Snapshot Studio and block/mute.
- Open/close/toggle a portrait panel mid-transition and change panels halfway. Capture the anchor, initial animation frame, tab order, outside click/Esc, steep screen edges and reduced/adaptive presentation. Preserve existing Camera Controls shortcut and measure clicks to the routes above.
- Try Nearby quick chat, Nearby composer, IM, and group drafts and sent messages; equip/unequip all 16 catalog effects, rotate through light and dark themes, disconnect/reconnect Shop, switch account and test links, mixed emoji, selections, spellcheck and IME. Reduced motion keeps the stationary ink. Plain Text still uses the native look.
- Load 20 GIFs with fast scroll, offscreen return, background window, Photo Mode and reduced motion. Verify at most four animate, cards retain their height, invalid/oversized/muted media sends no external requests, default consent is off, and the external provider cannot observe the viewer’s IP through automatic preview. Test explicit retries, report, and moderation.
- Compare idle and stressed frame time with flags off/on. Record CPU and GPU evidence for the 4 ms UI spike budget. Review focus, contrast, tooltip spacing, text clipping and sharpness at 1920×1080, 2560×1440 and 3840×2160, at 60%, 100%, 125%, and 150% UI scale. Run validator/visual suite on built-in and hosted collections and check the live viewer separately.
