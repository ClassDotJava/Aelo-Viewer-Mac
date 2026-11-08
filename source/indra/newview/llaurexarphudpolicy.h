/** Geometry/animation policies independent of GL and the stat engine. LGPL-2.1-only. */
#pragma once
#include <algorithm>
#include <cmath>
namespace AurexaRPHUDPolicy {
inline double fraction(double value){return std::isfinite(value)?std::clamp(value/100.,0.,1.):0.;}
inline double tween(double shown,double target,double dt,bool reduced){if(reduced)return target;return shown+(target-shown)*(1.-std::exp(-std::clamp(dt,0.,.1)*8.));}
struct Size{int width,height;};
inline Size size(bool horizontal,bool compact,double scale,int columns=4){scale=std::isfinite(scale)?std::clamp(scale,.5,2.):1.;columns=horizontal?std::clamp(columns,1,4):1;const int rows=(4+columns-1)/columns;return {int(std::lround((compact?columns*56+16:horizontal?columns*272+16:300)*scale)),int(std::lround((compact?rows*56+40:rows*72+56)*scale))};}
inline double fit(double scale,int width,int height,Size logical){return std::min({scale,double(std::max(1,width-8))/std::max(1,logical.width),double(std::max(1,height-8))/std::max(1,logical.height)});}
inline int segments(double value,int count=12){return int(std::ceil(fraction(value)*count));}
inline double pulse(double value,double warning,double now,bool reduced){return !reduced&&value<=warning?.78+.22*std::pow(std::sin(now*3.),2):1.;}
}
