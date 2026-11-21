# Downloadable themes

The pack loader supports local files and downloads from the Decoration Shop.
A viewer with the pack loader can add, replace, and switch packs at runtime.
Packs with window and wallpaper artwork can also style shared viewer windows,
buttons, and the login and Home backgrounds. Chat and profile decorations equip
through the Decoration Shop.

## Try a pack

1. Build or install Aelo once with the HUD pack loader.
2. Open **Aelo Studio → Themes**. Click **Copy themes folder** and paste it into
   Explorer or Finder. On Windows the default folder is
   `%APPDATA%\SecondLife\user_settings\aelo_hud_packs`.
3. Copy a pack's directory into that folder, keeping its `theme.json` beside its PNG files.
4. Click **Refresh**, then choose the theme. Its menu has **Use previous theme**.

| Pack | HUD and motion | Matching decoration direction |
| --- | --- | --- |
| Chromaforge | Two banks of beveled titanium keys, stepped compass, cyan edge glint | Prismatic visor border, foil nameplate, machined-metal banner |
| Lumen Grove | Raised crystal arc, curved compass, orchid sparks | Faceted crystal frame, violet cave banner, animated shard stickers |
| Sunstone Relay | Lower-right console, upper-left compass, warm copper and ceramic, ripple along the trim | Etched compass nameplate, sandstone sunset banner, copper ticket stickers |
| Arcade Cabinet | Chrome control deck, illuminated keys, CRT scoreboard, animated window trim, arcade hall wallpaper and a pixel cursor | Eight profile and chat pieces plus six animated profile stickers |
| Paper District | Folded cardstock tabs, pop-up skyline compass, origami cursor | Cut-paper profile and chat collection with six animated stickers |
| Sample Room | Stitched woven controls, measuring-tape compass, chalk cursor | Denim profile and chat collection with six animated stickers |
| Night Service | Brushed-steel controls, enamel sign compass, moving elevated train | Subway tile portrait border, street sign name tag, and six looping stickers |
| Kitty Hotline | Berry jelly keys, flip-phone compass with paw tracks, looping paw trim | Silver profile frame, Caller ID name tag, glitter ink, and six animated stickers |

The first three examples contain HUD artwork. Arcade Cabinet’s decorations are
in the Decoration Shop catalog. See [Arcade Cabinet](Arcade-Cabinet.md).
See [Paper District and Sample Room](Paper-District-and-Sample-Room.md) for their packs and collections.
See [Night Service](Night-Service.md) and [Kitty Hotline](Kitty-Hotline.md) for their theme ZIPs and matching decorations.

## Author a pack

Use the [Theme Fix Playbook](../../docs/theme-fix-playbook.md) for manifest quality fields,
frame setup, the validation CLI, and the release checklist.

Use one subfolder per pack. Its name must match `id`. Keep `schema` at `1`;
start by copying an example. The five RGB colors are required and the text must
contrast with both surface colors. `layout` controls alignment, inset, spacing,
split, arc, and button/backplate shape. The split separates the first three
visible bottom tools when there is room. The compass can use its own width,
alignment, eleven-point silhouette and bearing track. Narrow screens use the
existing overflow and safe-area rules. The pack cannot change command bindings,
user toolbar order, or avatar HUD attachments.

Optional PNGs are applied over native surfaces. The supported roles
are `dock`, `button`, `hover`, `selected`, `compass`, `drawer`, `status`,
`window`, `wallpaper`, and `motion_art`. Use a 256 or 512 pixel square PNG for `motion_art`.
Lay out 16 transparent frames in a 4 by 4 grid, starting at the upper left. Frame one is also used
with Reduce Motion. Keep the center of the trim readable. Asset filenames are lowercase
ASCII with digits, hyphens or underscores. The loader accepts local PNGs only,
up to 4 MiB and 2048 pixels per side each, with a 4-megapixel total per pack
after resizing to the nearest supported texture sizes.
It reads and decodes on a worker; textures are uploaded when drawn. Reduced
motion and the viewer's premium/adaptive motion options limit decorative motion.
An invalid artwork update leaves the last usable pack visible during the session.

To publish Arcade Cabinet, use the ready-made `Arcade-Cabinet.zip` in this folder.
For another pack, ZIP its folder. Open **Decoration Shop →
Owner Studio → Uploads → Themes**. Select **Free** or **Premium**, enter a price for a
premium pack, and choose **Upload and publish**. Players download through
**Aelo Studio → Themes**. Premium downloads require an owned theme and a
connected shop account. The viewer restores the selected online pack from the
shop on login. Creator stores have no HUD pack upload route in this release.
