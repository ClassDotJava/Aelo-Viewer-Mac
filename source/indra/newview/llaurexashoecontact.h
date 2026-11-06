/** Mesh contact response, independent of renderer. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
namespace AurexaShoeContact {
// Bound the work instead of rejecting dense rigged shoes entirely.
inline int sampleVertex(int vertices,int sample,int count){
 if(vertices<=0||count<=0||sample<0||sample>=count||count>vertices)return -1;
 const auto begin=std::size_t(sample)*std::size_t(vertices)/std::size_t(count);
 const auto end=std::size_t(sample+1)*std::size_t(vertices)/std::size_t(count);
 // Deterministic jitter within disjoint strata avoids a fixed stride repeatedly
 // hitting just one foot or one side of a densely interleaved mesh.
 const std::uint32_t seed=std::uint32_t(sample)*2654435761u+1013904223u;
 return int(begin+std::size_t(seed)%(end-begin));
}
inline bool validSkinWeights(const float* weights,int joints){
 if(!weights||joints<=0)return false;
 float sum=0.f;
 for(int i=0;i<4;++i){
  if(!std::isfinite(weights[i])||weights[i]<0.f||weights[i]>=float(joints))return false;
  sum+=weights[i]-std::floor(weights[i]);
 }
 return sum>0.00001f;
}
// PBR opaque surfaces ignore legacy TE alpha and base-color alpha. Blended and
// masked PBR surfaces use their resolved material alpha; legacy uses TE alpha.
inline bool visibleFace(float legacyAlpha,bool pbr,bool opaque,float materialAlpha){
 const float alpha=pbr?(opaque?1.f:materialAlpha):legacyAlpha;
 return std::isfinite(alpha)&&alpha>=.15f;
}
// Assign each vertex once, to its nearest foot. Distances are in agent-space meters.
inline int sampleFoot(float leftDistanceSquared,float rightDistanceSquared,float leftHeight,float rightHeight){
 if(!std::isfinite(leftDistanceSquared)||!std::isfinite(rightDistanceSquared)||!std::isfinite(leftHeight)||!std::isfinite(rightHeight))return -1;
 const int foot=leftDistanceSquared<=rightDistanceSquared?0:1;
 const float distance=foot?rightDistanceSquared:leftDistanceSquared,height=foot?rightHeight:leftHeight;
 return distance<.36f&&height>-1.f&&height<.55f?foot:-1;
}
inline float advance(float current,float correction,float clearance,float maximum,float smoothing){
 if(!std::isfinite(current)||!std::isfinite(correction)||!std::isfinite(clearance)||!std::isfinite(maximum)||!std::isfinite(smoothing))return std::isfinite(current)?current:0.f;
 const float target=std::clamp(current+correction+std::clamp(clearance,-.05f,.1f),-.3f,std::clamp(maximum,.05f,.5f));
 float result=current+(target-current)*(1.f-std::exp(-.35f/std::clamp(smoothing,.1f,2.f)));
 return std::abs(result-current)<.004f?current:result;
}
}
