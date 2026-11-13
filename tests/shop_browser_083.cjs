/* Headless browser regressions against loopback fixtures only. No live shop API. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),os=require('node:os');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop');
const chrome=process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'aelo-shop-qa-'));
const avatar='22222222-2222-4222-8222-222222222222',csrf='fixture-only';
const catalog=Array.from({length:2400},(_,i)=>({id:'test_'+String(i).padStart(4,'0'),name:'Original '+i,description:i===2399?'Unique needle':'Original studio artwork',collection:'Summer',theme:'breeze',kind:i%2?'banner':'border',price:2400-i,available:i!==1,store_id:i%2?'studio_b':'studio_a',store_name:i%2?'Studio B':'Studio A',...(i%3===0?{custom:true,asset:i.toString(16).padStart(64,'0')}:{})}));
Object.assign(catalog[0],{frames:5,fps:4});
Object.assign(catalog[3],{frames:1,fps:4});
Object.assign(catalog[4],{preview_frames:12});
Object.assign(catalog[5],{preview_frames:12});
const personal={id:'custom_personal',name:'Private personal original',kind:'banner',price:1,personal:true,custom:true,asset:'f'.repeat(64)};
const privateItem={id:'custom_owned',name:'Private owned original',kind:'border',price:20,available:false,custom:true,asset:'e'.repeat(64)};
const stores=[{id:'studio_a',name:'Studio A'},{id:'studio_b',name:'Studio B'}];
const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=','base64');
let connected=true,activeImages=0,maxImages=0,imageRequests=0;
const apiCalls=[],posts=[],extraOwned=[];
const server=http.createServer(async(req,res)=>{
 const url=new URL(req.url,'http://localhost');const name=url.pathname;
 const json=(data,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(name.startsWith('/previews/')||name.startsWith('/assets/')){
  ++imageRequests;++activeImages;maxImages=Math.max(maxImages,activeImages);
  setTimeout(()=>{--activeImages;if(['/previews/test_0002.png','/previews/test_0005.atlas.png'].includes(name)){res.writeHead(404);res.end();return;}res.writeHead(200,{'Content-Type':'image/png','Cache-Control':'public,max-age=3600'});res.end(png);},90);return;
 }
 const files={'/shop':'marketplace.html','/shop.js':'marketplace.js','/shop.css':'marketplace.css','/appearance.js':'appearance.js','/appearance.css':'appearance.css','/shop-ui-common.js':'shop-ui-common.js','/shop-workspace.js':'shop-workspace.js','/shop-workspace.css':'shop-workspace.css','/creator-worker.js':'creator-worker.js'};
 if(files[name]){res.writeHead(200,{'Content-Type':name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html'});res.end(fs.readFileSync(path.join(web,files[name])));return;}
 if(name==='/favicon.ico'){res.writeHead(204);res.end();return;}
 apiCalls.push(name);
 if(req.method==='POST'){
  posts.push(name);assert.equal(req.headers['x-aelo-csrf'],csrf);
  if(name==='/shop/logout'){connected=false;json({ok:true});return;}
  json({error:'Mutations are disabled in this fixture'},403);return;
 }
 if(name==='/catalog'){json({items:catalog});return;}
 if(name==='/stores'){json({stores});return;}
 if(!connected){json({error:'Connect your avatar'},401);return;}
 if(name==='/shop/session'){json({avatar,csrf,can_sell:true,personal_upload:true});return;}
 if(name==='/me'){json({avatar,owned:[catalog[0].id,catalog[1].id,privateItem.id,personal.id],owned_items:[catalog[0],catalog[1],privateItem],personal_items:[personal],equipped:{banner:personal.id}});return;}
 if(name==='/v1/me/entitlements'){json({avatar,revision:'fixture-'+extraOwned.length,owned:[catalog[0].id,catalog[1].id,privateItem.id,personal.id,...extraOwned],owned_items:[catalog[0],catalog[1],privateItem],personal_items:[personal],equipped:{banner:personal.id}});return;}
 if(name==='/creator/drafts'){json({drafts:[]});return;}
 if(name==='/creator/me'){json({avatar,can_sell:true,personal_upload:true,terms_version:'creator-direct-payments-1',terms_accepted:true,store:{name:'Studio A',active:true},listing_fee:7,upload_balance:100,rates:{configured:true,upload_fee:7,commission_bps:1000},earnings:{sales:4,net:36,payable:36},items:[personal,privateItem]});return;}
 json({error:'No fixture for '+name},404);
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
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]},sessionId);
 await send('Page.navigate',{url:base+'/shop?viewer=1&avatar='+avatar},sessionId);
 async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function until(expression){for(let n=0;n<100;++n){if(await evaluate(expression))return;await pause(40);}throw Error('Condition timed out: '+expression);}
 async function route(name){await evaluate('location.hash='+JSON.stringify('#'+name));await until('!document.getElementById('+JSON.stringify('page-'+name.split('/')[0])+').hidden');await pause(80);}
 await until("document.querySelectorAll('.product-card').length===12&&document.getElementById('connection-label').textContent==='Connected'");
 await pause(750);
 assert.equal(await evaluate("document.getElementById('result-count').textContent"),'2399 decorations');
 assert(imageRequests<12,'offscreen previews were fetched eagerly');
 assert(maxImages<=2,'preview network concurrency exceeded two');
 const initialImages=imageRequests;
 await evaluate("window.__card=document.querySelector('.product-card');window.__art=__card.querySelector('.art');window.__favorite=__card.querySelector('.favorite-button');__favorite.focus();__favorite.click()");
 assert(await evaluate("document.querySelector('.product-card')===__card&&__card.querySelector('.art')===__art&&document.activeElement===__favorite&&__favorite.getAttribute('aria-pressed')==='true'"),'favorite rebuilt cards or lost focus');
 await pause(250);assert.equal(imageRequests,initialImages,'favorite restarted preview requests');
 await evaluate("window.__tile=__card.querySelector('.art-tile');__tile.scrollIntoView({block:'center'})");
 assert.equal(await evaluate("document.getElementById('preview-motion').value"),'play');
 assert(await evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"));
 await until("__tile.getAnimations()[0]?.playState==='running'&&getComputedStyle(__tile).backgroundPositionY!=='0%'");
 await evaluate("window.chooseGifMotion=value=>{const control=document.getElementById('preview-motion');control.value=value;control.dispatchEvent(new Event('change'));};chooseGifMotion('match-system')");
 await until("__tile.getAnimations()[0]?.playState==='paused'&&__tile.getAnimations()[0].currentTime===0");
 assert.equal(await evaluate('getComputedStyle(__tile).backgroundPosition'),'0% 0%');
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]},sessionId);
 await until("__tile.getAnimations()[0]?.playState==='running'");
 await evaluate("chooseGifMotion('pause')");
 await until("__tile.getAnimations()[0]?.playState==='paused'&&__tile.getAnimations()[0].currentTime===0");
 assert.equal(await evaluate("localStorage.getItem('aelo.shop.preview-motion')"),'pause');
 await evaluate("chooseGifMotion('play')");
 await until("__tile.getAnimations()[0]?.playState==='running'");
 await evaluate("window.scrollTo(0,document.body.scrollHeight)");
 await until("__tile.getAnimations()[0]?.playState==='paused'");
 await evaluate("document.getElementById('products').scrollIntoView();");await pause(700);
 assert(await evaluate("document.querySelectorAll('.art.unavailable').length>=1"),'missing image did not show a fallback');
 await evaluate("window.__staticTile=[...document.querySelectorAll('.product-card')].find(card=>card.querySelector('h3').textContent==='Original 3').querySelector('.art-tile');__staticTile.scrollIntoView({block:'center'})");
 await until("__staticTile.style.backgroundImage!==''");
 assert.equal(await evaluate('__staticTile.getAnimations().length'),0,'static artwork animated');
 await evaluate("window.__builtIn=[...document.querySelectorAll('.product-card')].find(card=>card.querySelector('h3').textContent==='Original 4').querySelector('.art-tile');__builtIn.scrollIntoView({block:'center'})");
 await until("__builtIn.style.backgroundImage.includes('test_0004.atlas.png')&&__builtIn.getAnimations()[0]?.playState==='running'");
 await evaluate("window.__fallback=[...document.querySelectorAll('.product-card')].find(card=>card.querySelector('h3').textContent==='Original 5');__fallback.scrollIntoView({block:'center'})");
 await until("__fallback.querySelector('.art img')?.src.endsWith('/previews/test_0005.png')");
 await evaluate("__card.querySelector('.product-open').click()");
 await until("document.querySelector('#product-art .art-tile')?.getAnimations()[0]?.playState==='running'");
 await evaluate("document.getElementById('product-dialog').close()");
 await until("document.querySelector('#product-art .art-tile')?.getAnimations()[0]?.playState==='paused'");
 await evaluate("window.__mutations=0;window.__observer=new MutationObserver(es=>{for(const e of es)if(e.type==='childList')++__mutations;});__observer.observe(document.getElementById('products'),{childList:true});var q=document.getElementById('search');for(const value of ['un','unique','unique needle']){q.value=value;q.dispatchEvent(new Event('input'));}");
 await pause(70);assert.equal(await evaluate('window.__mutations'),0,'search rendered before the debounce');
 await until("document.getElementById('result-count').textContent==='1 decoration'");
 assert.equal(await evaluate('__tile.getAnimations().length'),0,'removed card retained its animation');
 assert.equal(await evaluate("document.querySelector('.product-info h3').textContent"),'Original 2399');
 assert.equal(await evaluate('window.__mutations'),1,'typing rebuilt the grid more than once');
 await evaluate("var q=document.getElementById('search');q.value='';q.dispatchEvent(new Event('input'));");
 await until("document.getElementById('result-count').textContent==='2399 decorations'");
 await evaluate("document.getElementById('next').click()");assert.equal(await evaluate("document.getElementById('page-count').textContent"),'2 / 200');
 await route('stores');assert.equal(await evaluate("document.querySelectorAll('.store-card').length"),2);
 assert(await evaluate("[...document.querySelectorAll('.store-card .text-link')].map(n=>n.textContent).join(',')==='1200 originals  →,1199 originals  →'"));
 await evaluate("window.__store=document.querySelector('.store-card')");await route('discover');await route('stores');assert(await evaluate("document.querySelector('.store-card')===__store"),'unchanged stores rebuilt');
 await route('store/studio_b');assert.equal(await evaluate("document.getElementById('result-count').textContent"),'1199 decorations');
 await route('collection');assert.equal(await evaluate("document.getElementById('result-count').textContent"),'4 decorations');
 assert(await evaluate("[...document.querySelectorAll('.product-info h3')].some(n=>n.textContent==='Private personal original')"),'personal_items was omitted when owned_items was present');
 await evaluate("[...document.querySelectorAll('.product-card')].find(n=>n.textContent.includes('Private personal original')).querySelector('.product-open').click()");
 assert(await evaluate("document.getElementById('product-dialog').open&&document.getElementById('product-buy').hidden&&document.getElementById('product-equip').href.includes('/equip/custom_personal')"));
 await evaluate("document.getElementById('product-dialog').close()");
 await route('studio');await until("document.getElementById('credit-value').textContent==='Pay per upload'");
 await evaluate("document.getElementById('upload-name').value='Draft preserved';document.getElementById('upload-scope').value='personal';document.getElementById('upload-scope').dispatchEvent(new Event('change'));");
 assert(await evaluate("document.getElementById('fee-note').textContent.includes('Shop listing: free')&&!document.getElementById('upload-submit').disabled"));
 await route('discover');await route('studio');assert.equal(await evaluate("document.getElementById('upload-name').value"),'Draft preserved');
 for(const [width,height] of [[1920,1080],[3840,2160]]){
  await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);await pause(120);
  assert(await evaluate('document.documentElement.scrollWidth<=innerWidth'),'creator page has horizontal overflow at '+width);
  const screenshot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},sessionId);
  fs.writeFileSync(path.join(root,'build-work','direct-shop-creator-'+width+'.png'),Buffer.from(screenshot.data,'base64'));
 }

 await route('discover');await evaluate("document.querySelector('[data-theme-toggle]').click()");
 const theme=await evaluate('document.documentElement.dataset.theme');await evaluate("document.querySelector('[data-theme-toggle]').click()");assert.notEqual(await evaluate('document.documentElement.dataset.theme'),theme);
 await route('discover');await evaluate("[...document.querySelectorAll('.product-card')].find(n=>n.textContent.includes('Original 3')).querySelector('.product-open').click()");
 await evaluate("document.getElementById('product-buy').addEventListener('click',e=>e.preventDefault());document.getElementById('product-buy').click()");extraOwned.push('test_0003');
 await until("document.getElementById('product-buy').hidden&&!document.getElementById('product-equip').hidden");await evaluate("document.getElementById('product-dialog').close()");
 const createURL=new URL(await evaluate("document.getElementById('account-create').href"));assert.equal(createURL.searchParams.get('avatar'),avatar);assert.equal(createURL.searchParams.get('mode'),'create');assert.equal(createURL.searchParams.get('start'),'1');
 await route('account');await evaluate("document.getElementById('logout').click()");await until("document.getElementById('connection-label').textContent==='Sign in'");
 await route('collection');assert.equal(await evaluate("document.querySelectorAll('.product-card').length"),0);assert(await evaluate("!document.getElementById('product-dialog').open&&document.getElementById('product-art').children.length===0"),'private product survived logout');
 await route('studio');assert(await evaluate("document.getElementById('studio-content').hidden&&document.getElementById('creator-products').children.length===0"),'private creator data survived logout');
 assert.deepEqual(posts,['/shop/logout']);assert.equal(errors.length,0,JSON.stringify(errors));assert(maxImages<=2);
 // A fresh guest page must not tear down public cards on each expected 401.
 await send('Page.addScriptToEvaluateOnNewDocument',{source:"window.__gridRebuilds=0;const replace=Element.prototype.replaceChildren;Element.prototype.replaceChildren=function(...nodes){if(this.id==='products')++window.__gridRebuilds;return replace.apply(this,nodes);};"},sessionId);
 await evaluate("localStorage.setItem('aelo.shop.preview-motion','system')");
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]},sessionId);
 await send('Page.navigate',{url:base+'/shop?viewer=1&avatar='+avatar},sessionId);
 await until("document.getElementById('result-count')?.textContent==='2399 decorations'&&document.getElementById('connection-label').textContent==='Sign in'");await pause(350);
 assert.equal(await evaluate('window.__gridRebuilds'),1,'guest sign-in check rebuilt the public grid');
 assert.equal(await evaluate("document.getElementById('preview-motion').value"),'play','saved Auto mode should migrate to playback');
 await route('account');
 for(const [width,height] of [[1920,1080],[3840,2160]]){await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);await pause(100);assert(await evaluate('document.documentElement.scrollWidth<=innerWidth'));const screenshot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},sessionId);fs.writeFileSync(path.join(root,'build-work','website-shop-account-'+width+'.png'),Buffer.from(screenshot.data,'base64'));}
 assert.equal(errors.length,0,JSON.stringify(errors));
 console.log(JSON.stringify({fixtureItems:catalog.length,maxConcurrentPreviews:maxImages,initialPreviewRequests:initialImages,cardReuse:true,searchDebounce:true,privateItems:true,creatorDraft:true,themeToggle:true,automaticOwned:true,accountLinksPreserveAvatar:true,logoutClearsPrivateData:true,guestGridRebuilds:1,liveRequests:0}));
 await send('Browser.close');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{clearTimeout(deadline);socket?.close();child?.kill();server.close();/* Chrome may still hold the temporary profile briefly. */});
