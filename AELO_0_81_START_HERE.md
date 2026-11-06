# Aelo 0.81 — Photo Studio & Identity (source candidate)

This is a source update, not a precompiled viewer or installer. Full Windows/MSVC and macOS/Xcode builds and in-world verification have NOT been performed here. Back up your working 0.80 kit and keep its installer. Do not distribute this candidate as a verified release yet.

## Install the update

1. Close the viewer and all running build windows. Never start two builds together.
2. For the small update ZIP: extract its `Aurexa_Viewer_Native_Alpha_0_1` contents over the same folder in your existing **0.80** source kit. Keep `build-work`; do not reset your source. The full source ZIP is an alternative and includes the same changes.
3. Run `BUILD_AELO.cmd`. A viewer rebuild is required. Building only the installer will NOT compile these changes.
4. If the build succeeds, run Aelo and complete the checklist below. Build your installer only after that.
5. Deploy the matching `Aelo_Decoration_Shop_0_81.zip` contents to your existing Railway shop service. Keep its persistent `/data` volume and existing environment variables, including OWNER_UUID, ADMIN_TOKEN, KIOSK_SECRET and vendor configuration. No live service was deployed for you. Back up the SQLite database before deploying. Schema changes are additive; purchases and assignments are retained.

The internal folder, asset and setting identifiers intentionally still include `Aurexa`. Renaming them previously broke themes. Visible new UI uses Aelo.

## Flycam

Open **Me > Flycam**. Click Start and focus the control pad. W/S move forward/back, A/D strafe, Q/E elevate, arrows or dragging the pad look around. Esc returns to your avatar. Your avatar stays still.

Movement glide, stopping glide and look glide have independent controls. Controller look speed and dead zone are adjustable. Enable controller, open Controller device setup, and select a device recognized by the viewer's existing joystick backend. Axis numbers are device-dependent: configure Strafe, Forward, Lift, Yaw, Pitch and Roll (0–5); -1 disables an axis. Invert look Y is available. This does not add a new SDL/XInput driver or guarantee every gamepad is recognized.

Aelo flycam suppresses the native joystick's avatar/object movement and native flycam toggle while active. Loss of app focus stops movement and pauses camera paths. Teleport, region changes, entering appearance editing and native flycam end the session. Camera range is capped at 256 metres from your avatar.

## Photo Studio

Open **Me > Photo Studio**.

- Name a scene and a viewpoint; frame the camera and click **Save current viewpoint**. Each account can save 32 scenes, with up to 64 viewpoints each.
- **Recall selected** restores position, look direction, roll and lens in the original region. Check “Recall saved sky and cinematic settings too” to restore the saved local sky and color controls. This changes your local lighting, not the region's lighting.
- Save viewpoints in order, set travel duration and hold duration before saving, and select easing if wanted. Play, pause, resume, stop and loop control the camera path. Looping jumps back to the first view; add a matching final viewpoint if you want a seamless loop.
- Select a loaded world object before enabling “Aim path at selected world object.” If that object unloads, playback pauses. This tracks its rendered center; existing bone tracking remains in Camera motion.
- Lens uses a 24 mm vertical sensor reference (35 mm-equivalent framing). Roll is in degrees. Focus distance affects depth of field when enabled in Cinematic graphics. “Apply lens / focus” takes control of the camera.
- Composition guides include thirds and a 90% safe area; PNG capture omits these UI guides.
- Capture saves a square PNG at 256–4096 pixels with a countdown. UI and HUD attachments are excluded. Name tags/speech bubbles can also be hidden during capture. For other aspect ratios or normal viewer options, use **Snapshot options**.
- Import/export saves `.xml` scene files. Imports require a new scene name and never overwrite an existing scene. Files contain world camera locations and sky settings. Imported viewpoints still require proximity to their original region.

**Transparency limitation:** Experimental depth cutout keeps *all* visible surfaces within a camera-distance threshold and makes farther surfaces transparent. It is not selected-object isolation or a perfect alpha matte. It uses a separate, quantized depth capture; motion, glass, transparent hair, particles and edge pixels can mismatch. Use still subjects and a plain background. True isolated transparent capture and video export are not implemented.

## Cinematic graphics

Color grading, LUTs, vignette, grain and chromatic effects can now run under legacy skies without replacing their lighting response. The explicit “no post” snapshot/build preference still disables effects. Editing a color effect exits Before/after comparison, enables grading, and enables HDR when the graphics context supports it. Unsupported contexts report their limitation. Quality controls remain hardware-dependent; this is not a replacement renderer or a claim that every effect has been verified on every GPU.

The existing diamond sparkle shaders/settings were not changed. The only pipeline changes concern grading and flycam depth-of-field focus.

## Spotify and roles

Open **Me > Now playing**. Enable local Spotify reading; playing song and artist appear on your own name tag with a compact Spotify mark. Paused/stopped music is hidden from the name tag.

“Share playing song with other Aelo users” is OFF by default and requires your avatar's connected shop account. When enabled, the shop publishes only song/artist metadata, not audio or Spotify credentials. Profile lookup is public by avatar UUID; it is not restricted to nearby avatars. Disconnecting expires metadata within 75 seconds; cached viewers may take time to refresh. Turning sharing off sends a clearing heartbeat. Song metadata is device-reported, not verified by Spotify.

“Hide my official role badge” hides its display while retaining the assigned role. Other viewers refresh within about one minute. Roles are display badges, NOT website permissions.

Website **Official badges > Design a badge** adds custom role IDs and labels, sans/monospace font, compact/standard size, bold/italic, color, crown/shield/star, readable shadow and restrained glow. Assign a role to an avatar UUID. The configured owner UUID remains the sole OWNER assignment. Role typography/effects apply to overhead tags; profiles continue to show their role label. Website preview is an approximation of the native font renderer.

## Staff website logins

Unlock the website once using your existing owner key. In **Staff access**, enter an email, choose Owner/Manager/Moderator, and create an invitation. Privately send its one-use code to that person. On the same website they enter their email, a password of at least 12 characters, and the code under “Accept an invitation.” Invitations expire after 48 hours. Email delivery is manual; no mail service is required.

- Owner: full administration, staff invitations, role styling, vendor secrets and alpha policy.
- Manager: products, uploads, events, customer gifts/grants/revokes and order/receipt viewing; no staff, role, alpha-policy or vendor-secret administration.
- Moderator: customer inspection, shop-session revocation and event viewing; no grants, prices or secrets.

Sessions last eight hours and stay in browser memory. Lock signs out; disabling a staff account revokes sessions immediately. Reinviting an existing account lets an owner reset its password and permission on acceptance. Passwords use salted scrypt hashes; tokens/invites are stored as hashes. Staff actions identify their actor in the audit log. Keep Railway HTTPS enabled. Staff logins are separate from avatar verification and badge assignments.

## Test before distributing

1. Build on Windows and macOS; save the FIRST compiler error if either fails. Keep build-work.
2. Check login, all themes, profile opening, chat, inventory and shop purchases for regressions.
3. Flycam: keyboard, mouse and each controller axis; dead zones at rest; pause on window switch; Esc; device unplug/replug; teleport; no avatar walking or selected-object movement.
4. Compare 30/60/144 FPS: similar glide and path duration. Inspect roll and steep-angle transitions.
5. Save/recall two viewpoints, restart viewer, recall again; reject a different region or out-of-range view; import/export; duplicate-name rejection; max scene/frame limits.
6. Play, pause, resume and loop paths; hold at final view; track a selected object, then unload it. Confirm graceful pause.
7. PNG: UI/HUD/name visibility, countdown, resolution, lens/FOV and focus. Compare PNG to view. Test depth cutout separately with opaque and transparent objects.
8. Compare legacy and modern skies with a visible color adjustment; Before/after; zero strength; restore original settings; HDR off/on; explicit no-post capture.
9. Spotify: desktop play/pause/stop, missing app, local-only mode, sharing on/off, disconnected shop, account switch; verify from a SECOND Aelo viewer. Check icon/text alignment and long titles.
10. Role: create/edit/assign/hide/remove; observe second viewer refresh; check light/dark themes, profile label, bold/italic/monospace and glyph availability.
11. Staff: invite, accept, normal sign-in, bad password, expired invite, lock, disable and permission-denied actions. Confirm no staff role grants decorations or bypasses alpha access.

## Validation performed here

- 231 Python shop tests passed (existing regressions plus staff/identity tests).
- Flycam numeric policy tests compiled and passed with C++17, warnings treated as errors.
- Theme resolver: 345 texture requests across 22 themes resolved to existing files.
- 15 macOS build-orchestration tests and the control-pointer check passed; these are NOT native Mac compilation.
- New XML parsed; admin JavaScript syntax checked.
- Upgrade applies to the recovered 0.80 source, verifies all manifest hashes, is idempotent, and rejects conflicting edits without overwriting them.
- Native runtime, real controller hardware, real Spotify integration and rendered shaders were not executable here. Browser visual testing was blocked by the environment's browser socket restriction; website API tests and JavaScript syntax checks passed.
