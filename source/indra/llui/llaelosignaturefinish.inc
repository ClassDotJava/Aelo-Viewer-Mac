// SPDX-License-Identifier: LGPL-2.1-only
// Window materials for the two edge-driven HUDs. UI coordinates stay fixed.
namespace SignatureFinish
{
using Isoline::Paper;
using AeloAppearance::rgb;
using AurexaProfileDraw::mix;
inline bool riftMotion=true, cardMotion=true;

inline Paper paper(std::string_view id)
{
    const bool dark=AeloAppearance::wildCardDark;
    Paper p(isRift(id) || dark);
    p.rift=isRift(id);
    p.wildCard=isWildCard(id);
    p.face=rgb(p.rift?0x17152B:dark?0x16191D:0xFFF6E3);
    p.ink=rgb(p.rift?0xF7F5FF:dark?0xFFF3D8:0x241A15);
    p.raised=rgb(p.rift?0x211D39:dark?0x22252B:0xFFFBEF);
    p.rule=rgb(p.rift?0x746998:dark?0x98733E:0xB99862);
    p.muted=rgb(p.rift?0xC1BBD9:dark?0xD5C7B0:0x665441);
    return p;
}
inline LLColor4 accent(const Paper& p)
{
    return rgb(p.rift?0xCEB9FF:AeloAppearance::wildCardDark?0xF0C478:0x932130);
}
// Opposite bevels remain the same size as the window is resized.
inline void bevel(const LLRect& r,F32 cut,const LLColor4& top,const LLColor4& bottom)
{
    const F32 l=F32(r.mLeft),t=F32(r.mTop),b=F32(r.mBottom),e=F32(r.mRight);
    cut=llmin(cut,.35f*llmin(r.getWidth(),r.getHeight()));
    const AurexaProfileDraw::EdgePoint corners[]={
        {l,b,-.71f,-.71f},{e-cut,b,.38f,-.92f},{e,b+cut,.92f,-.38f},
        {e,t,.71f,.71f},{l+cut,t,-.38f,.92f},{l,t-cut,-.92f,.38f}};
    AurexaProfileDraw::fillContour(r,top,bottom,6,[&](S32 i){return corners[i];});
}
inline void plate(const Paper& p,const LLRect& box,const LLColor4& line,const LLColor4& fill,
                  F32 alpha,F32 size=7.f)
{
    if(box.isEmpty())return;
    if(p.rift)
    {
        bevel(box,size,mix(line,rgb(0xDDEAFF),.24f)%alpha,line%alpha);
        LLRect inner(box);inner.stretch(-1);
        if(!inner.isEmpty())bevel(inner,size-.5f,mix(fill,p.ink,.028f)%alpha,fill%alpha);
    }
    else Isoline::plate(box,size,line%alpha,fill%alpha);
}

inline void diamond(S32 x,S32 y,S32 size,const LLColor4& color)
{
    const LLRect box(x-size,y+size,x+size,y-size);
    const AurexaProfileDraw::EdgePoint tips[]={{F32(x),F32(y-size),0,-1},{F32(x+size),F32(y),1,0},
        {F32(x),F32(y+size),0,1},{F32(x-size),F32(y),-1,0}};
    AurexaProfileDraw::fillContour(box,color,color,4,[&](S32 i){return tips[i];});
}
// Small title ornaments use the clear span between the title and controls.
// Each facet is drawn at UI resolution, including on high-DPI displays.
inline void ornament(const Paper& p,S32 cx,S32 cy,S32 header,F32 time,F32 alpha)
{
    const F32 unit=llmin(1.f,(header-5.f)/18.f);
    const auto point=[&](F32 x,F32 y){gGL.vertex2f(cx+unit*x,cy+unit*y);};
    const auto tint=[&](const LLColor4& color){gGL.color4fv((color%alpha).mV);};
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    gGL.begin(LLRender::TRIANGLES);
    if(p.rift)
    {
        // Rotating bipyramid. Faces turn around a fixed vertical spine.
        const F32 spin=.5f*time;
        const auto violet=rgb(0x9162F8),aqua=rgb(0x96F5FF);
        for(S32 i=0;i<6;++i)
        {
            const F32 a=spin+F_TWO_PI*i/6.f,b=a+F_TWO_PI/6.f;
            const F32 ax=7.f*std::cos(a),bx=7.f*std::cos(b);
            if(bx<=ax)continue;
            const F32 ay=2.4f*std::sin(a),by=2.4f*std::sin(b);
            const F32 light=.5f+.5f*std::cos((a+b)*.5f+1.4f);
            const auto face=mix(violet,aqua,light*light);
            tint(rgb(0xF3EEFF));point(0,9);
            tint(face);point(ax,ay);
            tint(mix(p.face,face,.68f));point(bx,by);
            tint(rgb(0x634BCB));point(0,-9);
            tint(mix(p.face,face,.54f));point(bx,by);
            tint(mix(face,p.ink,.36f));point(ax,ay);
        }
    }
    else
    {
        // Printed backs fan open in sequence beneath a garnet diamond.
        const bool dark=AeloAppearance::wildCardDark;
        const auto stock=dark?rgb(0x262328):rgb(0xFFF7E4);
        const auto gold=dark?rgb(0xF0C884):rgb(0x976D35);
        for(S32 side:{-1,1,0})
        {
            const F32 tilt=side*(.37f+.12f*std::sin(time*2.f+.42f*side));
            const F32 c=std::cos(tilt),s=std::sin(tilt);
            const auto card=[&](F32 x,F32 y)
            {
                point(x*c+(y+6.f)*s+side*3.f,y*c-x*s-(side?1.f:0.f));
            };
            const auto sheet=[&](F32 w,F32 h,const LLColor4& ink)
            {
                tint(ink);
                card(-w,-h);card(w,-h);card(w,h);
                card(-w,-h);card(w,h);card(-w,h);
            };
            sheet(5.5f,7.6f,gold);
            sheet(4.45f,6.55f,side?mix(stock,gold,.3f):stock);
            tint(side?gold:dark?rgb(0xFF7B76):rgb(0xAB2134));
            card(0,4);card(-2.6f,0);card(0,-4);
            card(0,4);card(0,-4);card(2.6f,0);
        }
    }
    gGL.end();
    gGL.color4f(1.f,1.f,1.f,1.f);
}

inline void edge(const Paper& p,const LLRect& r,F32 time,F32 alpha)
{
    if(r.getWidth()<60 || r.getHeight()<9)return;
    const F32 t=(p.rift?riftMotion:cardMotion)?time:0.f;
    const S32 y=r.mTop-1;
    const S32 x=r.getCenterX()+ll_round((r.getWidth()*.5f-22)*std::sin(t));
    const auto light=p.rift?rgb(0xD8F7FF):rgb(0xF8D684);
    for(S32 i=-4;i<=4;++i)
        gl_rect_2d(x+i*3-1,y+1,x+i*3+2,y,light%(alpha*(1.f-.21f*std::abs(i))));
}
inline void window(const Paper& p,const LLRect& r,F32 alpha,bool animate=true)
{
    if(r.isEmpty() || alpha<=0.f)return;
    plate(p,r,p.rule,p.face,alpha,p.rift?12.f:10.f);
    const F32 t=Isoline::phase(animate && (p.rift?riftMotion:cardMotion));
    if(r.getWidth()>=112 && r.getHeight()>=64)
    {
        const auto metal=p.rift?rgb(0xA596FF):p.rule;
        const S32 y=r.mBottom+4,cx=r.getCenterX();
        // Hairline rails sit inside the bottom margin, clear of resize handles.
        gl_rect_2d(r.mLeft+15,y+1,cx-10,y,metal%(.45f*alpha));
        gl_rect_2d(cx+10,y+1,r.mRight-15,y,metal%(.45f*alpha));
        diamond(cx,y,3,accent(p)%alpha);
        for(S32 sign:{-1,1})
        {
            const S32 side=sign<0?r.mLeft+2:r.mRight-3;
            const S32 height=llmin(52,r.getHeight()/4);
            if(p.rift)
            {
                // A pair of light pulses travels up the crystal cuts.
                const S32 track=ll_round((.5f+.5f*std::sin(2.f*t+.7f*sign))*(height-6));
                const S32 at=sign<0?r.mBottom+12+track:r.mTop-12-track;
                gl_rect_2d(side,at+5,side+1,at-5,metal%(.55f*alpha));
                gl_rect_2d(side,at+2,side+1,at-2,rgb(0xCCF6FF)%alpha);
            }
            else
            {
                gl_rect_2d(side,r.mTop-10,side+1,r.mTop-10-height,metal%(.38f*alpha));
                gl_rect_2d(side,r.mBottom+10+height,side+1,r.mBottom+10,metal%(.38f*alpha));
            }
            diamond(cx+sign*7,y,1,metal%alpha);
        }
    }
    if(t!=0.f)edge(p,r,t,alpha);
}
inline void title(const Paper& p,const LLRect& r,S32 header,F32 wordsTo,F32 keys,bool front,F32 alpha)
{
    const S32 y=r.mTop-header;
    gl_rect_2d(r.mLeft+3,y+1,r.mRight-3,y,p.rule%(.6f*alpha));
    const S32 l=llmax(r.mLeft+10,ll_round(wordsTo)+12),e=llmin(r.mRight-16,ll_round(keys)-10);
    if(e-l<55 || header<16)return;
    const S32 x=(l+e)/2, mid=r.mTop-header/2;
    const auto foil=p.rift?accent(p):p.rule;
    const F32 t=Isoline::phase(front && (p.rift?riftMotion:cardMotion));
    const S32 gap=p.rift?13:19;
    const auto glint=p.rift?rgb(0xBAEDFF):rgb(0xFFD697);
    for(S32 sign:{-1,1})
    {
        const S32 length=(e-l)/2-gap;
        const S32 from=x+sign*gap,to=from+sign*length;
        gl_rect_2d(llmin(from,to),mid+1,llmax(from,to),mid,foil%(.36f*alpha));
        if(length<24)continue;
        const S32 pos=from+sign*(4+ll_round((length-8)*(.5f+.5f*std::sin(t))));
        gl_rect_2d(pos-3,mid+1,pos+4,mid,glint%(.57f*alpha));
        diamond(from,mid,2,foil%alpha);
        if(length>55)
        {
            const S32 end=from+sign*llmin(length-8,35);
            for(S32 dy:{-3,3})
                gl_rect_2d(llmin(from,end),mid+dy+1,llmax(from,end),mid+dy,foil%(.18f*alpha));
        }
    }
    ornament(p,x,mid,header,t,alpha*(front?1.f:.67f));
}
inline void button(const Paper& p,const LLRect& r,bool solid,bool focus,F32 down,F32 heat,F32 alpha,bool rim)
{
    const F32 lit=llclamp(heat+.45f*down,0.f,1.f);
    const auto foil=accent(p);
    const auto fill=solid?mix(foil,p.ink,.16f*lit):mix(p.raised,foil,.13f*lit);
    if(!rim && !solid && !focus && lit<.01f)return;
    plate(p,r,focus?foil:mix(p.rule,foil,lit),fill,alpha,p.rift?6.f:8.f);
    if(lit>.02f && r.getWidth()>36 && r.getHeight()>=20)
    {
        const S32 middle=r.getCenterX();
        const S32 half=ll_round((r.getWidth()*.5f-10.f)*lit);
        const auto edgeInk=solid?p.face:p.rift?rgb(0xCFF2FF):p.rule;
        const S32 y=down>.35f?r.mBottom+2:r.mTop-3;
        gl_rect_2d(middle-half,y+1,middle+half,y,edgeInk%(.72f*lit*alpha));
    }
}
inline void draw(const Paper& p,Surface role,const LLRect& r,F32 alpha,F32 hover,bool animate)
{
    switch(role)
    {
        case Surface::Window: case Surface::TopBar: case Surface::Compass:
        case Surface::Dock: case Surface::VerticalDock:return window(p,r,alpha,animate);
        case Surface::Panel: case Surface::Chat:return plate(p,r,p.rule,p.raised,alpha);
        case Surface::Field: case Surface::FieldFocused:
            return plate(p,r,role==Surface::FieldFocused?accent(p):p.rule,p.face,alpha);
        default:break;
    }
    button(p,r,false,role==Surface::Selected||role==Surface::UtilitySelected,
           role==Surface::Pressed||role==Surface::UtilityPressed?1.f:0.f,hover,alpha,true);
}
}
