/* Offscreen matte/frame and PNG regressions; no viewer build or user browser session. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-frame-gpu-'));
const chrome=process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe';
let child,socket;
(async()=>{
 try{
  child=spawn(chrome,['--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--enable-unsafe-swiftshader','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
  const url=await new Promise((resolve,reject)=>{let log='';const timer=setTimeout(()=>reject(Error('Chrome startup timed out')),20000);child.stderr.on('data',data=>{log+=data;const match=log.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(match){clearTimeout(timer);resolve(match[1]);}});child.on('error',reject);child.on('exit',code=>reject(Error('Chrome exited '+code)));});
  socket=new WebSocket(url);await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let next=0;const pending=new Map();socket.onmessage=event=>{const result=JSON.parse(event.data);if(result.id){const waiting=pending.get(result.id);pending.delete(result.id);if(result.error)waiting.reject(Error(JSON.stringify(result.error)));else waiting.resolve(result.result);}};
  function send(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});}
  const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const result=await send('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:'('+frameTests.toString()+')()'},sessionId);
  if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));
  const value=result.result.value;assert(value.negativeControlPixels>0);assert(value.cases.length===5);
  for(const test of value.cases)assert(test.dirtyFramePixels===0&&test.pngFramePixels===0&&test.compositeFramePixels===0&&test.pinkPreserved);
  const output=path.join(root,'build-work/snapshot-frame-check');fs.mkdirSync(output,{recursive:true});
  fs.writeFileSync(path.join(output,'fixture-cutout.png'),Buffer.from(value.fixturePNG,'base64'));delete value.fixturePNG;
  fs.writeFileSync(path.join(output,'gpu-report.json'),JSON.stringify(value,null,2)+'\n');console.log(JSON.stringify(value));
 }finally{
  socket?.close();if(child&&!child.killed){child.kill();await new Promise(resolve=>{if(child.exitCode!==null)resolve();else{child.once('exit',resolve);setTimeout(resolve,3000);}});}
  const absolute=path.resolve(profile),temp=fs.realpathSync(os.tmpdir());assert(path.dirname(absolute).toLowerCase()===temp.toLowerCase()&&path.basename(absolute).startsWith('aelo-frame-gpu-'));
  fs.rmSync(absolute,{recursive:true,force:true,maxRetries:8,retryDelay:150});
 }
})().catch(error=>{console.error(error);process.exitCode=1;});

async function frameTests(){
 const canvas=document.createElement('canvas'),gl=canvas.getContext('webgl2',{alpha:true,premultipliedAlpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!gl)throw Error('WebGL2 unavailable');
 const require=(test,text)=>{if(!test)throw Error(text);};
 const vertex='#version 300 es\nprecision highp float;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0,1);}';
 function compile(type,source){const shader=gl.createShader(type);gl.shaderSource(shader,source);gl.compileShader(shader);require(gl.getShaderParameter(shader,gl.COMPILE_STATUS),gl.getShaderInfoLog(shader));return shader;}
 function program(fragment){const p=gl.createProgram();gl.attachShader(p,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;out vec4 color;'+fragment));gl.linkProgram(p);require(gl.getProgramParameter(p,gl.LINK_STATUS),gl.getProgramInfoLog(p));return p;}
 const subject=program('uniform vec2 size;void main(){vec2 p=gl_FragCoord.xy/size;float distance=length((p-vec2(.5))*size);float radius=min(size.x,size.y)*.23;float a=1.-smoothstep(radius-1.,radius+1.,distance);if(a<=0.)discard;vec3 rgb=p.x>.5&&p.y>.5?vec3(1,0,1):vec3(.6);color=vec4(rgb,a);}');
 // Same linear black/white recovery as AeloPhotoPolicy::unmatte. Native tests
 // exercise that production policy and the actual C++ clipping/clear scopes.
 const recover=program('uniform sampler2D blackMatte,whiteMatte;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec3 b=texelFetch(blackMatte,p,0).rgb,w=texelFetch(whiteMatte,p,0).rgb;vec3 transmitted=w-b;float a=1.-clamp(max(transmitted.r,max(transmitted.g,transmitted.b)),0.,1.);color=a>1./1024.?vec4(max(b/a,vec3(0)),a):vec4(0);}');
 gl.bindVertexArray(gl.createVertexArray());
 function target(w,h){const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,w,h);for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,key,gl.NEAREST);for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,key,gl.CLAMP_TO_EDGE);const fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);require(gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE,'Target incomplete');return {texture,fbo,dispose(){gl.deleteFramebuffer(fbo);gl.deleteTexture(texture);}};}
 function matte(w,h,shade,samples,fixed){
  const out=target(w,h);let fbo,rb;
  if(samples){rb=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,rb);gl.renderbufferStorageMultisample(gl.RENDERBUFFER,samples,gl.RGBA8,w,h);fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.RENDERBUFFER,rb);require(gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE,'MSAA target incomplete');}
  gl.disable(gl.SCISSOR_TEST);gl.clearColor(1,0,1,1);gl.clear(gl.COLOR_BUFFER_BIT);
  // Deliberately inherit a one-pixel UI clip. The fixed capture disables it
  // and clears its whole target to the current matte before scene rendering.
  gl.enable(gl.SCISSOR_TEST);gl.scissor(1,1,w-2,h-2);if(fixed)gl.disable(gl.SCISSOR_TEST);
  gl.clearColor(shade,shade,shade,0);gl.clear(gl.COLOR_BUFFER_BIT);
  gl.viewport(1,1,w-2,h-2);gl.useProgram(subject);gl.uniform2f(gl.getUniformLocation(subject,'size'),w,h);
  gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.BLEND);gl.disable(gl.SCISSOR_TEST);
  if(samples){gl.bindFramebuffer(gl.READ_FRAMEBUFFER,fbo);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,out.fbo);gl.blitFramebuffer(0,0,w,h,0,0,w,h,gl.COLOR_BUFFER_BIT,gl.NEAREST);gl.deleteFramebuffer(fbo);gl.deleteRenderbuffer(rb);}
  return out;
 }
 function draw(w,h,samples,fixed){
  const b=matte(w,h,0,samples,fixed),wht=matte(w,h,1,samples,fixed),out=target(w,h);
  gl.disable(gl.SCISSOR_TEST);gl.clearColor(1,0,1,1);gl.clear(gl.COLOR_BUFFER_BIT);gl.enable(gl.SCISSOR_TEST);gl.scissor(1,1,w-2,h-2);
  if(fixed){gl.disable(gl.SCISSOR_TEST);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);}
  gl.viewport(0,0,w,h);gl.disable(gl.BLEND);gl.useProgram(recover);
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,b.texture);gl.uniform1i(gl.getUniformLocation(recover,'blackMatte'),0);
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,wht.texture);gl.uniform1i(gl.getUniformLocation(recover,'whiteMatte'),1);
  gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.SCISSOR_TEST);
  const pixels=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
  require(gl.getError()===gl.NO_ERROR,'GPU frame read failed');b.dispose();wht.dispose();out.dispose();gl.activeTexture(gl.TEXTURE0);return pixels;
 }
 function framePixels(p,w,h,background=null){let dirty=0;const check=i=>{if(background===null){if(p[i]||p[i+1]||p[i+2]||p[i+3])++dirty;}else if(p[i]!==background||p[i+1]!==background||p[i+2]!==background||p[i+3]!==255)++dirty;};for(let x=0;x<w;x++){check(x*4);check(((h-1)*w+x)*4);}for(let y=1;y<h-1;y++){check(y*w*4);check((y*w+w-1)*4);}return dirty;}
 const negativeControlPixels=framePixels(draw(256,256,0,false),256,256);require(negativeControlPixels>0,'Negative control did not detect the pink frame');
 const samples=Math.min(4,gl.getParameter(gl.MAX_SAMPLES));require(samples>=2,'MSAA unavailable');
 const cases=[];let fixturePNG='';
 for(const [w,h,aa] of [[256,256,0],[1920,1080,0],[1920,1080,samples],[3840,2160,0],[3840,2160,samples]]){
  const pixels=draw(w,h,aa,true),dirtyFramePixels=framePixels(pixels,w,h);
  require(dirtyFramePixels===0,'RGBA frame contaminated');
  let softPixels=0;for(let i=0;i<pixels.length;i+=4)if(pixels[i+3]>0&&pixels[i+3]<255)++softPixels;require(softPixels>0,'Soft coverage missing');
  const image=document.createElement('canvas');image.width=w;image.height=h;const context=image.getContext('2d',{willReadFrequently:true});context.putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer),w,h),0,0);
  const blob=await new Promise(resolve=>image.toBlob(resolve,'image/png'));require(blob&&blob.type==='image/png','PNG encoding failed');
  const bitmap=await createImageBitmap(blob);context.clearRect(0,0,w,h);context.drawImage(bitmap,0,0);
  const decoded=context.getImageData(0,0,w,h).data,pngFramePixels=framePixels(decoded,w,h);
  const sample=4*(Math.floor(h*.55)*w+Math.floor(w*.55));const pinkPreserved=decoded[sample]>250&&decoded[sample+1]<5&&decoded[sample+2]>250&&decoded[sample+3]>250;
  let compositeFramePixels=0;
  for(const background of [0,255]){context.globalCompositeOperation='copy';context.fillStyle=background?'white':'black';context.fillRect(0,0,w,h);context.globalCompositeOperation='source-over';context.drawImage(bitmap,0,0);compositeFramePixels+=framePixels(context.getImageData(0,0,w,h).data,w,h,background);}
  require(pngFramePixels===0&&compositeFramePixels===0&&pinkPreserved,'PNG/composite frame or subject color failed');
  cases.push({width:w,height:h,samples:aa,dirtyFramePixels,pngFramePixels,compositeFramePixels,pinkPreserved,softPixels,pngBytes:blob.size});
  if(w===256)fixturePNG=await new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(blob);});
  bitmap.close();image.width=image.height=1;
 }
 gl.deleteProgram(subject);gl.deleteProgram(recover);
 return {negativeControlPixels,cases,fixturePNG};
}
