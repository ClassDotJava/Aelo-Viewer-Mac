> Updated in 0.5: use Me > Aurexa Appearance for presets and custom accents.
> See THEMES_AND_SORTING.txt. Shadow blur is now 2px, shadow opacity 0.16 and the
> default hover lift is 1px. Saved debug preferences still take priority.
> Sorting now offers Recent, Name and Category plus an independent direction arrow.

# Aurexa floating UI — 0.4

Close Aurexa, merge this kit into your existing kit folder, keep build-work, then
run BUILD_AUREXA.cmd once. After BUILD COMPLETE, use START_AUREXA.cmd normally.
This is source plus a build launcher, not a compiled viewer.

## What changed

- Shared buttons, toolbars and floater frames use rounded translucent surfaces,
  thin borders and soft shadows. Toolbar backing slabs are hidden.
- Toolbar buttons lift slightly on hover, brighten smoothly, sink on press and
  use a blue selected state. Keyboard focus gets an explicit outline, including
  transparent inventory selection targets. Existing command tooltips remain,
  with a 350 ms default delay and a readable translucent surface.
- Native HUD text uses a soft shadow and a contrasting outline. HUD attachment
  text also gets a compact contrast chip chosen for its original text color.
- Collection retains the sidebar, grid, item details and bulk actions. Slots have
  selection/hover borders, category stripes and name/type/folder/worn/favorite
  tooltips. Name ↑ and Recent ↓ show the existing sorting directions. Search,
  category filters and all existing inventory actions are preserved.
- Collection is resizable. Slots reflow at a constant thumbnail size; only the
  existing 24 controls are reused. Reduce motion is in the Collection sidebar.

## Values you can tweak

Native settings can be changed in Advanced > Show Debug Settings:

| Setting | Default | Effect |
| --- | --- | --- |
| AurexaHoverDuration | 0.15 | Transition seconds, constrained to 0.12–0.18 |
| AurexaHoverLift | 2 | Upward hover movement in UI pixels, constrained to 0–3 |
| AurexaReducedMotion | false | Disables lift and transition fades |
| AurexaHUDChipOpacity | 0.82 | HUD contrast-chip opacity, 0–1 |
| AurexaHUDOutline | 1 | Outline width in UI pixels, 0–2 |
| ToolTipDelay | 0.35 | Normal hover delay in seconds; saved preferences take priority |

Theme source: `source/indra/newview/app_settings/aurexa_theme.json`.
The theme defines glass/light/slot colors, category accents, border opacity
(0.14), corner radius (7px), shadow opacity (0.28), shadow blur (3px), toolbar
spacing (6px), fonts and the defaults above.

For development, edit the JSON in the actual viewer source under build-work,
then run `python indra/newview/tools/generate_aurexa_theme.py` from the viewer
root (requires Pillow). Restart to load rebuilt assets and defaults; saved debug
settings override defaults. Editing the source/ review copies alone does not
change the running viewer. Local source edits may require merging a later update.

The hover uses lift rather than scale to keep text crisp. Shadow blur is baked
into shared images; this native renderer does not provide CSS backdrop-filter.
There is no live background blur or CSS media query. Use the native Reduce motion
checkbox. The feature changes interface motion, not avatar/world animation.

## Scope and checking

The existing inventory has no stack quantities or rarity field. This update
therefore adds neither fictional badges nor sorting by unavailable data. It
now offers Name, Recent and Category sorting, with category filters. Stripes indicate category,
not rarity, and category names remain visible so color is never the only cue.

Opacity is intentionally stronger than a 30–45% dark fill for readable text over
bright scenes. The owned white button labels and dark inventory labels have
contrast-oriented backgrounds; this is not a certification of the full viewer.
Creator-provided textures (including text baked into third-party HUD images)
cannot be restyled by changing native text rendering. Creator text opacity and
font choices remain intact.

C++ syntax/API and package/upgrade checks were run on Linux. No Windows compile,
link, GPU performance measurement or live Second Life visual test was possible
here. Please check the build at your normal UI scale; DEVELOPMENT.md lists the
specific interaction and visual checks.
