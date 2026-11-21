/* Browser pixel fixture of the shared native protected-ornament geometry. */
window.drawDecorationFit=(c,im,row,W,H,{topCap=true,bottomCap=true,surface=null}={})=>{
 const m=row.margins,wide=['chat','nametag'].includes(row.kind),chat=row.kind==='chat',cap=wide?20:120;
 const hw=im.width-m[0]-m[2],hh=im.height-m[1]-m[3],mw=Math.min(hw*.5,im.width/3),mh=Math.min(hh*.5,im.height/3);
 let f=Math.max(0,Math.min(1,cap/Math.max(1,...m),(W-20)/(m[0]+m[2]+mw)));
 if(!wide)f=Math.min(f,Math.max(1,H-20)/(m[1]+m[3]+mh));
 const cx=(m[0]+im.width-m[2])/2,cy=(m[1]+im.height-m[3])/2;
 const x=[6,6+Math.round(m[0]*f),Math.round(W/2-mw*f/2),Math.round(W/2+mw*f/2),W-6-Math.round(m[2]*f),W-6];
 const lo=chat&&!topCap?-2:6+Math.round(m[1]*f),hi=chat&&!bottomCap?H+2:H-6-Math.round(m[3]*f);
 const center=chat?lo+Math.floor((hi-lo)/2):Math.round(H/2),half=Math.min(Math.round(mh*f*.5),Math.max(0,Math.floor((hi-lo)/2)));
 const y=[chat&&!topCap?-2:6,lo,center-half,center+half,hi,chat&&!bottomCap?H+2:H-6];
 const u=[0,m[0],cx-mw/2,cx+mw/2,im.width-m[2],im.width],v=[0,m[1],cy-mh/2,cy+mh/2,im.height-m[3],im.height];
 c.save();c.beginPath();c.rect(0,0,W,H);c.clip();
 if(surface){const l=4+Math.round(m[0]*f),r=W-4-Math.round(m[2]*f),t=topCap?4+Math.round(m[1]*f):0,b=bottomCap?H-4-Math.round(m[3]*f):H;c.fillStyle=surface;c.fillRect(l,t,r-l,b-t);}
 for(let r=0;r<5;r++)for(let col=0;col<5;col++){
  if(r>0&&r<4&&col>0&&col<4||r===0&&!topCap||r===4&&!bottomCap)continue;
  const horizontal=col===1||col===3,vertical=r===1||r===3,length=horizontal?x[col+1]-x[col]:y[r+1]-y[r],natural=horizontal?(u[col+1]-u[col])*f:(v[r+1]-v[r])*f;
  let tiles=horizontal||vertical?Math.max(1,Math.min(25,Math.round(length/Math.max(4,natural)))):1;if(tiles%2===0)tiles++;
  for(let tile=0;tile<tiles;tile++){
   const a=tile/tiles,b=(tile+1)/tiles,flip=tile%2!==0,left=horizontal?x[col]+Math.round(a*length):x[col],right=horizontal?x[col]+Math.round(b*length):x[col+1],top=vertical?y[r]+Math.round(a*length):y[r],bottom=vertical?y[r]+Math.round(b*length):y[r+1];
   if(right<=left||bottom<=top)continue;
   c.save();c.translate(horizontal&&flip?right:left,vertical&&flip?bottom:top);c.scale(horizontal&&flip?-1:1,vertical&&flip?-1:1);
   c.drawImage(im,u[col],v[r],u[col+1]-u[col],v[r+1]-v[r],0,0,right-left,bottom-top);c.restore();
  }
 }c.restore();
};
