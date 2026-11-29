"""Weather activation and suppression wiring; GPU coverage lives in the CJS fixture."""
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


class WeatherVisibility(unittest.TestCase):
    def test_preset_and_effect_sliders_enable_the_visible_preview(self):
        source=(NV/'llaeloweather.cpp').read_text(encoding='utf-8')
        # Presets switch weather on (except Clear); dragging an effect above zero does too.
        self.assertIn('gSavedSettings.setBOOL("AeloWeatherEnabled",id!="clear")',source)
        self.assertIn('if(at>0.f&&name!="AeloWeatherSpeed")gSavedSettings.setBOOL("AeloWeatherEnabled",true)',source)
        window=source[source.index('void Floater::draw()'):]
        for setting in ('AeloWeatherRain','AeloWeatherSnow','AeloWeatherFog','AeloWeatherWetness'):
            self.assertIn('"'+setting+'"',window)

    def test_ui_explains_every_condition_that_can_hide_or_pause_weather(self):
        source=(NV/'llaeloweather.cpp').read_text(encoding='utf-8')
        status=source[source.index('void Floater::draw()'):]
        for text in ('Weather off.','deferred renderer','photo isolation','Roof above camera','all effects at zero','Reduce Motion or speed zero'):
            self.assertIn(text,status)
        self.assertIn('AeloPhoto::isolatingSubjects()',status)
        self.assertIn('sheltered&&gSavedSettings.getBOOL("AeloWeatherShelter")',status)

    def test_rain_and_snow_fall_in_the_world_and_respect_depth(self):
        shader=(NV/'app_settings/shaders/class1/deferred/postDeferredTonemap.glsl').read_text(encoding='utf-8')
        # Drops sit on rings around the camera's vertical axis and fall along world Z,
        # so the view turning or tilting does not bend them.
        self.assertIn('float along=radius/across;',shader)
        self.assertIn('if(along>=distanceToSurface)continue;',shader)
        self.assertIn('float fy=(point.z+time*9.0)/rowHeight;',shader)
        self.assertIn('vec2 cell=vec2(mod(floor(fx),columns),floor(fy));',shader)
        self.assertNotIn('vec2 plane=vec2(dot(point,right),dot(point,up))',shader)
        self.assertIn('if(dot(aeloWeather,vec4(1.0))+snowCover<=0.0)return color',shader)

    def test_ground_builds_up_and_reflects(self):
        shader=(NV/'app_settings/shaders/class1/deferred/postDeferredTonemap.glsl').read_text(encoding='utf-8')
        source=(NV/'llaeloweather.cpp').read_text(encoding='utf-8')
        # Puddles reflect through the depth buffer; footsteps ripple; snow settles on upward faces.
        self.assertIn('vec3 aeloWeatherReflect(',shader)
        self.assertIn('uniform vec4 aeloWeatherSteps[16]',shader)
        self.assertIn('vec2 aeloWeatherStepRipples(',shader)
        self.assertIn('snowDepth*=1.0-0.7*press',shader)
        # Avatars keep a light, realistic version of the weather.
        self.assertIn('float aeloWeatherOnBody(vec3 world)',shader)
        self.assertIn('snowDepth=mix(snowDepth,min(snowDepth,dusting),onBody)',shader)
        # Screen derivatives are taken before any branch.
        self.assertLess(shader.index('vec3 normal=normalize(cross(dFdx(world),dFdy(world))'),shader.index('if(!isSky&&distanceToSurface<220.0)'))
        self.assertIn('if(rain>0.f)soak=llmin(1.f,soak+dt*',source)
        self.assertIn('if(snow>0.f)cover=llmin(1.f,cover+dt*snow/80.f)',source)
        self.assertIn('for(;n<maxSteps;++n)packed[n*4+3]=1.0e6f;',source)


if __name__=='__main__':unittest.main()
