/* Owner name-tag import UI against loopback-only responses. Never contacts the live shop. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http'),os=require('node:os');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop');
const chrome=process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-nametag-import-qa-'));
const catalog=JSON.parse(fs.readFileSync(path.join(web,'catalog.json'),'utf8'));let imported=0;
const server=http.createServer(async(req,res)=>{
 const name=new URL(req.url,'http://localhost').pathname;
 const files={"/bot-management.js":"bot-management.js","/bot-management.css":"bot-management.css",'/admin':'admin.html','/shop-ui-common.js':'shop-ui-common.js','/owner-workspace.js':'owner-workspace.js','/owner-studio.js':'owner-studio.js','/owner-studio.css':'owner-studio.css','/appearance.css':'appearance.css','/appearance.js':'appearance.js'};
 if(files[name]){res.writeHead(200,{'Content-Type':name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html'});res.end(fs.readFileSync(path.join(web,files[name])));return;}
 if(name==='/favicon.ico'){res.writeHead(204);res.end();return;}
 const json=data=>{res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 assert.equal(req.headers.authorization,'Bearer fixture-owner-key');
 if(name==='/admin/catalog'){json({items:catalog,owner:'11111111-1111-4111-8111-111111111111'});return;}
 if(name==='/admin/customers'){json({customers:[]});return;}
 if(name==='/admin/marketplace/settings'){json({configured:true,upload_fee:10,commission_bps:1000,upload_fees:{}});return;}
 if(name==='/admin/marketplace/stores'){json({stores:[]});return;}
 if(name==='/admin/marketplace/access'){json({access:[]});return;}
 if(name==='/admin/marketplace/payouts'){json({balances:[],payouts:[],requests:[]});return;}
 if(name==='/admin/terminal'){json({enabled:false,configured:false,ready:false,paused:false,jobs:[]});return;}
 if(name==='/admin/alpha'){json({keys:[],required:false});return;}
 if(name==='/admin/staff'){json({users:[],invites:[]});return;}
 if(name==='/admin/role-styles'){json({styles:{}});return;}
 if(name==='/admin/roles'){json({roles:[]});return;}
 if(name==='/admin/nametag-art'&&req.method==='POST'){let raw='';for await(const data of req)raw+=data;const pack=JSON.parse(raw);assert.equal(pack.format,'aelo-nametag-art-v1');assert.equal(pack.items.length,17);assert(pack.items.every(i=>i.frames===12&&i.fps===8));++imported;json({ok:true,count:17,ownership_unchanged:true});return;}
 res.writeHead(404);res.end('{}');
});
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let child,socket;
const deadline=setTimeout(()=>{console.error('Shop browser QA timed out');child?.kill();server.close();process.exit(1);},55000);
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
 await send('Page.navigate',{url:base+'/admin'},sessionId);
 async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function until(expression){for(let n=0;n<100;++n){if(await evaluate(expression))return;await pause(40);}throw Error('Condition timed out: '+expression);}
 async function route(name){await evaluate('location.hash='+JSON.stringify('#'+name));await until('!document.getElementById('+JSON.stringify('page-'+name.split('/')[0])+').hidden');await pause(80);}

 await until("document.getElementById('nametag-repair')");
 await evaluate("document.getElementById('key').value='fixture-owner-key';document.getElementById('connect').click()");
 await until("!document.getElementById('desk').hidden");
 await evaluate("document.querySelector('[data-page=uploads]').click()");
 await until("document.getElementById('nametag-repair').getBoundingClientRect().height>0").catch(async e=>{console.error(await evaluate("JSON.stringify({permission:staffPermission,token:!!staffToken,active:[...document.querySelectorAll('[aria-current=page]')].map(n=>n.textContent),chain:(()=>{let n=document.getElementById('nametag-repair'),rows=[];while(n){rows.push([n.tagName,n.id,n.className,n.hidden,getComputedStyle(n).display]);n=n.parentElement;}return rows;})(),errors:document.getElementById('status').textContent})"));throw e;});
 await until('!busy');
 const documentNode=await send('DOM.getDocument',{},sessionId);const {nodeId}=await send('DOM.querySelector',{nodeId:documentNode.root.nodeId,selector:'#nametag-repair-file'},sessionId);
 await send('DOM.setFileInputFiles',{nodeId,files:[path.join(web,'nametag-repair-pack.json')]},sessionId);
 await evaluate("document.getElementById('nametag-repair').requestSubmit()");
 await until("document.getElementById('status').textContent.startsWith('Updated 17')");
 assert.equal(imported,1);assert(await evaluate("!document.querySelector('#nametag-repair button').disabled&&document.getElementById('nametag-repair-file').files.length===0"));
 for(const [width,height] of [[1920,1080],[3840,2160]]){await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);await evaluate("document.getElementById('nametag-repair').scrollIntoView()");await pause(80);assert(await evaluate('document.documentElement.scrollWidth<=innerWidth'));const screenshot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},sessionId);fs.writeFileSync(path.join(root,'build-work','nametag-owner-import-'+width+'.png'),Buffer.from(screenshot.data,'base64'));}
 assert.equal(errors.length,0,JSON.stringify(errors));console.log(JSON.stringify({singleImport:true,sets:17,sourceFileCleared:true,viewports:[1920,3840],liveRequests:0}));
 await send('Browser.close');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{clearTimeout(deadline);socket?.close();child?.kill();server.close();});
