# Aelo 0.83 startup mic-preview fix

The 8 November 2026 Windows dump `secondlife-bin.exe.28960.dmp` matches the current
executable timestamp and local symbols. It reports a write to address zero at
`LLUICtrlFactory::registerWidget+0x78`, `lluictrlfactory.cpp:267`, before normal viewer
logging starts. That function deliberately crashes when different XUI widget names
share one exact `T::Params` type.

The new `VoiceScalePreview` inherited `LLPanel::Params`. Depending on static
initialization order, registering either `aurexa_voice_scale_preview` or the standard
`panel` alias would collide with the other. The mic preview now declares its own
`LLInitParam::Block<Params, LLPanel::Params>` and uses that type in its constructor.
The registration guard stays intact. Voice settings, UI and saved accounts are unchanged.

Re-run **BUILD_AELO_INCREMENTAL.cmd**, then start Aelo again. A clean/full rebuild is
not required for this source fix. The existing executable still contains the bug until
you rebuild. The Mac source kit includes the same correction. No website update is needed.

Regression coverage compiles the production Params declaration/constructor in a small
standalone fixture, checks both registration orders, repeated same-name registrations,
the separate standard panel key, and rejection of an inherited-Params negative control.
An additional check confirms that the old source fails the new type contract. SDK
syntax validation uses `/Zs` only. No viewer executable was built or launched here.
