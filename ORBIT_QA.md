# Orbit HUD validation

Orbit is enabled in-world by default. Open **Menu → Orbit settings → Classic top bar** to restore the previous layout. Use **Me → Orbit top bar** in the classic menu to turn Orbit back on. **Classic menus** in Orbit settings keeps the Orbit layout and opens the native menu categories from the rail.

- Hold **F8** for the command wheel. Change the hold key in Orbit settings.
- Press **Shift+F9** to show or hide Fast Travel. **Ctrl+1–9** selects a slot while the arc is open.
- **Auto** selects ring geometry from the active theme. Arcane, Holo, and Soft Orb can also be selected with any active theme.

## Implementation

`RPTopBar` owns the overlay and its pooled controls. It reads parcel, balance, and performance data from the existing viewer, and submits menu commands, locations, landmark travel, and purchases through the native handlers. It samples stats and notifications on a timer. The expanded compass refreshes pins once a second and caps the list at six. Friend pins require opt-in and existing map rights.

Orbit draws its original art with vector geometry. The rail glyphs fit a 16 logical pixel box inside 27–33 pixel controls. Portrait and gauge rings scale with their controls. The drawer shapes, compass dome, maturity marks, and wheel wedges are generated in the UI renderer, so they need no raster assets or slice margins. Their colors come from the active theme palette.

## Native acceptance checklist

- [ ] At 1920×1080 and 3840×2160, check the rail, compass, gauges, wheel, and drawers at 100%, 150%, and 200% UI scale. Switch between a light theme and a dark theme while each drawer is open.
- [ ] Shrink the window until the gauges fold and the rail reduces to a menu button. Check that the profile, location, notifications, and menu are still reachable with keyboard focus.
- [ ] With Orbit and Classic menus, verify that the complete native menu hierarchy is reachable, including nested menus and gated Advanced and Develop entries. Check that stock shortcuts still work, including the build-tool and zoom shortcuts with the travel arc closed.
- [ ] Hold and release the wheel key. Navigate the wheel and its actions by keyboard and with a gamepad. Repeat while Flycam or an editor has focus.
- [ ] Enter a region name, a location SLURL, and a web URL. Check Back, Forward, Home, Region Info, and parcel permissions across a region crossing.
- [ ] Check the Fast Travel confirmation and cancellation paths. Test reorder, local display name, marker recolor, and More Favorites. Open a location whose landmark was deleted or moved after the arc opened.
- [ ] Check the maturity letters and shapes, heading wrap at north, friend-map permissions, and arrival titles. Confirm that changing regions or entering Photo Mode closes transient Orbit UI.
- [ ] Check balance gain and spend, hidden balance, SLT, and Buy L$. Verify the notification counter at 99 and 100, the grouped tray, and Do Not Disturb with unread items.
- [ ] Compare frame time and input latency with Classic top bar and Orbit in the same scene and graphics settings, both idle and while opening the wheel.

## Design distance check

Capture live screenshots of Orbit, classic Aelo, Aurora, Firestorm, and the current official Second Life viewer using the same viewport size and comparable world framing. Put the five captures side by side. Compare the HUD silhouette, control order and spacing, glyph shapes, and typography. Revise any Orbit element whose placement or visual form is too close to a reference. Record the viewer versions and keep the final comparison with the QA results.

Live captures and viewer-level performance measurements require a built viewer.
