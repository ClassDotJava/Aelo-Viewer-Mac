/* Account-link browser tests. All requests use a loopback fixture; no viewer URIs are activated. */
'use strict';
const assert=require('node:assert/strict'),crypto=require('node:crypto');
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),os=require('node:os');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop');
const chrome=process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-link-qa-'));
const avatar='22222222-2222-4222-8222-222222222222',service='33333333-3333-4333-8333-333333333333';
const userCode='ABCDEFGH23',deviceCode='fixture-device-code-which-never-leaves-the-browser',accessToken='fixture-access-token-which-must-never-enter-localStorage';
const requests=[],issuedModes=[];let challenge='',polls=0,serviceOnline=true;
const server=http.createServer(async(req,res)=>{
 const name=new URL(req.url,'http://localhost').pathname;
 const files={'/link':'link.html','/link.js':'link.js','/link.css':'link.css','/appearance.js':'appearance.js','/appearance.css':'appearance.css'};
 if(files[name]){res.writeHead(200,{'Content-Type':name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html'});res.end(fs.readFileSync(path.join(web,files[name])));return;}
 if(name==='/favicon.ico'){res.writeHead(204);res.end();return;}
 let raw='';for await(const data of req)raw+=data;
 const body=JSON.parse(raw||'{}');requests.push(name);
 const json=data=>{res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(name==='/v1/capabilities'){json({version:1,service_avatar:service,linking_available:serviceOnline,payments_available:serviceOnline});return;}
 if(name==='/v1/auth/device'){issuedModes.push(body.mode);assert.equal(body.avatar,avatar);assert.equal(body.code_challenge_method,'S256');challenge=body.code_challenge;json({device_code:deviceCode,user_code:userCode,service_avatar:service,expires_in:600,interval:5});return;}
 if(name==='/v1/auth/token'){assert.equal(body.device_code,deviceCode);assert.equal(crypto.createHash('sha256').update(body.code_verifier).digest('base64url'),challenge);if(++polls===1)json({status:'authorization_pending',interval:5});else json({avatar,access_token:accessToken});return;}
 if(name==='/v1/auth/browser'){assert.equal(req.headers.authorization,'Bearer '+accessToken);res.setHeader('Set-Cookie','aelo_shop=fixture-browser-only; Path=/; HttpOnly; SameSite=Strict');json({avatar,csrf:'fixture-csrf'});return;}
 if(name==='/shop/handoff'){assert.equal(req.headers['x-aelo-csrf'],'fixture-csrf');assert(req.headers.cookie.includes('aelo_shop='));json({avatar,code:'fixture-one-use-handoff-code-123456789'});return;}
 res.writeHead(404);res.end('{}');
});
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let child,socket;
const deadline=setTimeout(()=>{console.error('Shop account-link QA timed out');child?.kill();server.close();process.exit(1);},55000);
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const base='http://127.0.0.1:'+server.address().port;
 child=spawn(chrome,['--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
 let output='';const url=await new Promise((resolve,reject)=>{child.stderr.on('data',data=>{output+=data;const match=output.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(match)resolve(match[1]);});child.on('error',reject);child.on('exit',code=>reject(Error('Chrome exited '+code)));});
 socket=new WebSocket(url);await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
 let id=0;const pending=new Map(),errors=[];
 socket.onmessage=event=>{const result=JSON.parse(event.data);if(result.id){const wait=pending.get(result.id);pending.delete(result.id);if(wait)result.error?wait.reject(Error(JSON.stringify(result.error))):wait.resolve(result.result);}else if(result.method==='Runtime.exceptionThrown')errors.push(result.params.exceptionDetails);};
 function send(method,params={},sessionId){const call=++id;return new Promise((resolve,reject)=>{pending.set(call,{resolve,reject});socket.send(JSON.stringify({id:call,method,params,...sessionId?{sessionId}:{}}));});}
 const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
 await send('Page.enable',{},sessionId);await send('Runtime.enable',{},sessionId);
 await send('Emulation.setDeviceMetricsOverride',{width:1080,height:760,deviceScaleFactor:1,mobile:false},sessionId);
 await send('Page.navigate',{url:base+'/link'},sessionId);
 async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function until(expression){for(let n=0;n<100;++n){if(await evaluate(expression))return;await pause(40);}throw Error('Condition timed out: '+expression);}
 async function route(name){await evaluate('location.hash='+JSON.stringify('#'+name));await until('!document.getElementById('+JSON.stringify('page-'+name.split('/')[0])+').hidden');await pause(80);}

 await until("document.getElementById('link-form')");
 await evaluate("document.getElementById('avatar').value='bad';document.getElementById('create').click()");
 await evaluate("document.getElementById('connect').click()");assert(await evaluate("document.getElementById('status').textContent.includes('UUID')"));
 assert.equal(requests.length,0,'invalid UUID contacted the API');
 await evaluate("document.getElementById('avatar').value="+JSON.stringify(avatar)+";document.getElementById('create').click()");
 await until("!document.getElementById('challenge').hidden");
 assert.equal(await evaluate("document.getElementById('code').textContent"),userCode);
 assert.equal(await evaluate("document.getElementById('proof').href"),'secondlife:///app/aurexa_shop/proof/'+service+'/'+userCode);
 assert(await evaluate("document.getElementById('connect').disabled&&document.getElementById('create').disabled"));
 await until("!document.getElementById('native').hidden").catch(async()=>{await pause(7000);await until("!document.getElementById('native').hidden");});
 assert.equal(polls,2);assert(await evaluate("document.getElementById('native').href.includes('/connect/"+avatar+"/')"));
 assert(await evaluate("!document.cookie.includes('aelo_shop')"),'HttpOnly account cookie exposed to script');
 assert(await evaluate("!Object.values(localStorage).some(v=>v.includes('fixture-access-token')||v.includes('fixture-device-code'))"),'secret persisted to browser storage');
 assert(!await evaluate("location.href.includes('fixture-')"),'a token entered the URL');
 for(const [width,height] of [[1920,1080],[3840,2160]]){await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);await pause(80);assert(await evaluate('document.documentElement.scrollWidth<=innerWidth'));}
 await send('Page.navigate',{url:base+'/link#'+userCode},sessionId);
 await until("document.getElementById('link-form')?.hidden&&document.getElementById('code').textContent==="+JSON.stringify(userCode));
 assert(await evaluate("document.getElementById('proof').hidden&&!location.hash"));

 const issued=requests.filter(n=>n==='/v1/auth/device').length;serviceOnline=false;
 await send('Page.navigate',{url:base+'/link?viewer=1&avatar='+avatar+'&mode=create&start=1'},sessionId);
 await until("document.getElementById('status')?.textContent.includes('service is offline')");
 assert.equal(requests.filter(n=>n==='/v1/auth/device').length,issued);assert(await evaluate("!document.getElementById('create').disabled&&document.getElementById('avatar').value==="+JSON.stringify(avatar)));
 const offlineShot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},sessionId);fs.writeFileSync(path.join(root,'build-work','website-link-offline.png'),Buffer.from(offlineShot.data,'base64'));
 serviceOnline=true;await evaluate("document.getElementById('create').click()");await until("!document.getElementById('challenge').hidden");
 assert.equal(requests.filter(n=>n==='/v1/auth/device').length,issued+1);
 await evaluate("document.getElementById('cancel').click()");assert(await evaluate("document.getElementById('status').textContent.includes('canceled')&&!document.getElementById('connect').disabled&&document.getElementById('challenge').hidden"));
 await evaluate("document.getElementById('connect').click()");await until("!document.getElementById('challenge').hidden");assert.equal(issuedModes.at(-1),'link');await evaluate("document.getElementById('cancel').click()");
 assert.equal(errors.length,0,JSON.stringify(errors));
 console.log(JSON.stringify({pkce:true,pendingApproval:true,avatarBound:true,httpOnly:true,noSecretStorage:true,noActivatedViewerURI:true,viewports:[1920,3840],liveRequests:0}));
 await send('Browser.close');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{clearTimeout(deadline);socket?.close();child?.kill();server.close();});
