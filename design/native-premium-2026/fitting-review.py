"""Read source pixels/metrics and render a browser geometry fixture. No asset edits."""
from pathlib import Path
import json
import re
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
NV=ROOT/'source/indra/newview'
header=(ROOT/'source/indra/llui/llaelonativepremium.h').read_text(encoding='utf-8')
profiles=re.findall(r'CompassSpec\{"([a-z_]+)",([.0-9f,]+)\}',header)
motion_header=(ROOT/'source/indra/llui/llaelonativemotion.h').read_text(encoding='utf-8')
motions={id:dict(kind=kind,period=float(period),amplitude=float(amplitude)) for id,kind,period,amplitude in
         re.findall(r'Profile\{"([a-z_]+)",Kind::([A-Za-z]+),([.0-9]+)f,([.0-9]+)f\}',motion_header)}
manifest=json.loads((NV/'app_settings/aurexa_theme_manifests.json').read_bytes())['themes']
rows=[]
originals={r['id']:r for r in json.loads((HERE/'original-art-bindings.json').read_bytes())['themes']}
for id,values in profiles:
    image=Image.open(NV/f'skins/default/textures/aurexa/native-premium-v1/{id}.png')
    cells=[]
    for cell in range(16):
        col=cell%4;row=3-cell//4
        left=col*image.width//4;bottom=row*image.height//4
        width=(col+1)*image.width//4-left;height=(row+1)*image.height//4-bottom
        top=image.height-bottom-height
        threshold=222 if id=='paper_district' else 96
        coords=[(x,y) for y in range(height) for x in range(width)
                if image.getpixel((left+x,top+y))[3]>=threshold] if cell in (0,4,5,6,8,9,10) else []
        if cell in (4,5,6,8,9,10) and coords:
            pending=set(coords);largest=[]
            while pending:
                queue=[pending.pop()]
                for x,y in queue:
                    for dy in (-1,0,1):
                        for dx in (-1,0,1):
                            point=(x+dx,y+dy)
                            if point in pending:pending.remove(point);queue.append(point)
                if len(queue)>len(largest):largest=queue
            xs,ys=zip(*largest);l,r,b,t=min(xs)-2,max(xs)+2,min(ys)-2,max(ys)+2
            coords=[(x,y) for x,y in coords if l<=x<=r and b<=y<=t]
        if coords:
            xs,ys=zip(*coords)
            bound=[max(0,min(xs)-1),max(0,min(ys)-1),min(width,max(xs)+2),min(height,max(ys)+2)]
        else:bound=[0,0,width,height]
        # A fixture outline of the source alpha; it does not execute C++/OpenGL.
        points=sorted(set(coords)) if cell<4 else []
        def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        lower=[];upper=[]
        for point in points:
            while len(lower)>1 and cross(lower[-2],lower[-1],point)<=0:lower.pop()
            lower.append(point)
        for point in reversed(points):
            while len(upper)>1 and cross(upper[-2],upper[-1],point)<=0:upper.pop()
            upper.append(point)
        cells.append(dict(left=left,top=top,width=width,height=height,bounds=bound,
                          hull=lower[:-1]+upper[:-1]))
    rows.append(dict(id=id,spec=list(map(float,values.replace('f','').split(','))),
                     palette=manifest[id]['palette'],cells=cells,original=originals[id],motion=motions[id]))

template=r'''<!doctype html><meta charset="utf-8"><title>Native fitting review</title>
<style>*{box-sizing:border-box}body{margin:0;background:#171c24;color:#eff3fa;font:16px system-ui}header{height:70px;padding:12px 22px}header small{display:block;color:#b6c2d2;margin-top:3px}main{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:0 16px}canvas{display:block;width:100%;border:1px solid #4b5566;border-radius:10px}</style>
<header>Premium artwork motion and dock fitting<small>Browser geometry preview · native OpenGL and frame-time QA require the user's build</small><select aria-label="Preview theme"></select></header><main></main>
<script>
const rows=__ROWS__,params=new URLSearchParams(location.search),factor=Number(params.get('scale')||1),page=Number(params.get('page')||0);
const selected=params.get('theme'),snapshot=params.has('time'),live=(params.get('animate')==='1'||snapshot)&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
const railMode=params.get('rails')==='1';
const picker=document.querySelector('select');picker.innerHTML='<option value="">All themes · layout review</option>'+rows.map(row=>`<option value="${row.id}">${row.id.replaceAll('_',' ')}</option>`).join('');picker.value=selected||'';
picker.onchange=()=>{let url=new URL(location.href);url.searchParams.set('theme',picker.value);url.searchParams.set('animate',picker.value?'1':'0');location.href=url};
let painting=null,seconds=0;
const artCache=new Map();
function motion(x,y){
 if(!painting||!live)return {dx:0,dy:0,du:0,dv:0,light:1};
 const p=painting.motion,phase=(seconds%p.period)/p.period*Math.PI*2,tau=Math.PI*2,xx=2*x-1,yy=2*y-1,ex=xx**4,ey=yy**4,edge=(ex+ey)/2,wave=Math.sin(phase+x*tau),cross=Math.sin(phase-y*tau),a=p.amplitude;
 const body=.35+.65*edge;let dx=0,dy=0,du=0,dv=0,light=1;
 if(p.kind==='Paper'){dy=a*wave*(.7*ex+.3*ey);dx=a*.28*cross*ex;du=.003*cross;dv=.002*wave;light+=.07*wave*edge}
 else if(['Cloth','Marquee'].includes(p.kind)){dy=a*.85*wave*(.25+.75*ey);du=.008*cross;dv=.006*wave;light+=.12*Math.sin(phase+x*tau*2)*body}
 else if(p.kind==='Water'){dx=a*.45*cross*(.2+.8*ex);dy=a*.6*wave*(.15+.85*ey);du=.012*cross;dv=.009*Math.sin(phase+x*tau*2);light+=.16*Math.sin(phase+x*tau-y*tau)*body}
 else if(['Leaves','Ribbon'].includes(p.kind)){dx=a*.6*wave*(.15+.85*ex);dy=a*cross*(.25+.75*ex);light+=.1*wave*body}
 else if(['Mist','Clouds'].includes(p.kind)){dy=a*wave*(.2+.8*edge);dx=a*.4*cross*(.15+.85*ex);du=.009*Math.sin(phase);dv=.006*wave;light+=.09*cross*body}
 else if(['Neon','Transit'].includes(p.kind))light+=.22*Math.sin(phase-x*tau*2)*body;
 else if(['Metal','Solar'].includes(p.kind))light+=.2*Math.sin(phase-x*tau)*body;
 else{dy=a*.35*wave*ey;light+=.16*Math.sin(phase+x*tau*2+y*tau)*body}
 return{dx,dy,du,dv,light};
}
function animated(c,im,sx,sy,sw,sh,x,y,w,h){
 if(!live||!painting){c.drawImage(im,sx,sy,sw,sh,x,y,w,h);return}
 c.save();for(let yy=0;yy<h;yy+=Math.max(8,h/4))for(let xx=0;xx<w;xx+=8){let ww=Math.min(8,w-xx),hh=Math.min(Math.max(8,h/4),h-yy),p=motion((xx+ww/2)/w,1-(yy+hh/2)/h);c.filter=`brightness(${p.light})`;c.drawImage(im,sx+xx/w*sw,sy+yy/h*sh,ww/w*sw,hh/h*sh,x+xx+p.dx,y+yy-p.dy,ww+.25,hh+.25)}c.restore();
}
document.body.style.fontSize=(16*factor)+'px';document.querySelector('header').style.height=(70*factor)+'px';
const main=document.querySelector('main');main.style.gap=(14*factor)+'px';main.style.padding=`0 ${16*factor}px`;
if(railMode)main.style.gridTemplateColumns='repeat(6,1fr)';
const rgb=(v)=>`rgba(${v.slice(0,3).map(x=>Math.round(x*255)).join(',')},${v[3]??1})`;
function rounded(c,x,y,w,h,r,fill){c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,Math.min(r,w/2,h/2));c.fill()}
const luminance=v=>v.slice(0,3).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
const contrast=(a,b)=>{let x=luminance(a),y=luminance(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
function draw(c,im,cell,sx,sy,sw,sh,x,y,w,h){if(w>0&&h>0)c.drawImage(im,cell.left+sx,cell.top+sy,sw,sh,x,y,w,h)}
function fit(c,im,cell,x,y,w,h){let [l,t,r,b]=cell.bounds,ratio=Math.min(w/(r-l),h/(b-t)),ww=(r-l)*ratio,hh=(b-t)*ratio;draw(c,im,cell,l,t,r-l,b-t,x+(w-ww)/2,y+(h-hh)/2,ww,hh)}
function strip(c,im,cell,x,y,w,h){let[l,t,r,b]=cell.bounds,n=Math.max(4,Math.round(h*(r-l)/(b-t)));for(let xx=x;xx<x+w;xx+=n){let ww=Math.min(n,x+w-xx);draw(c,im,cell,l,t,(r-l)*ww/n,b-t,xx,y,ww,h)}}
function cover(c,art,x,y,w,h){if(!art)return;let[im,l,t,r,b]=art,ratio=Math.max(w/(r-l),h/(b-t)),sw=w/ratio,sh=h/ratio;c.drawImage(im,(l+r-sw)/2,(t+b-sh)/2,sw,sh,x,y,w,h)}
function wide(c,art,x,y,w,h){if(!art)return;let[im,l,t,r,b]=art,natural=h*(r-l)/(b-t),cap=Math.min(w/4,Math.round(natural*.25)),center=Math.min(w/4,Math.round(natural*.16)),xx=[x,x+cap,x+w/2-center/2,x+w/2+center/2,x+w-cap,x+w],u=[0,.25,.42,.58,.75,1];for(let i=0;i<5;i++){let repeat=i===1||i===3?Math.max(2,Math.round(natural*(u[i+1]-u[i]))):xx[i+1]-xx[i];for(let p=xx[i];p<xx[i+1];p+=repeat){let ww=Math.min(repeat,xx[i+1]-p),fraction=ww/repeat;c.drawImage(im,l+(r-l)*u[i],t,(r-l)*(u[i+1]-u[i])*fraction,b-t,p,y,ww,h)}}}
function integrated(c,art,x,y,w,h){let[im,l,t,r,b]=art,cap=Math.min(w/3,h*(r-l)/(b-t)*.12),f=cap/w;const source=u=>u<f?u/f*.12:u>1-f?1-(1-u)/f*.12:.12+(u-f)/(1-2*f)*.76;for(let p=0;p<w;p++){let end=Math.min(w,p+1),a=source(p/w),z=source(end/w);c.drawImage(im,l+a*(r-l),t,(z-a)*(r-l),b-t,x+p,y,end-p,h)}}
function frame(c,im,cell,x,y,w,h,fill,material,veil=.18,compass=false){
 if(live&&painting){let key=[painting.id,cell.left,cell.top,w,h,fill,veil,compass].join(':'),off=artCache.get(key);if(!off){off=document.createElement('canvas');off.width=w;off.height=h;let row=painting;painting=null;rawFrame(off.getContext('2d'),im,cell,0,0,w,h,fill,material,veil,compass);painting=row;artCache.set(key,off)}animated(c,off,0,0,w,h,x,y,w,h)}else rawFrame(c,im,cell,x,y,w,h,fill,material,veil,compass);
}
function rawFrame(c,im,cell,x,y,w,h,fill,material,veil=.18,compass=false){
 let icon=Math.min(w,h)<=96&&w*10<=h*16&&h*10<=w*16,corner=Math.max(8,Math.round(h*(compass ? .30 : .34))),a=icon?Math.round(w*.26):Math.min(corner,Math.round(Math.min(w,h)*.30)),t=icon?Math.round(h*.32):Math.min(corner,Math.round(Math.min(w,h)*.34)),b=icon?Math.round(h*.28):Math.min(corner,Math.round(Math.min(w,h)*.30));
 const map=(v,length,lo,hi,first,last)=>v<lo?v/lo*first:v>hi?length-(1-v)/(1-hi)*last:first+(v-lo)/(hi-lo)*(length-first-last);
 c.beginPath();cell.hull.forEach(([xx,yy],i)=>{let px=x+map((xx+.5)/cell.width,w,.26,.74,a,a),py=y+h-map(1-(yy+.5)/cell.height,h,.28,.68,b,t);i?c.lineTo(px,py):c.moveTo(px,py)});c.closePath();c.fillStyle=fill;c.fill();
 if(material){c.save();c.clip();cover(c,material,x,y,w,h);c.globalAlpha=veil;c.fillStyle=fill;c.fillRect(x,y,w,h);c.restore()}
 let u=[.006,.26,.74,.994],v=[.006,.32,.72,.994],xx=[x,x+a,x+w-a,x+w],yy=[y,y+t,y+h-b,y+h];
 if(!icon){let th=Math.max(2,Math.min(6,Math.floor(t/2)));for(const cy of [y+t/2,y+h-b/2]){const n=Math.max(4,Math.round(th*.40/.17));for(let pos=xx[1];pos<xx[2];pos+=n){let ww=Math.min(n,xx[2]-pos);c.save();c.translate(pos,cy+th/2);c.rotate(-Math.PI/2);draw(c,im,cell,.04*cell.width,.32*cell.height,.17*cell.width,.4*cell.height,0,0,th,ww);c.restore()}}}
 for(let row=0;row<3;row++)for(let col=0;col<3;col++){if(row===1&&col===1||compass&&row===0&&col===1)continue;let px=xx[col],ww=xx[col+1]-px,hh=yy[row+1]-yy[row];if(!icon&&col===1){ww=Math.min(ww,Math.round(hh*.48/(row===0?.32:.28)));px=x+w/2-ww/2}draw(c,im,cell,u[col]*cell.width,v[row]*cell.height,(u[col+1]-u[col])*cell.width,(v[row+1]-v[row])*cell.height,px,yy[row],ww,hh)}
}
const load=(path)=>new Promise(resolve=>{if(!path){resolve(null);return}let im=new Image;im.onload=()=>resolve(im);im.onerror=()=>resolve(null);im.src='../../source/indra/newview/skins/default/textures/'+path});
const loaded=(selected?rows.filter(row=>row.id===selected):rows.slice(page*12,page*12+12)).map(row=>new Promise(resolve=>{let im=new Image();im.onload=async()=>{
 if(row.id==='paper_district'){let clean=document.createElement('canvas');clean.width=im.width;clean.height=im.height;let cc=clean.getContext('2d');cc.drawImage(im,0,0);let pixels=cc.getImageData(0,0,im.width,im.height);for(let p=3;p<pixels.data.length;p+=4){let a=pixels.data[p];pixels.data[p]=a<=208?0:Math.min(255,Math.floor((a-208)*255/36))}cc.putImageData(pixels,0,0);im=clean}
 let el=document.createElement('canvas');el.style.order=rows.indexOf(row);el.width=(railMode?300:620)*factor;el.height=(railMode?440:220)*factor;main.append(el);let c=el.getContext('2d');c.scale(factor,factor);c.imageSmoothingQuality='high';
 const original=row.original,images=await Promise.all([load(original.compass),load(original.material),load(original.dock)]),material=[images[1],...original.material_crop],dock=[images[2],...original.dock_crop];
 let veil=.18;while(veil<1&&Math.min(...[original.dark_patch,original.light_patch].map(patch=>contrast(row.palette.text,patch.map((x,i)=>x+(row.palette.surface[i]-x)*veil))))<4.5)veil=Math.min(1,veil+.1);
 const paint=()=>{seconds=snapshot?Number(params.get('time')):performance.now()/1000;painting=row;c.clearRect(0,0,620,220);c.fillStyle='#242b35';c.fillRect(0,0,620,220);c.fillStyle='#eef3ff';c.font='15px system-ui';c.textAlign='left';c.fillText(row.id.replaceAll('_',' ')+' · '+row.motion.kind,14,22);
 let[wings,wh,trim,crest,radius]=row.spec,w=original.compass_aspect?Math.max(420,Math.min(580,Math.round(original.compass_aspect*76))):420,x=(620-w)/2,y=35,h=88,pad=6,wing=Math.min(Math.round(w*wings),Math.round(h*1.2)),wingH=Math.min(h-pad*2,Math.round(h*wh)),textTop=y+10,textWidth=w-2*(wing+pad),fontScale=1;
 if(images[0]){let hh=Math.min(h,w/original.compass_aspect),ww=hh*original.compass_aspect,[l,t,r,b]=original.compass_crop;animated(c,images[0],l,t,r-l,b-t,x+(w-ww)/2,y+(h-hh)/2,ww,hh);textTop=y+(h-hh)/2+Math.floor(hh/5);textWidth=ww*.58;fontScale=Math.min(1,hh/76)}
 else{let off=document.createElement('canvas');off.width=w;off.height=h;frame(off.getContext('2d'),im,row.cells[0],0,0,w,h,rgb(row.palette.surface),material,veil,true);let stations=[0,6,15,25,36,50,64,75,85,94,100],depth=(edge,p)=>{for(let i=1;i<stations.length;i++)if(p<=stations[i]){let t=(p-stations[i-1])/(stations[i]-stations[i-1]);if(original.curved)t=t*t*(3-2*t);return edge[i-1]+t*(edge[i]-edge[i-1])}return edge.at(-1)};for(let xx=0;xx<w;xx+=2){let p=xx/w*100,roof=depth(original.roof,p),floor=depth(original.floor,p);c.drawImage(off,xx,0,Math.min(2,w-xx),h,x+xx,y+h*roof/100,Math.min(2,w-xx),h*(floor-roof)/100)}fit(c,im,row.cells[8],x,y+(h-wingH)/2,wing,wingH);fit(c,im,row.cells[9],x+w-wing,y+(h-wingH)/2,wing,wingH);fit(c,im,row.cells[10],x+w/2-h*crest,y+h-pad-h*crest,h*crest*2,h*crest)}
 c.fillStyle=rgb(row.palette.text);c.textAlign='center';c.font=(11*fontScale)+'px system-ui';
 c.fillText('NW',x+w/2-textWidth*.35,textTop+(images[0]?14:17)*fontScale);c.fillText('N',x+w/2,textTop+(images[0]?14:17)*fontScale);c.fillText('NE',x+w/2+textWidth*.35,textTop+(images[0]?14:17)*fontScale);
 c.fillText('Dream Isles',x+w/2,textTop+(images[0]?28:32)*fontScale);c.fillStyle=rgb(row.palette.muted);c.fillText('Saundor Penthouse',x+w/2,textTop+(images[0]?42:47)*fontScale);
 const end=Math.max(18,Math.min(80,Math.ceil(64*original.dock_end_ratio)+4)),trayWidth=256+16+2*end;
 const trayKey=row.id+':tray';let tray=artCache.get(trayKey);if(!tray){tray=document.createElement('canvas');tray.width=trayWidth;tray.height=64;const current=painting;painting=null;if(original.integrated_dock)integrated(tray.getContext('2d'),dock,0,0,trayWidth,64);else{rawFrame(tray.getContext('2d'),im,row.cells[0],0,0,trayWidth,64,rgb(row.palette.surface),material,veil);if(original.dock_illustrated)wide(tray.getContext('2d'),dock,0,0,trayWidth,64);if(original.dock_end_art){fit(tray.getContext('2d'),im,row.cells[4],2,2,end-2,60);fit(tray.getContext('2d'),im,row.cells[5],trayWidth-end,2,end-2,60)}}painting=current;artCache.set(trayKey,tray)}animated(c,tray,0,0,trayWidth,64,8,140,trayWidth,64);
 for(let i=0;i<5;i++){let bx=16+end+i*54;frame(c,im,row.cells[0],bx,148,40,40,rgb(row.palette.surface),material,veil);c.fillStyle=rgb(row.palette.text);c.font='17px system-ui';c.fillText(['←','⌂','▣','◇','…'][i],bx+20,175)}
 frame(c,im,row.cells[0],450,160,154,28,rgb(row.palette.surface),material,veil);c.fillStyle=rgb(row.palette.text);c.font='12px system-ui';c.fillText('Browse inventory',527,179);c.textAlign='left';painting=null;
 };
 const paintRails=()=>{seconds=snapshot?Number(params.get('time')):performance.now()/1000;painting=row;c.clearRect(0,0,300,440);c.fillStyle='#242b35';c.fillRect(0,0,300,440);c.fillStyle='#eef3ff';c.font='13px system-ui';c.textAlign='center';c.fillText(row.id.replaceAll('_',' '),150,23);
 let tray=artCache.get(row.id+':rails');if(!tray){tray=document.createElement('canvas');tray.width=300;tray.height=64;integrated(tray.getContext('2d'),dock,0,0,300,64);artCache.set(row.id+':rails',tray)}
 animated(c,tray,0,0,300,64,8,40,284,64);
 c.save();c.translate(182,128);c.rotate(Math.PI/2);animated(c,tray,0,0,300,64,0,0,300,64);c.restore();
 for(let i=0;i<5;i++){const x=72+i*32;frame(c,im,row.cells[0],x,58,28,28,rgb(row.palette.surface),material,veil);c.fillStyle=rgb(row.palette.text);c.font='14px system-ui';c.fillText(['←','⌂','▣','◇','…'][i],x+14,77)}
 for(let i=0;i<3;i++){const y=210+i*48;frame(c,im,row.cells[0],130,y,40,40,rgb(row.palette.surface),material,veil);c.fillStyle=rgb(row.palette.text);c.font='17px system-ui';c.fillText(['⌂','▣','…'][i],150,y+27)}painting=null;
 };
 const render=railMode?paintRails:paint;render();resolve();if(live&&!snapshot){let last=0;const tick=now=>{if(now-last>66&&!document.hidden){render();last=now}requestAnimationFrame(tick)};requestAnimationFrame(tick)}
 };im.onerror=resolve;im.src='../../source/indra/newview/skins/default/textures/aurexa/native-premium-v1/'+row.id+'.png'}));
Promise.all(loaded).then(()=>document.title='Native fitting review ready');
</script>'''
(HERE/'motion-review.html').write_text(template.replace('__ROWS__',json.dumps(rows)),encoding='utf-8')
print(f'Prepared fitting fixture for {len(rows)} original atlases; no image assets changed.')
