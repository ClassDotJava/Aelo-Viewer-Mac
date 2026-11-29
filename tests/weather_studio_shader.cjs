/* GPU pixel checks of the production tonemap body in a disposable headless WebGL2 context. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const shaderPath=process.argv[2]||path.join(root,'source/indra/newview/app_settings/shaders/class1/deferred/postDeferredTonemap.glsl');
const body=fs.readFileSync(shaderPath,'utf8');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-weather-shader-'));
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
  const result=await send('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:'('+gpuTest.toString()+')('+JSON.stringify(body)+')'},sessionId);
  if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));
  const value=result.result.value;assert(value.variants===6);assert(value.offMatches);assert(value.fogFarChange>value.fogNearChange);assert(value.rainMotion>0&&value.snowMotion>0);assert(value.nearRainChange===0);assert(value.wetChange>0);
  assert(value.visibleSnowPixels>200,'Snow must be visible, not merely numerically different');assert(value.closeSnowPixels>10,'Snow must also appear in front of nearby surfaces');console.log(JSON.stringify(value));
 }finally{
  socket?.close();if(child&&!child.killed){child.kill();await new Promise(resolve=>{if(child.exitCode!==null)resolve();else{child.once('exit',resolve);setTimeout(resolve,3000);}});}
  const absolute=path.resolve(profile),temp=fs.realpathSync(os.tmpdir());assert(path.dirname(absolute).toLowerCase()===temp.toLowerCase()&&path.basename(absolute).startsWith('aelo-weather-shader-'));
  fs.rmSync(absolute,{recursive:true,force:true,maxRetries:8,retryDelay:150});
 }
})().catch(error=>{console.error(error);process.exitCode=1;});


function gpuTest(shaderBody){
 const canvas=document.createElement('canvas');canvas.width=192;canvas.height=128;
 const gl=canvas.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});if(!gl)throw Error('WebGL2 unavailable');
 const width=canvas.width,height=canvas.height;
 const vertex='#version 300 es\nprecision highp float;out vec2 vary_fragcoord;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));vary_fragcoord=p;gl_Position=vec4(p*2.-1.,0,1);}';
 function compile(type,source){let shader=gl.createShader(type);gl.shaderSource(shader,source);gl.compileShader(shader);if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));return shader;}
 function program(defines){let p=gl.createProgram();gl.attachShader(p,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;\n'+defines+shaderBody+'\nvec3 linear_to_srgb(vec3 c){return c;}vec3 toneMap(vec3 c){return c;}vec3 clampHDRRange(vec3 c){return c;}'));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
 function tex(unit){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);return t;}
 const color=tex(0),depth=tex(1),image=new Float32Array(width*height*4),z=new Float32Array(image.length);
 for(let i=0;i<image.length;i+=4)image.set([.24,.20,.15,1],i);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,color);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,height,0,gl.RGBA,gl.FLOAT,image);
 gl.bindVertexArray(gl.createVertexArray());gl.viewport(0,0,width,height);
 const identity=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
 const f=1.7320508,A=-(100+.1)/(100-.1),B=-2*100*.1/(100-.1),inverse=new Float32Array([1/f,0,0,0,0,1/f,0,0,0,0,0,1/B,0,0,-1,A/B]);
 function render(p,weather=[0,0,0,0],depthValue=.995,time=0){
  for(let i=0;i<z.length;i+=4)z.set([depthValue,0,0,1],i);
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,depth);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,height,0,gl.RGBA,gl.FLOAT,z);
  gl.useProgram(p);const at=n=>gl.getUniformLocation(p,n);
  gl.uniform1i(at('diffuseRect'),0);gl.uniform1i(at('depthMap'),1);gl.uniform1f(at('gamma'),1);
  gl.uniform4fv(at('aeloWeather'),weather);gl.uniform4f(at('aeloWeatherWind'),.2,.2,time,4);
  gl.uniformMatrix4fv(at('aeloWeatherInvProjection'),false,inverse);gl.uniformMatrix4fv(at('aeloWeatherInvView'),false,identity);
  gl.drawArrays(gl.TRIANGLES,0,3);const out=new Uint8Array(image.length);gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,out);if(gl.getError())throw Error('Weather pixel check failed');return out;
 }
 function difference(a,b){let n=0;for(let i=0;i<a.length;i++)n+=Math.abs(a[i]-b[i]);return n;}
 let variants=0,offMatches=true,fogNearChange=0,fogFarChange=0,rainMotion=0,snowMotion=0,nearRainChange=0,wetChange=0,visibleSnowPixels=0,closeSnowPixels=0;
 for(const defines of ['','#define NO_POST\n','#define GAMMA_CORRECT\n','#define NO_POST\n#define GAMMA_CORRECT\n','#define GAMMA_CORRECT\n#define LEGACY_GAMMA\n','#define NO_POST\n#define GAMMA_CORRECT\n#define LEGACY_GAMMA\n']){
  const p=program(defines),off=render(p);offMatches&&=difference(off,render(p,[0,0,0,0],.2,100))===0;
  fogNearChange+=difference(off,render(p,[0,0,1,0],.2));fogFarChange+=difference(off,render(p,[0,0,1,0],.999));
  rainMotion+=difference(render(p,[1,0,0,0],1,0),render(p,[1,0,0,0],1,1.2));
  snowMotion+=difference(render(p,[0,1,0,0],1,0),render(p,[0,1,0,0],1,1.2));
  for(const depthValue of [1,.94]){
   const base=render(p,[0,0,0,0],depthValue,1.2),flakes=render(p,[0,1,0,0],depthValue,1.2);let visible=0;
   for(let i=0;i<base.length;i+=4)if(Math.max(flakes[i]-base[i],flakes[i+1]-base[i+1],flakes[i+2]-base[i+2])>12)++visible;
   if(depthValue===1)visibleSnowPixels+=visible;else closeSnowPixels+=visible;
  }
  nearRainChange+=difference(render(p,[1,0,0,0],.2,0),render(p,[1,0,0,0],.2,1.2));wetChange+=difference(off,render(p,[0,0,0,1],.995));
  gl.deleteProgram(p);++variants;
 }
 return {variants,offMatches,fogNearChange,fogFarChange,rainMotion,snowMotion,nearRainChange,wetChange,visibleSnowPixels,closeSnowPixels};
}
