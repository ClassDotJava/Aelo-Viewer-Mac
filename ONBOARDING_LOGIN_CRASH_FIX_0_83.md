# Aelo 0.83 crash when the world opens

The matching 8 November 2026 dump `secondlife-bin.exe.4060.dmp` reports stack overflow
(`0xC00000FD`). Exception-stack analysis found the same onboarding selection callback,
`LLScrollListCtrl::setSelectedByValue`, `selectByValue` and
`LLFloaterAurexaOnboarding::refresh` sequence repeated 330 times.

The first-run checklist rebuilt itself and restored the selected row while selection
commits were enabled. The native control treats that programmatic selection as a
commit. Its callback saved the step and refreshed the list again, causing recursion.

The corrected code disables selection commits during the rebuild/restore, then enables
them for real user input. Its callback also ignores an unchanged step. Onboarding stays
enabled, with the same saved progress, skips and replay option.

The regression fixture compiles the production `refresh()` method and selection callback
with a committing list control. It exercises initial opening, 100 refreshes, genuine
step changes, repeated same-step selection and clearing/repopulating the list. It bounds
callbacks so the old code fails without causing another Windows crash dump.

The red slash over a mic is the optional **local mute / closed-mic marker**, indicating
your mic/PTT is off or another resident is locally voice-muted. It is not an error
symbol. Hide it under Appearance > Overhead settings > Show local mute / closed-mic
marker if preferred; changing that setting needs no rebuild.

Re-run **BUILD_AELO_INCREMENTAL.cmd**, then start Aelo again. The onboarding fix changes
one implementation file and does not require a full/clean rebuild. The same source fix
is included in the Mac kit. No website deployment is needed. No viewer build or login
was performed by the assistant.
