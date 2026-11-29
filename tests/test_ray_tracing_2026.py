"""Ray-traced lighting is wired end to end. Never builds a viewer."""
import pathlib
import unittest

NV = pathlib.Path(__file__).resolve().parents[1] / 'source' / 'indra' / 'newview'


class RayTracing(unittest.TestCase):
    def test_shader_traces_bounce_light_and_contact_shadows(self):
        shader = (NV / 'app_settings' / 'shaders' / 'class1' / 'deferred' / 'postDeferredTonemap.glsl').read_text(encoding='utf-8')
        for piece in ('uniform sampler2D normalMap;', 'bool aeloRayMarch(', 'vec3 aeloRayBounce(', 'vec3 aeloRayContact(',
                      'if(aeloRay.x>0.0)return aeloRayContact(aeloRayBounce(color));'):
            self.assertIn(piece, shader)

    def test_viewer_binds_normals_and_settings(self):
        pipeline = (NV / 'pipeline.cpp').read_text(encoding='utf-8')
        self.assertIn('shader->enableTexture(LLShaderMgr::NORMAL_MAP,mRT->deferredScreen.getUsage())', pipeline)
        self.assertIn('if(rayNormals>=0)gGL.getTexUnit(rayNormals)->unbind', pipeline)
        look = (NV / 'llaelolook.cpp').read_text(encoding='utf-8')
        self.assertIn('LLStaticHashedString("aeloRay")', look)
        self.assertIn('LLStaticHashedString("aeloRaySun")', look)
        self.assertIn('{"ultra", "Ultra (ray traced)"', look)
        settings = (NV / 'app_settings' / 'settings.xml').read_text(encoding='utf-8')
        for key in ('AeloRayTracing', 'AeloRayQuality', 'AeloRayContactShadows'):
            self.assertIn('<key>%s</key>' % key, settings)
        window = (NV / 'llfloateraelosettings.cpp').read_text(encoding='utf-8')
        self.assertIn('"AeloRayTracing", false, Kind::Toggle', window)
        # One swatch per look, plus Custom.
        self.assertIn('std::array<std::pair<LLColor4, LLColor4>, 8> swatches', window)


if __name__ == '__main__':
    unittest.main()
