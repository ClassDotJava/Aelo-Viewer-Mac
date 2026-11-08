/* GPU pixel checks of the production tonemap body in a disposable headless WebGL2 context. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const shaderPath=process.argv[2]||path.join(root,'source/indra/newview/app_settings/shaders/class1/deferred/postDeferredTonemap.glsl');
const body=fs.readFileSync(shaderPath,'utf8');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-alpha-shader-'));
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
  const value=result.result.value;assert(value.variants===6);assert(value.unprotectedFringe>0&&value.unprotectedFringeOnBlack>0);assert(value.protectedFringe===0);assert(value.blackBackdrop===0);assert(value.coveragePreserved&&value.opaqueEffectsPreserved);console.log(JSON.stringify(value));
 }finally{
  socket?.close();if(child&&!child.killed){child.kill();await new Promise(resolve=>{if(child.exitCode!==null)resolve();else{child.once('exit',resolve);setTimeout(resolve,3000);}});}
  const absolute=path.resolve(profile),temp=fs.realpathSync(os.tmpdir());assert(path.dirname(absolute).toLowerCase()===temp.toLowerCase()&&path.basename(absolute).startsWith('aelo-alpha-shader-'));
  fs.rmSync(absolute,{recursive:true,force:true,maxRetries:8,retryDelay:150});
 }
})().catch(error=>{console.error(error);process.exitCode=1;});

function gpuTest(shaderBody){
 const canvas=document.createElement('canvas');canvas.width=256;canvas.height=128;const gl=canvas.getContext('webgl2',{alpha:true,premultipliedAlpha:false,antialias:false,preserveDrawingBuffer:true});if(!gl)throw Error('WebGL2 unavailable');
 const width=canvas.width,height=canvas.height;
 const vertex='#version 300 es\nprecision highp float;out vec2 vary_fragcoord;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));vary_fragcoord=p;gl_Position=vec4(p*2.-1.,0,1);}';
 function compile(type,source){const shader=gl.createShader(type);gl.shaderSource(shader,source);gl.compileShader(shader);if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));return shader;}
 const base='#version 300 es\nprecision highp float;precision highp int;\n';
 const helpers='\nvec3 linear_to_srgb(vec3 c){return c;}vec3 toneMap(vec3 c){return c;}vec3 clampHDRRange(vec3 c){return c;}\n';
 function program(defines){const p=gl.createProgram();gl.attachShader(p,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,base+defines+shaderBody+helpers));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
 const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);for(const param of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,param,gl.NEAREST);for(const param of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,param,gl.CLAMP_TO_EDGE);
 gl.bindVertexArray(gl.createVertexArray());gl.viewport(0,0,width,height);gl.disable(gl.BLEND);
 function render(p,data,cutout=0,backdrop=0,fade=0,chromatic=1){gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,height,0,gl.RGBA,gl.FLOAT,data);gl.useProgram(p);const loc=name=>gl.getUniformLocation(p,name);gl.uniform1i(loc('diffuseRect'),0);gl.uniform1i(loc('aurexa_cutout'),cutout);gl.uniform1i(loc('aurexa_black_background'),backdrop);gl.uniform4f(loc('aurexa_grade'),1,1,1,0);gl.uniform4f(loc('aurexa_fx'),0,0,chromatic,0);gl.uniform4f(loc('aurexa_levels'),0,1,1,fade);gl.uniform2f(loc('aurexa_lut_params'),0,0);gl.uniform1f(loc('gamma'),1);gl.drawArrays(gl.TRIANGLES,0,3);const out=new Uint8Array(width*height*4);gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,out);if(gl.getError()!==gl.NO_ERROR)throw Error('GL pixel check failed');return out;}
 const scene=new Float32Array(width*height*4),opaque=new Float32Array(scene.length),black=new Float32Array(scene.length);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){const at=4*(y*width+x),distance=Math.hypot(x-28,y-64);let a=distance<20?1:distance<21?.5:distance<22?.25:0;scene.set(a?[.6,.6,.6,a]:[1,0,1,0],at);opaque.set([x/width,y/height,.2,1],at);}
 const blackScene=scene.slice();for(let i=0;i<blackScene.length;i+=4)if(!blackScene[i+3])blackScene.fill(0,i,i+3);
 let variants=0,unprotectedFringe=0,unprotectedFringeOnBlack=0,protectedFringe=0,blackBackdrop=0,coveragePreserved=true,opaqueEffectsPreserved=true;
 const variantsList=['','#define NO_POST\n','#define GAMMA_CORRECT\n','#define NO_POST\n#define GAMMA_CORRECT\n','#define GAMMA_CORRECT\n#define LEGACY_GAMMA\n','#define NO_POST\n#define GAMMA_CORRECT\n#define LEGACY_GAMMA\n'];
 for(const defines of variantsList){const p=program(defines);
  for(const image of [scene,blackScene]){const before=render(p,image,0),after=render(p,image,1);
   for(let i=0;i<image.length;i+=4){if(image[i+3]>0){const fringe=Math.max(Math.abs(before[i]-before[i+1]),Math.abs(before[i+2]-before[i+1]));unprotectedFringe=Math.max(unprotectedFringe,fringe);if(image===blackScene)unprotectedFringeOnBlack=Math.max(unprotectedFringeOnBlack,fringe);protectedFringe=Math.max(protectedFringe,Math.abs(after[i]-after[i+1]),Math.abs(after[i+2]-after[i+1]));}else if(after[i]||after[i+1]||after[i+2])throw Error('Invisible pixels contain color');if(Math.abs(after[i+3]-Math.round(image[i+3]*255))>1)coveragePreserved=false;}
  }
  const normal=render(p,opaque,0),retained=render(p,opaque,1);for(let i=0;i<normal.length;i++)if(normal[i]!==retained[i])opaqueEffectsPreserved=false;
  const lifted=render(p,black,0,0,1),preserved=render(p,black,0,1,1);if(Math.max(...lifted.subarray(0,16))<1)throw Error('Fixture did not lift the unprotected background');for(const value of preserved)blackBackdrop=Math.max(blackBackdrop,value);
  gl.deleteProgram(p);++variants;
 }
 return {variants,unprotectedFringe,unprotectedFringeOnBlack,protectedFringe,blackBackdrop,coveragePreserved,opaqueEffectsPreserved};
}
