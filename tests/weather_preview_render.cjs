'use strict';
// Renders the production tonemap shader over a small synthetic scene (ground,
// a wall, sky) for a visual check of puddles, snow and haze. Writes PNGs.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {spawn}=require('node:child_process');
const shaderPath=process.argv[2];
const outDir=process.argv[3];
const body=fs.readFileSync(shaderPath,'utf8');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-weather-preview-'));
const chrome='C:/Program Files/Google/Chrome/Application/chrome.exe';
let child,socket;
(async()=>{
 try{
  child=spawn(chrome,['--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--enable-unsafe-swiftshader','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
  const url=await new Promise((resolve,reject)=>{let log='';const timer=setTimeout(()=>reject(Error('Chrome startup timed out')),20000);child.stderr.on('data',d=>{log+=d;const m=log.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(m){clearTimeout(timer);resolve(m[1]);}});});
  socket=new WebSocket(url);await new Promise((r,j)=>{socket.onopen=r;socket.onerror=j;});
  let next=0;const pending=new Map();socket.onmessage=e=>{const r=JSON.parse(e.data);if(r.id){const w=pending.get(r.id);pending.delete(r.id);r.error?w.reject(Error(JSON.stringify(r.error))):w.resolve(r.result);}};
  const send=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});
  const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const result=await send('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:'('+preview.toString()+')('+JSON.stringify(body)+')'},sessionId);
  if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));
  for(const [name,data] of Object.entries(result.result.value))
    fs.writeFileSync(path.join(outDir,name+'.png'),Buffer.from(data.split(',')[1],'base64'));
  console.log('wrote',Object.keys(result.result.value).join(', '));
 }finally{
  socket?.close();if(child&&!child.killed)child.kill();
  setTimeout(()=>{try{fs.rmSync(profile,{recursive:true,force:true});}catch{}},500);
 }
})().catch(e=>{console.error(e);process.exitCode=1;});

function preview(shaderBody){
 const W=480,H=300;
 const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;
 const gl=canvas.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});
 gl.getExtension('EXT_color_buffer_float');
 const vertex='#version 300 es\nprecision highp float;out vec2 vary_fragcoord;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));vary_fragcoord=p;gl_Position=vec4(p*2.-1.,0,1);}';
 const compile=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;};
 const prog=gl.createProgram();gl.attachShader(prog,compile(gl.VERTEX_SHADER,vertex));
 gl.attachShader(prog,compile(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;\n#define GAMMA_CORRECT\n'+shaderBody+'\nvec3 linear_to_srgb(vec3 c){return pow(max(c,vec3(0.0)),vec3(1.0/2.2));}vec3 toneMap(vec3 c){return c/(1.0+c);}vec3 clampHDRRange(vec3 c){return c;}'));
 gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 // Camera: 1.7 m up, looking along +X, tilted down a little. Agent frame: Z up.
 const eye=[0,0,1.7],target=[10,0,0.4],upv=[0,0,1];
 const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{const l=Math.hypot(...a);return a.map(x=>x/l);};
 const f=norm(sub(target,eye)),s=norm(cross(f,upv)),u=cross(s,f);
 // Column-major view and projection (OpenGL).
 const view=new Float32Array([s[0],u[0],-f[0],0, s[1],u[1],-f[1],0, s[2],u[2],-f[2],0, -dot(s,eye),-dot(u,eye),dot(f,eye),1]);
 const fov=55*Math.PI/180,aspect=W/H,near=.1,far=300,ft=1/Math.tan(fov/2);
 const proj=new Float32Array([ft/aspect,0,0,0, 0,ft,0,0, 0,0,(far+near)/(near-far),-1, 0,0,2*far*near/(near-far),0]);
 const inv=m=>{const a=Array.from(m),r=new Array(16);const det=(()=>{
   const [a00,a01,a02,a03,a10,a11,a12,a13,a20,a21,a22,a23,a30,a31,a32,a33]=a;
   const b00=a00*a11-a01*a10,b01=a00*a12-a02*a10,b02=a00*a13-a03*a10,b03=a01*a12-a02*a11,b04=a01*a13-a03*a11,b05=a02*a13-a03*a12,b06=a20*a31-a21*a30,b07=a20*a32-a22*a30,b08=a20*a33-a23*a30,b09=a21*a32-a22*a31,b10=a21*a33-a23*a31,b11=a22*a33-a23*a32;
   const d=1/(b00*b11-b01*b10+b02*b09+b03*b08-b04*b07+b05*b06);
   return [(a11*b11-a12*b10+a13*b09)*d,(a02*b10-a01*b11-a03*b09)*d,(a31*b05-a32*b04+a33*b03)*d,(a22*b04-a21*b05-a23*b03)*d,(a12*b08-a10*b11-a13*b07)*d,(a00*b11-a02*b08+a03*b07)*d,(a32*b02-a30*b05-a33*b01)*d,(a20*b05-a22*b02+a23*b01)*d,(a10*b10-a11*b08+a13*b06)*d,(a01*b08-a00*b10-a03*b06)*d,(a30*b04-a31*b02+a33*b00)*d,(a21*b02-a20*b04-a23*b00)*d,(a11*b07-a10*b09-a12*b06)*d,(a00*b09-a01*b07+a02*b06)*d,(a31*b01-a30*b03-a32*b00)*d,(a20*b03-a21*b01+a22*b00)*d];})();return new Float32Array(det);};
 const mul=(m,v)=>[0,1,2,3].map(r=>m[r]*v[0]+m[4+r]*v[1]+m[8+r]*v[2]+m[12+r]*v[3]);
 const invView=inv(view),invProj=inv(proj);
 // Scene: ground z=0 with paving, a lit wall at x=14 with windows, a lamp post, sky.
 const color=new Float32Array(W*H*4),depth=new Float32Array(W*H*4);
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  const ndc=[(x+.5)/W*2-1,(y+.5)/H*2-1];
  let pe=mul(invProj,[ndc[0],ndc[1],1,1]);pe=[pe[0]/pe[3],pe[1]/pe[3],pe[2]/pe[3]];
  const dirW=norm(mul(invView,[pe[0],pe[1],pe[2],0]).slice(0,3));
  let t=Infinity,c=null;
  if(dirW[2]<0){const tg=-eye[2]/dirW[2];t=tg;const p=[eye[0]+dirW[0]*tg,eye[1]+dirW[1]*tg];
   const tile=(Math.floor(p[0]*1.2)+Math.floor(p[1]*1.2))&1;const g=.16+.05*tile+.03*Math.sin(p[0]*7.1)*Math.sin(p[1]*5.3);c=[g*1.05,g,g*.92];}
  if(dirW[0]>0){const tw=(14-eye[0])/dirW[0];const z=eye[2]+dirW[2]*tw,yy=eye[1]+dirW[1]*tw;
   if(tw<t&&z>=0&&z<7){t=tw;const win=(Math.abs(((yy%3)+3)%3-1.5)<.6&&((z>1.2&&z<2.6)||(z>4&&z<5.4)));c=win?[1.6,1.1,.55]:[.32,.16,.11];}}
  // lamp post at (6,-2)
  {const px=6,py=-2;const ox=eye[0]-px,oy=eye[1]-py;const a=dirW[0]**2+dirW[1]**2,b=2*(ox*dirW[0]+oy*dirW[1]),cc=ox*ox+oy*oy-.08*.08;const disc=b*b-4*a*cc;
   if(disc>0){const tp=(-b-Math.sqrt(disc))/(2*a);const z=eye[2]+dirW[2]*tp;if(tp>0&&tp<t&&z>0&&z<4.2){t=tp;c=z>3.9?[4,3.2,1.8]:[.05,.05,.06];}}}
  // A stand-in avatar: an upright capsule at (5,1), 1.9 m tall, with a flat-topped head.
  {const px=5,py=1,rad=.25;const ox=eye[0]-px,oy=eye[1]-py;const a=dirW[0]**2+dirW[1]**2,b=2*(ox*dirW[0]+oy*dirW[1]),cc=ox*ox+oy*oy-rad*rad;const disc=b*b-4*a*cc;
   if(disc>0){const tp=(-b-Math.sqrt(disc))/(2*a);const z=eye[2]+dirW[2]*tp;if(tp>0&&tp<t&&z>0&&z<1.9){t=tp;c=z>1.55?[.55,.38,.3]:[.12,.18,.32];}}
   if(dirW[2]<0){const tt=(1.9-eye[2])/dirW[2];const hx=eye[0]+dirW[0]*tt-px,hy=eye[1]+dirW[1]*tt-py;if(tt>0&&tt<t&&hx*hx+hy*hy<rad*rad){t=tt;c=[.2,.12,.08];}}}
  let d=1;
  if(c){const pw=[eye[0]+dirW[0]*t,eye[1]+dirW[1]*t,eye[2]+dirW[2]*t];const pv=mul(view,[...pw,1]);const clip=mul(proj,pv);d=(clip[2]/clip[3])*.5+.5;}
  else{const k=Math.max(0,dirW[2]);c=[.35+.2*(1-k),.45+.25*(1-k),.65+.2*(1-k)];}
  const i=(y*W+x)*4;color.set([...c,1],i);depth.set([d,0,0,1],i);
 }
 const texture=(unit,data)=>{const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,W,H,0,gl.RGBA,gl.FLOAT,data);};
 texture(0,color);texture(1,depth);
 gl.bindVertexArray(gl.createVertexArray());gl.viewport(0,0,W,H);gl.useProgram(prog);
 const at=n=>gl.getUniformLocation(prog,n);
 gl.uniform1i(at('diffuseRect'),0);gl.uniform1i(at('depthMap'),1);gl.uniform1f(at('gamma'),2.2);
 gl.uniformMatrix4fv(at('aeloWeatherInvProjection'),false,invProj);gl.uniformMatrix4fv(at('aeloWeatherInvView'),false,invView);
 gl.uniformMatrix4fv(at('aeloWeatherProjection'),false,proj);gl.uniformMatrix4fv(at('aeloWeatherView'),false,view);
 gl.uniform4f(at('aeloWeatherSun'),.4,.5,.35,.8);gl.uniform3f(at('aeloWeatherFogTint'),.42,.47,.55);
 const steps=new Float32Array(64);for(let i=0;i<16;i++)steps[i*4+3]=1e6;
 steps.set([3.2,.35,0,.22],0);steps.set([4.4,-.3,0,.9],4);steps.set([5.6,.3,0,1.8],8);steps.set([2.4,-.3,0,30],12);
 gl.uniform4fv(at('aeloWeatherSteps'),steps);
 const bodies=new Float32Array(64);bodies.set([5,1,0,1.9],0);gl.uniform4fv(at('aeloWeatherBodies'),bodies);
 const shots={
  dry:{weather:[0,0,0,0],cover:0},
  rain:{weather:[.7,0,.15,1],cover:0},
  snow:{weather:[0,.6,.25,0],cover:.9},
  haze:{weather:[0,0,.85,.2],cover:0}};
 const out={};
 for(const [name,shot] of Object.entries(shots)){
  gl.uniform4fv(at('aeloWeather'),shot.weather);gl.uniform4f(at('aeloWeatherWind'),.15,.1,3.7,1);
  gl.uniform4f(at('aeloWeatherState'),shot.cover,3.7,0,0);
  gl.drawArrays(gl.TRIANGLES,0,3);
  // flip to a normal image
  const px=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,px);
  const c2=document.createElement('canvas');c2.width=W;c2.height=H;const ctx=c2.getContext('2d');const img=ctx.createImageData(W,H);
  for(let y=0;y<H;y++)img.data.set(px.subarray((H-1-y)*W*4,(H-y)*W*4),y*W*4);
  for(let i=3;i<img.data.length;i+=4)img.data[i]=255;
  ctx.putImageData(img,0,0);out[name]=c2.toDataURL('image/png');
 }
 return out;
}
