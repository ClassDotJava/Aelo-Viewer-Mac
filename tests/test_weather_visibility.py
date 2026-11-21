"""Weather activation and suppression wiring; GPU coverage lives in the CJS fixture."""
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


class WeatherVisibility(unittest.TestCase):
    def test_preset_and_effect_sliders_enable_the_visible_preview(self):
        source=(NV/'llaeloweather.cpp').read_text(encoding='utf-8')
        ui=source[source.index('bool Floater::postBuild()'):source.index('void Floater::draw()')]
        self.assertIn('box->setCommitCallback(',ui)
        self.assertIn('{"rain","snow","fog","wet"}',ui)
        self.assertIn('if(control->getValue().asReal()>0.)gSavedSettings.setBOOL("AeloWeatherEnabled",true)',ui)
        self.assertIn('gSavedSettings.setBOOL("AeloWeatherEnabled",id!="clear")',source)

    def test_ui_explains_every_condition_that_can_hide_or_pause_weather(self):
        source=(NV/'llaeloweather.cpp').read_text(encoding='utf-8')
        status=source[source.index('void Floater::draw()'):]
        for text in ('Weather off.','deferred renderer','transparent/isolation','Roof above camera','all effects at zero','Reduce Motion or speed zero'):
            self.assertIn(text,status)
        self.assertIn('AeloPhoto::isolatingSubjects()',status)
        self.assertIn('sheltered&&gSavedSettings.getBOOL("AeloWeatherShelter")',status)

    def test_particles_use_two_dimensional_billboards_and_preserve_depth_rejection(self):
        shader=(NV/'app_settings/shaders/class1/deferred/postDeferredTonemap.glsl').read_text(encoding='utf-8')
        self.assertIn('if(sampleDistance>=distanceToSurface)continue',shader)
        self.assertIn('sampleDistance=0.4*exp2(',shader)
        self.assertIn('vec2 plane=vec2(dot(point,right),dot(point,up))',shader)
        self.assertIn('vec2 delta=fract(field)-mix(',shader)
        self.assertIn('for(int layer=0;layer<6;++layer)',shader)
        self.assertIn('if(dot(aeloWeather,vec4(1.0))<=0.0)return color',shader)


if __name__=='__main__':unittest.main()
