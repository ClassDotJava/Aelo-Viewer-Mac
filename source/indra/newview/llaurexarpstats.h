/** Local RP math, no simulator effects. LGPL-2.1-only. */
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
namespace AurexaRPStats {
using Values=std::array<double,4>;
enum Need {Health,Food,Hygiene,Sanity};
struct Rates {double food=0,hygiene=0,sanity=0,stress=0,healthLoss=0,healthRegen=0,sanityRegen=0,warning=30,critical=10;};
inline double finite(double value,double fallback=100){return std::isfinite(value)?std::clamp(value,0.,100.):fallback;}
inline void step(Values& v,const Rates& r,double elapsed,bool paused){
 for(auto& n:v)n=finite(n);
 if(paused||!std::isfinite(elapsed)||elapsed<=0)return;
 const double dt=std::min(elapsed,2.);
 v[Food]-=r.food*dt;v[Hygiene]-=r.hygiene*dt;
 const auto low=[&](double value){return std::clamp((r.warning-value)/std::max(1.,r.warning),0.,1.);};
 v[Sanity]-=(r.sanity+r.stress*(low(v[Food])+low(v[Hygiene])))*dt;
 if(v[Food]>r.warning&&v[Hygiene]>r.warning)v[Sanity]+=r.sanityRegen*(v[Hygiene]/100.)*dt;
 double critical=0;for(int i=Food;i<=Sanity;++i)critical+=std::clamp((r.critical-v[i])/std::max(1.,r.critical),0.,1.);
 if(critical>0)v[Health]-=r.healthLoss*critical*dt;
 else if(v[Food]>r.warning&&v[Hygiene]>r.warning&&v[Sanity]>r.warning)v[Health]+=r.healthRegen*(v[Food]/100.)*dt;
 for(auto& n:v)n=finite(n);
}
inline bool withinRange(double distance,double radius,bool sameRegion){return sameRegion&&std::isfinite(distance)&&std::isfinite(radius)&&radius>0&&distance>=0&&distance<=radius;}
inline bool wardrobe(bool rp,bool lock,bool nearby,bool temporary,bool detach,bool detachException,bool hud,bool hudException,bool accessory,bool accessoryException){
 return !rp||!lock||nearby||temporary||(detach&&detachException)||(hud&&hudException)||(accessory&&accessoryException);
}
}
