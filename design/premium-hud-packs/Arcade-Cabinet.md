# Arcade Cabinet

Publish `Arcade-Cabinet.zip` from Decoration Shop → Owner Studio → Uploads → HUD packs. Choose Premium and enter the listing price. Keep the same pack ID to update a previous premium listing in place. The Decoration Shop service needs the included catalog and asset update before it accepts the new artwork roles. Publishing the ZIP and deploying the service are separate steps.

The existing HUD pack viewer can use the seven Orbit artwork roles from the updated shop. Build or install the updated viewer once for window chrome, Home and login, Arcade cursors, and the Arcade decorations. Later art replacements within these roles can be uploaded without a viewer build. The custom cursor follows the theme on Windows and macOS when the cursor preference is **Follow theme**.

The Decoration Collection includes the Starship Marquee banner, CRT Avatar Border, After Hours Profile Background, High Score Profile Frame, Player One Name Tag, Credit In Chat Pack, Scoreboard Name Effect, Pixel Sweep Text Effect, and six animated stickers. The bundle equips the eight slots and unlocks the stickers in Decorate. Its starting price is L$950. Individual stickers start at L$150.

Choose the Arcade pack under **Aelo Studio → HUD packs**. The arcade hall appears on Home and at login. A custom wallpaper takes precedence. Premium Motion and Reduce Motion control the lighting effects. The mouse uses the same native pointer, hand, drag, text and resize states with the Arcade designs.

The preview board illustrates the layout with sample labels. The looping motion sample illustrates the decoration art. The shop serves the actual decoration frames in PNG atlases.

## Artwork sources

The built-in ImageGen tool created the five masters in `Arcade-Cabinet-Masters`. The production asset prompts specified:

- A 1990s arcade hall with a pink starship on a cyan CRT, chrome cabinets, and a dark area for the login controls.
- A four-piece transparent HUD sheet with a CRT marquee, speaker panel, joystick housing, and status screen.
- A wide starship illustration with pixel stars and negative space for profile and nametag text.
- A transparent frame sheet with a square CRT portrait bezel, tall cabinet frame, coin-slot nameplate, and chat trim.
- A transparent sticker sheet with an arcade cabinet, joystick, tokens, robot, rocket, and pixel heart.

Run `make_arcade_art.py Arcade-Cabinet-Masters` with Pillow from this directory to regenerate the ZIP, decoration atlas files, catalog entries, and previews.
