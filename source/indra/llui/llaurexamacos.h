/** Static macOS-inspired glass controls. SPDX-License-Identifier: LGPL-2.1-only */
#pragma once
#include "llrender2dutils.h"
#include <cmath>
#include <string>
namespace AurexaMacOS {
// Geometry follows UI scale; no enlarged bitmap edges or continuous animation.
inline void rounded(const LLRect& b,F32 radius,const LLColor4& color,bool fill) {
 if(b.getWidth()<2 || b.getHeight()<2)return;
 radius=llmin(radius,F32(llmin(b.getWidth(),b.getHeight()))*.5f);
 F32 px[36],py[36];S32 n=0;
 for(S32 corner=0;corner<4;++corner){
  const F32 x=F32(corner<2?b.mRight:b.mLeft)+(corner<2?-radius:radius);
  const F32 y=F32(corner==0||corner==3?b.mTop:b.mBottom)+(corner==0||corner==3?-radius:radius);
  for(S32 j=0;j<=8;++j){const F32 a=(F32(corner)*90.f+F32(j)*11.25f)*.0174532925f;
   px[n]=x+radius*std::sin(a);py[n++]=y+radius*std::cos(a);}
 }
 const S32 cx=(b.mLeft+b.mRight)/2,cy=(b.mTop+b.mBottom)/2;
 for(S32 i=0;i<n;++i){const S32 k=(i+1)%n;
  if(fill)gl_triangle_2d(cx,cy,ll_round(px[i]),ll_round(py[i]),ll_round(px[k]),ll_round(py[k]),color,true);
  else gl_line_2d(ll_round(px[i]),ll_round(py[i]),ll_round(px[k]),ll_round(py[k]),color);
 }
}
inline void pane(const LLRect& box,F32 alpha,bool card=false) {
 LLRect b=box;b.stretch(-2);
 if(!card){LLRect shadow=b;shadow.mTop-=3;shadow.mBottom-=3;rounded(shadow,14.f,LLColor4(.04f,.12f,.20f,alpha*.14f),true);}
 rounded(b,card?10.f:14.f,LLColor4(.86f,.95f,.98f,alpha*(card?.74f:.88f)),true);
 rounded(b,card?10.f:14.f,LLColor4(1.f,1.f,1.f,alpha*.66f),false);
 LLRect inset=b;inset.stretch(-1);
 rounded(inset,card?9.f:13.f,LLColor4(.45f,.65f,.76f,alpha*.19f),false);
}
inline void button(const LLRect& box,F32 alpha,bool selected,bool pressed,F32 hover,bool dock=false) {
 LLRect b=box;b.stretch(-2);const F32 radius=dock?12.f:8.f;
 LLRect shadow=b;shadow.mTop-=2;shadow.mBottom-=2;
 rounded(shadow,radius,LLColor4(.04f,.13f,.22f,alpha*.12f),true);
 const F32 h=llclamp(hover,0.f,1.f);
 const LLColor4 fill=selected?LLColor4(.58f,.79f,.98f,.94f):pressed?LLColor4(.68f,.83f,.91f,.95f):LLColor4(.92f,.98f,1.f,.70f+.20f*h);
 rounded(b,radius,fill%alpha,true);
 rounded(b,radius,selected?LLColor4(.12f,.42f,.83f,alpha*.85f):LLColor4(1.f,1.f,1.f,alpha*(.55f+.30f*h)),false);
}
inline void component(const std::string& part,const LLRect& box,F32 alpha) {
 if(part=="Frame") {LLRect b=box;b.stretch(-2);rounded(b,14.f,LLColor4(1.f,1.f,1.f,alpha*.65f),false);}
 else if(part=="Cradle")pane(box,alpha);
 else button(box,alpha,false,false,0.f,part=="Tile");
}
}
