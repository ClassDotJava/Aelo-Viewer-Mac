Aelo 0.82 — Source verification fix

Your diagnostic identifies the supported 0.81 compile fix with one fewer
blank line in llvoavatar.cpp. The previous updater did not recognize it.
This builder recognizes that exact file and normalizes the blank line
before verifying the completed 0.82 upgrade. Other custom edits still stop.

1. Close the stopped build window.
2. Copy build_aurexa.py from this ZIP into your existing
   Aurexa_Viewer_Native_Alpha_0_1 folder, replacing build_aurexa.py there.
3. Keep build-work and all the 0.82 update files already installed.
4. Run your usual viewer build again. Do not run two builds together.

No clean build, source reset or Railway update is needed for this fix.
The fix does not change viewer functionality or your installed viewer.

Validated against your exact reported file hash, with Windows CRLF and
Unix LF line endings; all resulting 0.82 source hashes match. Original
0.81, the other compile-fixed variant, repeat upgrades and refusal to
reset unrelated edits were also checked. A full native viewer build
was not run here.
