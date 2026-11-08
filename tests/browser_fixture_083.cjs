/* Isolated headless Chrome and loopback-only fixtures. Never reuses a user profile. */
'use strict';
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),http=require('node:http'),{spawn}=require('node:child_process');
exports.run=async(handler,test)=>{
 const server=http.createServer(handler),profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-workspace-qa-'));let child,socket;const errors=[];
 const limit=setTimeout(()=>{child?.kill();server.close();console.error('Browser fixture exceeded 60 seconds');process.exit(1);},60000);
 try{
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const base='http://127.0.0.1:'+server.address().port;
  child=spawn(process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
  const url=await new Promise((resolve,reject)=>{let log='';child.stderr.on('data',data=>{log+=data;const m=log.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(m)resolve(m[1]);});child.on('error',reject);child.on('exit',code=>reject(Error('Chrome exited '+code)));});
  socket=new WebSocket(url);await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});let id=0;const pending=new Map();
  socket.onmessage=e=>{const value=JSON.parse(e.data);if(value.id){const p=pending.get(value.id);pending.delete(value.id);if(p)value.error?p.reject(Error(JSON.stringify(value.error))):p.resolve(value.result);}else if(value.method==='Runtime.exceptionThrown')errors.push(value.params.exceptionDetails);};
  function send(method,params={},sessionId){return new Promise((resolve,reject)=>{const key=++id;pending.set(key,{resolve,reject});socket.send(JSON.stringify({id:key,method,params,...sessionId?{sessionId}:{}}));});}
  const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  await send('Page.enable',{},sessionId);await send('Runtime.enable',{},sessionId);
  const evaluate=async(expression)=>{const result=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true},sessionId);if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));return result.result.value;};
  const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const until=async(expression)=>{for(let i=0;i<120;++i){if(await evaluate(expression))return;await pause(30);}throw Error('Timed out: '+expression);};
  const viewport=async(width,height)=>{await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<600},sessionId);await pause(100);};
  await test({base,evaluate,until,pause,viewport,errors,navigate:url=>send('Page.navigate',{url:base+url},sessionId),screenshot:async(file)=>{const png=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},sessionId);fs.writeFileSync(file,Buffer.from(png.data,'base64'));},send:(m,p)=>send(m,p,sessionId)});
  await send('Browser.close');
 }finally{clearTimeout(limit);socket?.close();child?.kill();server.close();}
};
