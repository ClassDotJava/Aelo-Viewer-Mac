# Watch Together · 0.83

Implemented: native World → Watch Together window; separate hosted room service;
YouTube and Twitch official players; direct MP4/WebM and HLS; shared play/pause/seek;
private, account-bound invitations; queue suggestions and votes; chat; host/moderator
controls; compact view; reconnect and persistent room state. These work independently
of Roleplay Mode. The existing RP television assignment still only affects RP needs.

## Using it

1. Apply the current source kit and run your normal incremental viewer build. The
   build helper may reconfigure CMake to register the new source files. No clean build
   is needed. Both host and guests need this viewer update.
2. In the built viewer choose **World → Watch Together → Connect**. If your avatar
   is not linked yet, complete the normal account verification prompt; no purchase
   is required. Once linked, the window connects automatically.
3. Create a private room. Paste a YouTube video, Twitch channel/VOD, or approved direct
   media link and choose **Load for room**. Choose **Start watching**, then **Play for
   room**. Each guest chooses Start watching on their own device. Provider autoplay
   restrictions may also require pressing play inside the provider's player.
4. Choose **Create invitation**, copy it, and send it privately to one friend. They
   paste it into the Join field in their Watch Together window. Each invitation admits
   one verified account and expires in ten minutes. Create more invitations for more
   people. Alternatively approve an avatar UUID under People, then share the room code.
5. Use the controls below the video for shared playback. Volume stays local. People
   contains moderation, room locking, and invitation revocation. Queue suggestions
   and votes are available to everyone; only host/moderators load or advance videos.
6. Mini resizes the native window; Compact view hides the page's secondary controls.
   Expand makes the native window larger. Close/leave when finished.

## Practical limits

Rooms are private, last two hours, and support at most 50 members and 100 queue items.
The host retains control across a disconnect; there is no automatic host election.
Use Connect to renew a connection after two hours. Revoked shop sessions are rejected
at the next validation, normally within sixty seconds. Reconnect returns a fresh
snapshot; commands are never replayed automatically after a connection loss.

Twitch live has no shared seek timeline or exact live synchronization. Provider ads,
buffering, embedding restrictions, sign-in requirements, regional restrictions and
viewer codec support can affect playback. Direct media must allow browser playback;
HLS must allow CORS. The service never proxies or downloads media.

Default approved direct-media hosts: `media.w3.org`, `upload.wikimedia.org`,
`test-streams.mux.dev`. The operator can change `WATCH_MEDIA_HOSTS` on the Watch Railway
service; list exact public HTTPS hostnames, separated by commas. All HLS playlists,
segments and keys must remain on approved hosts. Authenticated links are not supported.

World/object projection, multiple screens, public discovery, land verification and
saved screen layouts remain disabled. They were proposed in the earlier architecture;
this release implements the recommended in-window playback path.

## Service and authentication

`Watch-Together/` is its own ASGI service with an isolated `/data` volume. It runs
**one worker and one replica**. A file lock prevents two workers from sharing the
same database. Do not scale replicas or attach a separate volume to another replica;
that would create another independent authority. Use a shared transactional database
and a cross-instance event bus before horizontally scaling. No load-capacity claim
is made by the member limits.

The viewer obtains a 60-second, one-use handoff from `/v1/watch/handoff` using its
existing account session. It passes only that handoff in a URL fragment. The page
removes the fragment before loading any provider. The Watch service exchanges it
server-to-server for a scoped delegate and sets an HttpOnly SameSite cookie. Delegates
expire with the original session or after two hours. They cannot access shop accounts,
payments, uploads, bot commands or entitlements. The service periodically rechecks them
against the original shop session. No Second Life password or shop customer bearer
is provided to the Watch app or video providers.

This is verified-avatar authentication, not binary attestation. No secret in the viewer
is treated as proof of an unmodified client. Invitations are capabilities; keep them
private. URLs, room membership and chat are retained on the Watch volume until room
expiry/cleanup; no financial records are stored there.

The earlier design's Redis/PostgreSQL and signed JWT flow were proposals. This first
release uses a persistent SQLite authority on a single Railway replica, one-use
handoffs and revocable opaque delegates. Revisions and idempotency keys are stored
transactionally; stale commands are rejected. Native shared-world screens are not
enabled by joining a room.

## Verification

Python room/API tests exercise two connected clients, private access, role checks,
revocation, one-use authentication, revision conflicts, idempotency, persistence,
queue/chat and URL validation. Browser fixtures exercise desktop/compact layouts,
provider adapter calls, shared controls and safe text rendering without external media.
The viewer is intentionally not compiled by this implementation task. End-to-end
playback in the user's compiled viewer, including its CEF/codec configuration, needs
the user's build and a second updated viewer client.

Official provider APIs: https://developers.google.com/youtube/iframe_api_reference
and https://dev.twitch.tv/docs/embed/video-and-clips/ . YouTube's player is kept above
its minimum size; Twitch is kept at least 400×300. Official controls and ads remain
visible. The page sends an origin referrer and supplies the required Twitch parent.
