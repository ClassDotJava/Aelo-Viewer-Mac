/**
 * @file postDeferredTonemap.glsl
 *
 * $LicenseInfo:firstyear=2024&license=viewerlgpl$
 * Second Life Viewer Source Code
 * Copyright (C) 2024, Linden Research, Inc.
 *
 * This library is free software; you can redistribute it and/or
 * modify it under the terms of the GNU Lesser General Public
 * License as published by the Free Software Foundation;
 * version 2.1 of the License only.
 *
 * This library is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public
 * License along with this library; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301  USA
 *
 * Linden Research, Inc., 945 Battery Street, San Francisco, CA  94111  USA
 * $/LicenseInfo$
 */

/*[EXTRA_CODE_HERE]*/

out vec4 frag_color;

uniform sampler2D diffuseRect;

in vec2 vary_fragcoord;

#ifdef GAMMA_CORRECT
uniform float gamma;
#endif

vec3 linear_to_srgb(vec3 cl);
vec3 toneMap(vec3 color);

vec3 clampHDRRange(vec3 color);

// Original Aurexa grade, applied in display space and returned to linear space
// before the existing gamma/CAS path. UI is rendered later and is not graded.
uniform vec4 aurexa_fx; // vignette, grain, chromatic displacement, vibrance
uniform vec4 aurexa_levels; // black, white, gamma, lifted blacks
uniform vec2 aurexa_lut_params; // blend, animation seed
uniform sampler2D aurexa_lut;
uniform float aurexa_rp_desaturation;
uniform vec4 aurexa_grade; // strength, contrast, saturation, warmth
uniform int aurexa_cutout; // diffuseRect alpha is photo coverage only in this pass
uniform int aurexa_black_background; // preserve the live isolation backdrop
uniform sampler2D depthMap;
uniform vec4 aeloWeather; // rain, snow, distance mist, surface sheen
uniform vec4 aeloWeatherWind; // world X/Y drift, animation clock, reserved
uniform mat4 aeloWeatherInvProjection;
uniform mat4 aeloWeatherInvView;

vec3 aeloWeatherHash(vec3 p)
{
    return fract(sin(vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6))))*43758.5453);
}
vec3 aeloWeatherColor(vec3 color)
{
    if(dot(aeloWeather,vec4(1.0))<=0.0)return color;
    float depth=texture(depthMap,vary_fragcoord).r;
    vec4 view=aeloWeatherInvProjection*vec4(vary_fragcoord*2.0-1.0,depth*2.0-1.0,1.0);
    vec3 position=view.xyz/max(abs(view.w),0.00001);
    float distanceToSurface=depth>=0.999999?512.0:min(length(position),512.0);
    vec3 ray=normalize(position);
    vec3 origin=(aeloWeatherInvView*vec4(0.0,0.0,0.0,1.0)).xyz;
    vec3 direction=normalize(mat3(aeloWeatherInvView)*ray);
    vec3 world=(aeloWeatherInvView*vec4(position,1.0)).xyz;
    vec3 fogColor=mix(vec3(0.28,0.34,0.42),vec3(0.58,0.64,0.71),aeloWeather.y);
    float fog=1.0-exp(-aeloWeather.z*0.035*distanceToSurface);
    color=mix(color,fogColor,min(fog,0.94));
    // Geometry derivatives keep the wet-light response on actual horizontal
    // surfaces; no material assets, textures or simulator properties are edited.
    vec3 normal=normalize(cross(dFdx(world),dFdy(world))+vec3(0.000001));
    if(depth<0.999999&&aeloWeather.w>0.0)
    {
        float upward=pow(abs(normal.z),6.0);
        float grazing=pow(1.0-abs(dot(normal,-direction)),3.0);
        vec2 cell=floor(world.xy*0.7);
        vec2 centre=aeloWeatherHash(vec3(cell,0.0)).xy;
        float radius=length(fract(world.xy*0.7)-centre);
        float ripple=pow(max(0.0,sin(radius*44.0-aeloWeatherWind.z*7.0)),12.0)*exp(-radius*4.0);
        float wet=aeloWeather.w*upward;
        color=color*(1.0-0.18*wet)+vec3(0.20,0.26,0.34)*wet*(0.12+grazing*0.65+ripple*0.12*aeloWeather.x);
    }
    // Layered world-anchored billboards. Testing a tiny sphere at six isolated
    // 3D ray points missed almost every flake, especially near the avatar.
    // Project gravity/wind into the camera plane; depth still rejects particles
    // behind opaque geometry. The near layer also works in small outdoor spaces.
    float rain=0.0,snow=0.0;
    vec3 right=normalize(aeloWeatherInvView[0].xyz),up=normalize(aeloWeatherInvView[1].xyz);
    vec3 drift=vec3(-aeloWeatherWind.xy,0.0);
    if(aeloWeather.x+aeloWeather.y>0.0)for(int layer=0;layer<6;++layer)
    {
        float sampleDistance=0.4*exp2(float(layer)*1.05);
        if(sampleDistance>=distanceToSurface)continue;
        vec3 point=origin+direction*sampleDistance;
        float time=aeloWeatherWind.z;
        vec2 plane=vec2(dot(point,right),dot(point,up));
        if(aeloWeather.x>0.0)
        {
            vec3 velocity=drift+vec3(0.0,0.0,8.0);
            vec2 field=plane*vec2(3.2,1.1)+vec2(dot(velocity,right)*3.2,dot(velocity,up)*1.1)*time;
            vec3 seed=aeloWeatherHash(vec3(floor(field),float(layer)+13.0));
            vec2 delta=fract(field)-mix(vec2(0.2),vec2(0.8),seed.xy);
            float drop=(1.0-smoothstep(0.004,0.014,abs(delta.x)))*(1.0-smoothstep(0.12,0.32,abs(delta.y)));
            rain+=drop*(0.28+0.72*seed.x)*mix(0.25,1.0,min(sampleDistance/8.0,1.0));
        }
        if(aeloWeather.y>0.0)
        {
            vec3 velocity=drift*0.4+vec3(0.0,0.0,0.65);
            vec2 field=plane*1.35+vec2(dot(velocity,right),dot(velocity,up))*time*1.35;
            vec3 seed=aeloWeatherHash(vec3(floor(field),float(layer)+41.0));
            vec2 delta=fract(field)-mix(vec2(0.22),vec2(0.78),seed.xy);
            delta+=sin(vec2(time*0.8,time*0.6)+seed.xy*6.283)*0.055;
            float radius=mix(0.045,0.09,seed.z);
            snow+=(1.0-smoothstep(radius*0.35,radius,length(delta)))*mix(0.3,1.0,min(sampleDistance/8.0,1.0));
        }
    }
    color+=vec3(0.42,0.52,0.65)*min(rain*aeloWeather.x,0.75);
    color=mix(color,vec3(0.85,0.91,1.0),min(snow*aeloWeather.y*0.85,0.9));
    return max(color,vec3(0.0));
}
vec3 aurexaColorGrade(vec3 color)
{
    if (aurexa_grade.x <= 0.0) return color;
    vec3 c = linear_to_srgb(clamp(color, vec3(0.0), vec3(1.0)));
    // Gentle S-curve preserves pure black and white instead of hard clipping them.
    c += (aurexa_grade.y - 1.0) * 2.0 * (c - 0.5) * c * (1.0 - c);
    float y = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(y), c, aurexa_grade.z);
    c *= vec3(1.0 + 0.10 * aurexa_grade.w, 1.0 + 0.02 * aurexa_grade.w, 1.0 - 0.10 * aurexa_grade.w);
    c = clamp((c-aurexa_levels.x)/max(.05,aurexa_levels.y-aurexa_levels.x),0.0,1.0);
    c = pow(c,vec3(1.0/max(.2,aurexa_levels.z)));
    float maximum=max(c.r,max(c.g,c.b)),minimum=min(c.r,min(c.g,c.b));
    c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.0+aurexa_fx.w*(1.0-(maximum-minimum)));
    c=mix(c,vec3(.16),aurexa_levels.w);
    c=clamp(c,0.0,1.0);
    if(aurexa_lut_params.x>0.0){
        float blue=c.b*15.0,lo=floor(blue),hi=min(15.0,lo+1.0);
        vec2 uv0=vec2((lo*16.0+c.r*15.0+.5)/256.0,(c.g*15.0+.5)/16.0);
        vec2 uv1=vec2((hi*16.0+c.r*15.0+.5)/256.0,(c.g*15.0+.5)/16.0);
        c=mix(c,mix(texture(aurexa_lut,uv0).rgb,texture(aurexa_lut,uv1).rgb,fract(blue)),aurexa_lut_params.x);
    }
    if (aurexa_fx.x > 0.0)
    {
        vec2 centered = vary_fragcoord * 2.0 - 1.0;
        c *= 1.0 - aurexa_fx.x * smoothstep(.25, 1.5, dot(centered, centered));
    }
    if (aurexa_fx.y > 0.0)
    {
        float noise = fract(sin(dot(gl_FragCoord.xy + vec2(aurexa_lut_params.y), vec2(12.9898, 78.233))) * 43758.5453) - .5;
        c += noise * aurexa_fx.y * .10;
    }
    c = clamp(c, vec3(0.0), vec3(1.0));
    vec3 low = c / 12.92;
    vec3 high = pow((c + 0.055) / 1.055, vec3(2.4));
    vec3 linearColor = mix(low, high, step(vec3(0.04045), c));
    return mix(color, linearColor, aurexa_grade.x);
}

#ifdef GAMMA_CORRECT
vec3 legacyGamma(vec3 color)
{
    vec3 c = 1. - clamp(color, vec3(0.), vec3(1.));
    c = 1. - pow(c, vec3(gamma)); // s/b inverted already CPU-side

    return c;
}
#endif

void main()
{
    //this is the one of the rare spots where diffuseRect contains linear color values (not sRGB)
    vec4 diff = texture(diffuseRect, vary_fragcoord);
    if ((aurexa_cutout != 0 && diff.a <= 0.0) ||
        (aurexa_black_background != 0 && all(lessThanEqual(abs(diff.rgb), vec3(0.000001))))) {
        frag_color = vec4(0.0, 0.0, 0.0, diff.a);
        return;
    }
    if(aurexa_grade.x>0.0 && aurexa_fx.z>0.0){
        vec2 delta=(vary_fragcoord-.5)*aurexa_fx.z*aurexa_grade.x*.006;
        vec4 red=texture(diffuseRect,clamp(vary_fragcoord+delta,0.0,1.0));
        vec4 blue=texture(diffuseRect,clamp(vary_fragcoord-delta,0.0,1.0));
        // Shift color inside opaque subjects, never across the cutout or hair
        // coverage edge. Hidden background RGB must not become a colored rim.
        if(aurexa_cutout == 0 || min(diff.a,min(red.a,blue.a)) >= 0.999){
            diff.r=red.r;
            diff.b=blue.b;
        }
    }

    diff.rgb=aeloWeatherColor(diff.rgb);
#ifndef NO_POST
    diff.rgb = aurexaColorGrade(toneMap(diff.rgb));
#else
    diff.rgb = aurexaColorGrade(clamp(diff.rgb, vec3(0.0), vec3(1.0)));
#endif

#ifdef GAMMA_CORRECT
    diff.rgb = linear_to_srgb(diff.rgb);

#ifdef LEGACY_GAMMA
    diff.rgb = legacyGamma(diff.rgb);
#endif

#endif

    if (aurexa_rp_desaturation > 0.0)
    {
        float gray = dot(diff.rgb, vec3(0.2126, 0.7152, 0.0722));
        diff.rgb = mix(diff.rgb, vec3(gray), aurexa_rp_desaturation);
    }
    diff.rgb = clamp(diff.rgb, vec3(0.0), vec3(1.0)); // We should always be 0-1 past this point

    //debugExposure(diff.rgb);
    frag_color = diff;
}

