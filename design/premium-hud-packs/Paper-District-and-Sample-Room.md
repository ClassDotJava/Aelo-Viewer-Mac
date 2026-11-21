# Paper District and Sample Room

Upload `Paper-District.zip` and `Sample-Room.zip` from **Decoration Shop → Owner Studio → Uploads → Themes**. Select **Premium** and enter the price for each theme. The IDs `paper_district` and `sample_room` let you replace the art in place with a future ZIP. Keep them when updating an existing listing.

For a published theme, open the same screen and click **Update** beside its name. Upload the matching ZIP and click **Save update**. This preserves purchases and the current visibility. **Hide** takes it off sale and keeps it downloadable for premium owners. **Delete** permanently removes the pack and its entitlements. Buyers' transaction records and the separately listed decoration collection stay in the shop. Update the Railway shop service before uploading the new ZIPs.

The shop deployment carries separate, optional Decoration Collections. Each one includes a banner, avatar border, profile background, profile frame, name tag, chat pack, name effect, text effect, and six animated profile stickers. The starting price for each collection is L$950 and individual stickers start at L$150. No customer or entitlement records are replaced by the catalog addition.

Select an owned theme from **Aelo Studio → Themes → Owned**. To test an unpacked theme, use **Copy themes folder** and **Refresh** in the same gallery. **Use previous theme** returns to your previous style. **Follow theme** uses the theme cursor. A custom login or Home wallpaper takes precedence. **Animate premium themes** controls the artwork animation, and **Reduce interface motion** freezes it. A viewer update is required once for theme text contrast, native cursors, animated artwork, text effects, and the login animation. Subsequent art and layout changes within the theme format can use an updated ZIP.

## Artwork sources

The built-in ImageGen tool created the four PNG masters in `Paper-and-Sample-Masters`. The production prompts specified:

- A physical pop-up cardstock city in cobalt, warm ivory, and vermilion, with a paper sun, miniature buildings, and a small plane. Leave a darker space at left for the login controls.
- A transparent grid of the folded plane, miniature skyline, ticket, creased stars, townhouse, and street corner.
- An overhead streetwear cutting table with real washed-black denim, cream dressmaking paper, brass pins, silver shears, russet thread, and a measuring tape. Leave a quiet dark space at left for the login controls.
- A transparent grid of the swing tag, frayed denim swatch, russet thread, peel-up label, tape, and a piece of tailor's chalk.

Run `py -3.12 design/premium-hud-packs/make_paper_and_sample.py` from the kit root to regenerate the ZIPs, login posters, previews, and bundled decoration assets. The preview boards show the packaged textures with sample tool icons and labels.
