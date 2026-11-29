"""Regression checks for the native appearance assets and clean camera controls."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
INDRA = ROOT / "source/indra"
VIEWER = INDRA / "newview"
XUI = VIEWER / "skins/default/xui/en"


class AppearanceTests(unittest.TestCase):
    def test_premium_manifest_tokens_and_artwork_resolve(self):
        themes = json.loads((VIEWER / "app_settings/aurexa_theme_manifests.json").read_text())["themes"]
        skin = VIEWER / "skins/default/textures"
        aliases = {entry.get("name"): entry.get("file_name") for entry in ET.parse(skin / "textures.xml").getroot()}
        source = (INDRA / "llui/llaeloappearance.h").read_text()
        native = (INDRA / "llui/llaelonativeoriginals.h").read_text(encoding="utf-8")
        for theme_id, theme in themes.items():
            if not theme["premium"]:
                continue
            with self.subTest(theme=theme_id):
                self.assertEqual(theme["id"], theme_id)
                self.assertIn(f'Theme{{"{theme_id}",', source)
                self.assertIn(theme["button_style"]["family"], {"arcane", "holo", "soft_orb", "carbon", "paper_ink"})
                self.assertIn(theme["button_style"]["shape"], {"round", "capsule", "bevel", "blade", "shield",
                                                              "ticket", "step", "stamp", "square", "oval"})
                self.assertIn(theme["button_style"]["detail"], range(9))
                self.assertIn(theme["hud"]["frame_style"], {"organic", "glossy", "block"})
                for name in ("surface", "frame", "text", "accent"):
                    color = theme["palette"][name]
                    self.assertEqual(len(color), 4)
                    self.assertTrue(all(isinstance(value, (int, float)) and 0 <= value <= 1 for value in color))
                # Native premium themes paint their login form from their own
                # artwork (llpanellogin.cpp themedChrome) and need no Surface.
                required = [theme["login"]["poster"], f"AurexaStudio70_{theme_id}"]
                if f'{{"{theme_id}"' not in native:
                    required.append(f"AurexaLogin70_{theme_id}_Surface")
                for alias in required:
                    self.assertTrue((skin / aliases[alias]).is_file(), alias)

    def test_trial_buttons_fit_their_panel_without_overlap(self):
        gallery = ET.parse(XUI / "floater_aurexa_theme.xml").getroot()
        bar = gallery.find(".//panel[@name='theme_trial']")
        self.assertEqual(bar.get("visible"), "false")
        width, height = int(bar.get("width")), int(bar.get("height"))
        spans = []
        for child in bar:
            left, top = int(child.get("left")), int(child.get("top"))
            right, bottom = left + int(child.get("width")), top + int(child.get("height"))
            self.assertTrue(0 <= left < right <= width and 0 <= top < bottom <= height)
            spans.append((left, right))
        self.assertTrue(all(first[1] <= second[0] for first, second in zip(spans, spans[1:])))

    def test_themes_share_one_gallery_with_appearance_controls(self):
        gallery = ET.parse(XUI / "floater_aurexa_theme.xml").getroot()
        controls = {element.get("name") for element in gallery.iter()}
        self.assertTrue({"theme_grid_scroll", "theme_filters", "theme_import_folder", "cursor_style",
                         "appearance_shape", "appearance_left_controls", "premium_theme_motion"} <= controls)
        self.assertFalse({"standard_gallery", "premium_gallery", "hud_pack_gallery", "gallery_packs"} & controls)
        settings = ET.parse(VIEWER / "app_settings/settings.xml").getroot()
        keys = {element.text for element in settings.iter("key")}
        self.assertIn("AeloCursorStyle", keys)
        self.assertNotIn("AeloAppearanceEnabled", keys)
        self.assertNotIn("AeloUnifiedThemeGallery", keys)

    def test_new_included_themes_and_glasshouse_trim_have_local_art(self):
        skin = VIEWER / "skins/default/textures"
        images = {item.get("name"): item.get("file_name") for item in ET.parse(skin / "textures.xml").getroot()}
        themes = json.loads((VIEWER / "app_settings/aurexa_theme_manifests.json").read_text(encoding="utf-8"))["themes"]
        for key in ("night_drive", "porcelain"):
            self.assertFalse(themes[key]["premium"])
            for alias in (themes[key]["login"]["poster"], "AurexaThemeCard_" + key, "AurexaThemeCard_" + key + "_selected"):
                self.assertTrue((skin / images[alias]).is_file())
        for part in ("Vine", "VineLeft", "VineRight"):
            self.assertTrue((skin / images["AurexaGlasshouse_" + part]).is_file())
        dock = (INDRA / "llui/llaurexaglass.h").read_text(encoding="utf-8")
        self.assertIn("AeloGlasshouse::dock(controls, clip, alpha, horizontal, inward)", dock)

    def test_orbit_dock_plates_follow_controls_and_labels_ease_in(self):
        orbit = (VIEWER / "llrptopbar.cpp").read_text(encoding="utf-8")
        draw = orbit.split("void Orbit::draw()", 1)[1]
        self.assertLess(draw.index("backdrop(nav,"), draw.index("const auto paintAction"))
        self.assertLess(draw.index("backdrop(bounds,"), draw.index("const auto paintAction"))
        self.assertIn("if (dock == 2) include(bounds, mOverflow);", draw)
        self.assertIn("mRailReveal * (94.f - size * .5f)", orbit)
        self.assertIn("ink % opacity", draw)
        self.assertIn("mCompassFrame.draw(compass, mCompass", draw)

    def test_modern_and_matte_docks_use_legacy_outlines_and_a_flat_bottom_strip(self):
        glass = (INDRA / "llui/llaurexaglass.h").read_text(encoding="utf-8")
        outline = glass.split("inline LLUIImagePtr outlineDockImage", 1)[1].split("inline void draw", 1)[0]
        self.assertIn("AeloModernOutline", outline)
        self.assertIn("AeloModernLightOutline", outline)
        strip = glass.split("inline void outlineDockBackdrop", 1)[1].split("inline void dockBackdrop", 1)[0]
        self.assertIn("gGL.vertex2i(clip.mLeft, bottomY)", strip)
        self.assertIn("gGL.vertex2i(clip.mRight, bottomY)", strip)
        self.assertIn("gl_rect_2d(clip.mLeft, bottomY + 1, clip.mRight, bottomY", strip)
        backing = glass.split("inline void dockBackdrop", 1)[1].split("inline void buttonChrome", 1)[0]
        self.assertIn("outlineDockBackdrop(controls, clip, alpha, horizontal)", backing)
        orbit = (VIEWER / "llrptopbar.cpp").read_text(encoding="utf-8")
        toolbar = (INDRA / "llui/lltoolbar.cpp").read_text(encoding="utf-8")
        self.assertIn("if (outlineDock)\n            AurexaGlass::outlineDockButton", orbit)
        self.assertIn("AurexaGlass::outlineDockImage(true)", toolbar)
        self.assertIn("getParent()->localRectToOtherView(getParent()->getLocalRect(), &clip, this)", toolbar)

    def test_premium_scene_decorations_are_linked_across_the_viewer_and_shop(self):
        skin = VIEWER / "skins/default/textures"
        aliases = {item.get("name"): item.get("file_name") for item in ET.parse(skin / "textures.xml").getroot()}
        theme_registry = (INDRA / "llui/llaeloappearance.h").read_text(encoding="utf-8").split("collectionThemes{", 1)[1].split("};", 1)[0]
        manifest = json.loads((VIEWER / "app_settings/aurexa_theme_manifests.json").read_text(encoding="utf-8"))
        local = json.loads((VIEWER / "app_settings/aurexa_stickers.json").read_text(encoding="utf-8"))
        shop = ROOT / "Decoration-Shop"
        if not shop.is_dir():
            self.skipTest("The source-only Mac kit does not include the Decoration Shop repository.")
        catalogs = [json.loads((path / "catalog.json").read_text(encoding="utf-8"))
                    for path in (shop, shop / "Decoration-Shop")]
        previews = json.loads((shop / "previews/animations.json").read_text(encoding="utf-8"))
        slots = {"theme", "bundle", "banner", "border", "nametag", "sticker", "chat", "text_effect"}
        for key in ("deep_current", "velvet_hour"):
            theme = manifest["themes"][key]
            self.assertTrue(theme["premium"])
            self.assertIn(f'Theme{{"{key}",', theme_registry)
            for alias in (theme["login"]["poster"], f"AurexaStudio70_{key}", f"AurexaSticker_{key}_stickers"):
                self.assertTrue((skin / aliases[alias]).is_file(), alias)
            sticker = next(item for item in local if item["id"] == key + "_stickers")
            self.assertEqual(sticker["atlas_cols"] * sticker["atlas_rows"], sticker["frames"] * sticker["variants"])
            for catalog in catalogs:
                collection = {item["id"]: item for item in catalog if item.get("collection") == key}
                self.assertEqual({item["kind"] for item in collection.values()}, slots)
                self.assertEqual(len(collection), len(slots))
                self.assertEqual(collection[sticker["id"]], sticker)
                self.assertEqual(set(collection[key+"_bundle"]["components"].values()),
                                 {key+"_"+kind for kind in ("banner", "border", "nametag")})
            for kind in ("banner", "border", "nametag", "chat", "text_effect"):
                item = key + "_" + kind
                self.assertEqual(previews[item], 12)
                files = [skin / aliases[f"AurexaDecor_{item}_{frame}"] for frame in range(12)]
                self.assertTrue(all(frame.is_file() for frame in files))
                self.assertEqual(len({hashlib.sha256(frame.read_bytes()).digest() for frame in files}), 12)

    def test_premium_scene_materials_reach_native_buttons_and_the_compass(self):
        skin = VIEWER / "skins/default/textures"
        aliases = {item.get("name"): item.get("file_name") for item in ET.parse(skin / "textures.xml").getroot()}
        for key, material in (("deep_current", "AurexaDeepCurrent_Water"), ("velvet_hour", "AurexaVelvetHour_Velvet")):
            self.assertEqual(struct.unpack_from(">II", (skin / aliases[material]).read_bytes(), 16), (512, 512))
            states = [(skin / aliases[f"AurexaPremium_{key}_{part}"]).read_bytes()
                      for part in ("Control", "Hover", "Selected", "DockTile")]
            self.assertEqual(len(set(states)), 4)
        scenes = (INDRA / "llui/llaelopremiumscenes.h").read_text(encoding="utf-8")
        button = scenes.split("inline void button(", 1)[1].split("inline void dock(", 1)[0]
        self.assertIn("materialFace(inner, theme", button)
        orbit = (VIEWER / "llrptopbar.cpp").read_text(encoding="utf-8")
        self.assertIn("face.texture.get(), face.uv, 2.6f", orbit)
        self.assertIn("AeloPremiumScenes::compass(mCompass, premiumScene", orbit)

    def test_premium_scene_login_cards_draw_behind_native_controls(self):
        skin = VIEWER / "skins/default/textures"
        aliases = {node.get("name"): node for node in ET.parse(skin / "textures.xml").getroot()}
        for key in ("deep_current", "velvet_hour"):
            surface = aliases[f"AurexaLogin70_{key}_Surface"]
            self.assertTrue(surface.get("file_name").endswith("/LoginPanel.png"))
            self.assertEqual(struct.unpack_from(">II", (skin / surface.get("file_name")).read_bytes(), 16), (256, 256))
            self.assertEqual((surface.get("scale.left"), surface.get("scale.right")), ("32", "224"))
        login = ET.parse(XUI / "panel_login.xml").getroot()
        for panel, surface in (("login_card", "login_card_surface"), ("login_news", "news_surface")):
            self.assertEqual(login.find(f".//panel[@name='{panel}']")[0].get("name"), surface)
        source = (VIEWER / "llpanellogin.cpp").read_text(encoding="utf-8")
        draw = source.split("void LLPanelLogin::draw()", 1)[1].split("bool LLFloaterAurexaLoginBackground::postBuild()", 1)[0]
        before, after = draw.split("LLPanel::draw();", 1)
        self.assertIn('AurexaGlass::loginImage(isCard ? "Surface" : "Card")', before)
        # Native premium themes joined the form-artwork group later.
        self.assertIn('usesFormArtwork = nativeTheme || style == "glasshouse" ||', before)
        self.assertIn('AeloPremiumScenes::style(style) != AeloPremiumScenes::Style::None', before)
        self.assertIn("if (!themedChrome && !usesFormArtwork && !AurexaGlass::artStyle().empty())", after)

    def test_macos_theme_uses_scene_blur_with_opaque_fallback(self):
        macos = (INDRA / "llui/llaurexamacos.h").read_text(encoding="utf-8")
        renderer = (VIEWER / "llviewerdisplay.cpp").read_text(encoding="utf-8")
        self.assertIn("sampleScene(inner, radius - 1.f", macos)
        self.assertIn(".39f, .92f) : 1.f", macos)
        self.assertIn("tokens.glassBackdrop", renderer)
        themes = json.loads((VIEWER / "app_settings/aurexa_theme_manifests.json").read_text(encoding="utf-8"))
        palette = themes["themes"]["macos"]["palette"]

        def luminance(rgb):
            return sum(weight * (channel / 12.92 if channel <= .04045 else ((channel + .055) / 1.055) ** 2.4)
                       for channel, weight in zip(rgb, (.2126, .7152, .0722)))

        contrast = (luminance(palette["surface"]) + .05) / (luminance(palette["text"]) + .05)
        self.assertGreaterEqual(contrast, 4.5)

    def test_window_motion_reuses_close_callbacks_and_transforms_clip(self):
        floater = (INDRA / "llui/llfloater.cpp").read_text(encoding="utf-8")
        registry = (INDRA / "llui/llfloaterreg.cpp").read_text(encoding="utf-8")
        clip = (INDRA / "llui/lllocalcliprect.cpp").read_text(encoding="utf-8")
        self.assertIn("gGL.scalef(motion.scale, motion.scale, 1.f)", floater)
        self.assertIn("case CloseAction::Hosted: window->closeHostedFloater()", floater)
        self.assertIn("startCloseMotion(LLFloater::CloseAction::Hosted)", registry)
        self.assertIn("transform.x(F32(rect.mLeft))", clip)

    def test_original_assets_match_manifest_and_retired_art_is_unbound(self):
        manifest = json.loads((VIEWER / "app_settings/aurexa_appearance_assets.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["license"], "CC0-1.0")
        self.assertEqual(len(manifest["assets"]), 56)
        cursor_paths = {asset["path"] for asset in manifest["assets"]}
        for style in ("frost", "rose"):
            for name in ("pointer", "hand"):
                self.assertIn(f"res/aelo_{style}_{name}.cur", cursor_paths)
                for size in (32, 64, 128):
                    self.assertIn(f"cursors_mac/aelo_{style}_{name}_{size}.png", cursor_paths)
        for item in manifest["assets"]:
            path = VIEWER / item["path"]
            data = path.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"], item["path"])
            if path.suffix == ".cur":
                self.assertEqual(struct.unpack_from("<HHH", data), (0, 2, 3))
                self.assertEqual([data[6 + i * 16] for i in range(3)], [32, 64, 128])
        textures = VIEWER / "skins/default/textures/textures.xml"
        bound = {entry.get("file_name") for entry in ET.parse(textures).getroot()}
        retired = {name.removeprefix("skins/default/textures/") for name in manifest["retired_texture_paths"]}
        self.assertTrue(retired)
        self.assertFalse(retired & bound)

    def test_clean_view_changes_layout_without_stopping_navigation(self):
        studio = (VIEWER / "llaelophotostudio.cpp").read_text(encoding="utf-8")
        visibility = studio.split("void LLFloaterAeloPhotoStudio::setCleanView", 1)[1].split("void ", 1)[0]
        self.assertIn("layoutWorkspace()", visibility)
        self.assertNotIn("setNavigation", visibility)
        shortcut = next(line for line in studio.splitlines() if "key=='U'&&mask==" in line)
        self.assertIn("setCleanView(!mClean)", shortcut)
        self.assertNotIn("setNavigation", shortcut)
        viewer = (VIEWER / "llviewerwindow.cpp").read_text(encoding="utf-8")
        show_ui = viewer.split("void LLViewerWindow::setUIVisibility", 1)[1].split("bool LLViewerWindow::getUIVisibility", 1)[0]
        self.assertIn("if (!AeloFlycam::active())", show_ui)


if __name__ == "__main__":
    unittest.main()
