# Watch Together delivery · November 8, 2026

The in-window release is implemented and deployed.

- Railway room service: https://aelo-watch-together-production.up.railway.app
- GitHub source: https://github.com/ClassDotJava/Decoration-Shop/tree/main/watch-service
- Published revision: `944100a19f51` (shop authentication integration: `c413d90894ac`).
- Windows source kit and the existing Mac GitHub kit contain the new native window,
  World menu entry, CMake entries, XUI, and updated source manifest.
- No viewer build was run. Use the existing incremental build path. Both host and
  guests need the update, then World → Watch Together → Connect.

Verified: 462 shop tests, 11 room/API tests, 20 Mac-kit/incremental-build tests; desktop
and compact browser fixtures; live verified-owner handoff and two WSS connections.
On the deployed HTTPS page, the real YouTube and Twitch APIs reached readiness and
direct MP4 metadata loaded; no browser exceptions occurred. The selected Twitch
diagnostic channel was offline. This does not establish playback or codec behavior
inside the native viewer's CEF build. That check remains for the user's compiled viewer.

The temporary private diagnostic rooms were closed and their Watch browser sessions
logged out. No L$ was transferred, no messages were sent to other users, and the
existing bot and payout terminal remained online and ready in their original location.

The first release includes private rooms, invitations, playback controls, queue/votes,
chat, moderation, local volume, compact mode, reconnection and room persistence.
Shared world screens, public discovery, multiple programs and land projection remain
disabled. See [usage and limits](WATCH_TOGETHER_0_83.md).
