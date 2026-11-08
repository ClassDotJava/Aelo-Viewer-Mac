# Moonveil artwork prompts — 0.83

Generated with the built-in **imagegen** tool. The selected PNGs were copied
unchanged into the project; their original files remain in the Codex generated
images folder. Transparent outputs preserve the generated alpha channel. Native
controls, SVG ornaments and audio are authored separately in the source kit.

All four final files live under
`source/indra/newview/skins/default/textures/aurexa/moonveil/`.

## Initial artwork (superseded by the monochrome revision below)

### moonveil.png — background and banner

Create one production background artwork for a premium virtual-world viewer theme
called Moonveil, inspired only by this described palette and mood: soft dusty
blush pink, pale mauve, cool charcoal blue-gray gothic moonlight and tiny black
bats. Original artwork, no Discord branding or logos. A very wide horizontal 3:1
composition. The left 60 percent is softly luminous matte blush pink with
extremely subtle cloud wisps and restrained fine silver lunar arcs, deliberately
calm and clean for dark overlaid interface text. The right 40 percent gradually
becomes deep charcoal storm clouds around an exquisitely detailed pale blue-gray
full moon, with a few small crisp flying bat silhouettes. Painterly moonlit clouds,
refined fine grain, elegant modern gothic aesthetic, restrained contrast
transition between pink and charcoal, no central circular emblem, no frames, no
lettering, no UI, no watermark. Keep the moon fully inside the right region with
breathing room. This is a finished raster art asset, landscape wide banner, not a
screenshot or mockup.

## AvatarBorder.png — transparent portrait border

Use case: stylized-concept. Create a finished premium avatar portrait border
texture, square 1:1 PNG with a genuinely transparent background and fully
transparent center. A broken ring of expressive charcoal-black ink brush strokes,
silver blue-gray lunar dust, small black bats and a pale dusty-blush hairline
orbit. Inspired by romantic soft pink and dark moon-cloud aesthetics. One large
broken crescent arc around the outside of a circular portrait opening, rough
refined ink edges, a luminous realistic blue-gray crescent moon integrated into
the upper-left outer arc, small bat silhouettes at lower right. The central
circular opening (at least 72 percent of full image diameter) is entirely clear
alpha, with NO paint, NO fog, NO gray fill, NO white fill, no checkerboard. Artwork
stays in the outer ring with room to avoid clipping. Original high quality digital
ink and moonstone texture, elegant modern gothic, restrained blush highlights. No
text, no logos, no Discord icon, no portrait, no person, no UI, no shadows extending
into the center.

## ProfileFrame.png — transparent card and window frame

Use case: stylized-concept. Create a finished premium profile card FRAME texture,
portrait 2:3 PNG with genuine transparent background and a fully transparent
rectangular center. Rounded tall rectangular outer frame made of refined
charcoal-black ink brush marks, fine moonstone silver detail, restrained dusty
blush pink lines, small black bats and a realistic pale blue-gray crescent moon at
the top-right corner. A little storm-cloud brush texture only in the outer corners.
Center opening occupies at least 82 percent of image width and 87 percent of image
height and is COMPLETELY clear alpha; keep all decorative paint on narrow outer
edges and corner medallions. No interior backdrop, no person, no portrait, no text,
no icon, no Discord branding, no white or gray center, no checkerboard. The frame
is elegant painterly premium gothic, delicate rather than chunky, cohesive with
blush-pink and charcoal moonlit interface artwork. Outer edges stay within canvas.

## NameTag.png — overhead name backdrop

Use case: stylized-concept. Create a finished premium in-world name tag backdrop,
very wide landscape 3.2:1 PNG, genuine transparent background outside a rounded
rectangular plaque. The plaque has a clear clean readable deep charcoal blue-gray
center across the left 78 percent; extremely subtle dark cloud texture, no
separate inner black box, no text. A delicate dusty-blush border and moonstone-silver
worn ink edges. At the far right edge only, a luminous blue-gray full moon emerging
from charcoal storm clouds, a few crisp tiny flying bats, restrained blush rim
light. Keep the moon and all brighter artwork in the rightmost 20 percent so names
placed in the center remain legible. The left side should also have open dark
space for an avatar icon to be added later. Refined original digital painting,
modern romantic gothic, elegant premium quality, related to blush pink and charcoal
moon theme. No text, no mockup, no character, no portrait, no Discord logo or icon,
no UI labels, no watermark. Rounded exterior corners must have real alpha
transparency, not white pixels.


## Monochrome revision — current delivered assets

Mode: built-in imagegen, style-transfer edits, preserving generated PNG bytes.
The four edited outputs replace the corresponding workspace files listed above.
The pre-revision files are preserved in `moonveil-fix-backup-083-20261107`.
The generated originals remain in
`C:/Users/ethan/.codex/generated_images/01a1ae9b-18c8-7a81-ba56-6f9860997904/`:

- `moonveil.png`: `exec-9e4ad381-2551-45bd-ace0-2c6691429b6c.png`
- `AvatarBorder.png`: `exec-b0b8c65f-a586-42e0-8fca-18dc687d95fe.png`
- `ProfileFrame.png`: `exec-6bb9ceae-aebf-4903-879b-1d88d32be6b6.png`
- `NameTag.png`: `exec-8394a123-e574-4f62-a91b-da8cd4afd7f2.png`

Background prompt:

Use case: style-transfer. Edit target: supplied Moonveil wide background artwork. Preserve its wide 3:1 composition, full moon at right, few bat silhouettes, cloud detail and quiet left area. Replace all pink, blush, purple and blue color with strictly neutral black, charcoal, silver and white. Premium minimalist monochrome atmosphere: left two thirds near-black charcoal with a soft smooth graphite gradient and very faint silver orbit lines, transitioning to detailed dark charcoal storm clouds around a crisp white/silver moon at right. Overall predominantly black, with controlled white highlights and readable dark quiet area for white login text. No lettering, no logos, no UI, no checkerboard, no warm or cool color tint. This is the finished background art texture.

Decoration prompt (one call per filename, substituted for `{filename}`):

Use case: style-transfer. Edit target: supplied Moonveil {filename}. Preserve the existing composition, aspect ratio, moon, cloud/ink edges, bat details, and all existing transparent openings and exterior alpha. Convert the entire artwork to strictly neutral black, charcoal, silver, and white, with absolutely no pink, purple, blue, or other color tint. Keep fine silver highlights and deep charcoal contours. For the portrait border and profile frame the center must be completely empty transparent alpha with no cloud/fog/fill, and the surrounding frame should be crisp, clean and usable over any image. For the name tag preserve its solid readable charcoal interior and only the exterior is transparent. Remove any colored speckles/halos from edges. No text, logos, UI or checkerboard. Premium cohesive monochrome lunar decoration.
