# Aelo Roleplay overhaul

Open **World → Roleplay Mode**. Choose **Dashboard** from the HUD or **World → Roleplay settings**. The viewer keeps its active theme. The HUD follows that theme’s palette and artwork, and its Compact button and title bar control density and position. Energy starts off. Food and Drink run independently and share one bar until you split them in Settings.

- **Overview** shows current needs, the local health history, active drains, simulation pause and shortcuts.
- **Zones** draws snapped boxes and polygons. Use the overhead camera or your existing camera, assign an object, choose presence, sit or click activation, and edit positions and corners on the grid. Ctrl+Z and Ctrl+Y work during polygon drawing and drag edits. Existing object assignments remain available under Home objects. When a Closet zone exists, the wardrobe lock uses the zone boundary.
- **Bed rest** shows a progress ring while resting and a countdown after completion. The default 12-second rest restores up to 3 points each of Health and Sanity, plus Energy when enabled. Use **Sit on assigned object** with a linked bed or **On presence** for a pose that leaves the avatar standing in the zone. Manual and AFK pause suspend recovery.
- **Food & Drink** has paged cards and a searchable list. Learn a worn or selected inventory item, save the recipe, then place a serving spot at your current position inside a Kitchen zone. Nearby serving spots use the same cooldown, daily limit and variety rules as worn food. JSON packs use local recipes and stock category icons.
- **Setup** offers starter rooms, a previewable Studio Apartment plan, and optional backup. Restored portable layouts are templates that you place again. Exact inventory matches and world bindings stay local. Local recipes take priority when a backup has the same keyword.
- **Roleplay Party** opens in the verified Watch Together panel. Enable it, invite a linked Aelo user, and choose a share level per person after they accept. Serve a recipe when the other avatar is nearby. Each offer has one serving and needs the recipient’s acceptance.

The Windows kit uses the incremental builder. Mac uses the matching source kit and workflow. Backup requires the updated Decoration Shop service. Party also requires the updated Watch Together service. Publish the Roleplay privacy disclosure from the shop and link to it before distributing the updated viewer. [Linden Lab Third-Party Viewer Policy](https://secondlife.com/corporate/third-party-viewers)

## Native acceptance checklist

- At 1920×1080 and 3840×2160, switch live between White Matte, Moonveil, Gothic Eclipse and Lofi Afterhours with the dashboard and HUD open. Compare the HUD, main menus, toolbars, buttons, tabs and scrollbars before and after enabling RP. Test 100% and 200% UI scale, Compact, horizontal, six meters and Reduced Motion.
- Load a four-stat account save, move the HUD, relog, change avatars, toggle AFK and manual pause, and confirm optional offline decay uses its cap. Use Debug to exercise each drain, regeneration, collapse and Bed recovery.
- Draw, move, resize and rotate zones. Test overlapping shapes, parcel borders, a moved or deleted anchor, teleport, relog, imported zone templates and a legacy home-object assignment. Try wardrobe changes from inventory, outfits and attachment menus inside and outside the Closet.
- Search and page through 1,000 or more recipes. Test exact inventory matches, ambiguous keywords, automatic and manual food, cooldown across relog, serving spot range, and duplicate or malformed imports.
- Connect two updated viewers. Verify no Party values before permission, Health-only visibility, revocation, SL block hiding, Aelo block denial, one-use shared servings and reconnect behavior. Verify backup ownership, merge, delete and conflict recovery with disposable accounts.
