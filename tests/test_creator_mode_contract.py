"""Check shipped Creator Mode resources and native integration, without compiling a viewer."""
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / "source/indra/newview"
XUI = NV / "skins/default/xui/en"


class CreatorModeContracts(unittest.TestCase):
    def test_registered_surface_has_a_distinct_parameter_type(self):
        text = (NV / "rpcreatormode/llrpcreatormode.cpp").read_text(encoding="utf-8")
        surface = text.split("class CreatorSurface", 1)[1].split("LLDefaultChildRegistry::Register<CreatorSurface>", 1)[0]
        self.assertRegex(surface, r"struct\s+Params\s*:\s*public\s+LLInitParam::Block<Params,\s*LLPanel::Params>")
        self.assertIn("CreatorSurface(const Params&", surface)
        self.assertIn("static_assert(!std::is_same_v<CreatorSurface::Params,LLPanel::Params>)", surface)

    def test_workspace_bindings_resolve(self):
        cpp = (NV / "rpcreatormode/llrpcreatormode.cpp").read_text(encoding="utf-8")
        resources = [ET.parse(XUI / name).getroot() for name in (
            "floater_rp_creator_mode.xml", "floater_rp_creator_setup.xml")]
        names = {node.get("name") for root in resources for node in root.iter()}
        bindings = set(re.findall(r'getChild<[^>]+>\("([^"]+)"\)', cpp))
        self.assertFalse(bindings - names, f"Missing named XUI controls: {bindings - names}")
        self.assertTrue(any(node.tag == "rp_creator_surface" for node in resources[0].iter()))

    def test_toolbar_and_menu_callbacks_are_registered(self):
        command = ET.parse(NV / "app_settings/commands.xml").getroot().find("command[@name='aelo_creator_mode']")
        self.assertIsNotNone(command)
        cpp = (NV / "rpcreatormode/llrpcreatormode.cpp").read_text(encoding="utf-8")
        for key in ("execute_function", "is_running_function", "is_enabled_function"):
            self.assertIn('"' + command.get(key) + '"', cpp)
        strings = {node.get("name") for node in ET.parse(XUI / "strings.xml").getroot()}
        for key in ("label_ref", "tooltip_ref"):
            self.assertIn(command.get(key), strings)
        self.assertIsNotNone(ET.parse(XUI / "menu_viewer.xml").getroot().find(".//menu_item_check[@name='AeloCreatorMode']"))

    def test_settings_have_types_and_no_duplicate_keys(self):
        expected = {
            "AeloCreatorModeEnabled": "Boolean", "AeloCreatorQuickActions": "Boolean",
            "AeloCreatorModeKey": "S32", "AeloCreatorModeModifiers": "U32",
        }
        root = ET.parse(NV / "app_settings/settings.xml").getroot().find("map")
        nodes = list(root)
        keys = [node.text for node in nodes if node.tag == "key"]
        self.assertEqual(len(keys), len(set(keys)))
        for index, node in enumerate(nodes[:-1]):
            if node.tag == "key" and node.text in expected:
                fields = list(nodes[index + 1])
                typed = {fields[i].text: fields[i + 1].text for i in range(0, len(fields), 2)}
                self.assertEqual(typed["Type"], expected.pop(node.text))
        self.assertFalse(expected)

    def test_cpp_files_are_in_the_cross_platform_target(self):
        cmake = (NV / "CMakeLists.txt").read_text(encoding="utf-8")
        for folder in ("rpcreatormode", "rpmodemanager"):
            for source in (NV / folder).glob("*.cpp"):
                self.assertIn(source.relative_to(NV).as_posix(), cmake)

    def test_local_module_has_no_alternate_network_or_file_writer(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (NV / "rpcreatormode").glob("*.cpp"))
        for disallowed in ("LLCoreHttpUtil", "AurexaShopAPI", "LLHTTPClient", "sendReliable", "std::ofstream", "LLFile::remove"):
            self.assertNotIn(disallowed, text)

    def test_every_creator_payload_is_guarded(self):
        manifest = json.loads((ROOT / "source-lock.json").read_text(encoding="utf-8"))
        guards = manifest["prepared_083_themes_sha256"]
        for folder in ("rpcreatormode", "rpmodemanager"):
            for source in (NV / folder).iterdir():
                name = "indra/newview/" + source.relative_to(NV).as_posix()
                self.assertTrue(name in guards, name)
        for name in ("floater_rp_creator_mode.xml", "floater_rp_creator_setup.xml"):
            relative = "indra/newview/skins/default/xui/en/" + name
            self.assertTrue(relative in guards, relative)


if __name__ == "__main__":
    unittest.main()
