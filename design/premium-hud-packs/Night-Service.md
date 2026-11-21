# Night Service

Upload `Night-Service.zip` from **Decoration Shop → Owner Studio → Uploads → Themes**. For an existing Night Service listing, use **Update → Save update** with the new ZIP. The pack keeps its `night_service` ID and existing purchases. New listings can select **Premium** and set the theme price. Apply the theme from **Aelo Studio → Themes**.

The current ZIP declares Night Service's frame margins, source DPI, icon slot and decoration sizes. If the shop reports a legacy manifest, replace the old upload with this ZIP. To repackage the existing artwork without regenerating it, run `py -3.12 -B design/premium-hud-packs/make_night_service.py --manifest-only`.

The new viewer build adds the train and its reflection to Home and login, and registers the amber signal cursor and the collection's name and chat effects. Older clients receive the artwork roles they support. **Animate premium themes** and **Reduce interface motion** control the animation. A custom wallpaper takes precedence.

The separate Decoration Collection includes the Last Train banner, Subway Tile avatar border, profile background and frame, street sign name tag, chat pack, name and text effects, and six looping stickers. The collection starts at L$950 and individual stickers start at L$150.

The four masters in `Night-Service-Masters` use the built-in ImageGen tool. The production prompts asked for a rainy New York street with brownstones, a deli, and empty elevated tracks, a separate three-car silver train with lit windows, a six-piece sheet of New York objects, and a brushed steel material swatch. Run `py -3.12 -B design/premium-hud-packs/make_night_service.py` to regenerate the ZIP, decoration atlases, and preview.
