/* Read-only local audit: real repository pages, synthetic accounts, no production writes. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const unified=process.env.AELO_DESIGN_FIXTURE==='1';
const web=path.resolve(__dirname,'../Decoration-Shop'),out=path.resolve(__dirname,unified?'../docs/shop-design-system/validation':'../docs/shop-design-system/baseline');
fs.mkdirSync(out,{recursive:true});
const avatar='22222222-2222-4222-8222-222222222222',store='store_'+'1'.repeat(16);
const items=JSON.parse(fs.readFileSync(path.join(web,'catalog.json'),'utf8')).slice(0,18).map((item,i)=>({...item,available:true,store_id:store,store_name:'Lune Atelier',created_at:i}));
const stores=[{id:store,avatar,name:'Lune Atelier',description:'Original details, made with care.',active:true,sales:12,payable:900}];
const document={schema:1,template:'boutique',branding:{tagline:'Original details, made with care.',description:'A small studio for expressive spaces.',tags:['gothic']},thumbnail:{mode:'collage'},hero:{mode:'static',heading:'Small details. Entirely yours.',text:'The latest collection from Lune Atelier.'},background:{type:'pattern',color:'#d8cced',color2:'#6b4d8d',pattern:'waves'},style:{accent:'#77568f',button:'solid',corners:'round',cards:'flat',icons:'outline',fonts:'editorial'},collections:[],stickers:[],maturity:'general',blocks:[{id:'new',type:'new_arrivals',visible:true,title:'The latest collection',columns:3},{id:'about',type:'about',visible:true,title:'About the creator',text:'Original artwork for profiles and personal spaces.'}]};
const page=()=>({id:store,name:'Lune Atelier',creator_key:avatar,creator_name:'Lune',followers:128,badges:[{label:'Verified creator'}],design:document,thumbnail:document.thumbnail,assets:{},items,featured:items.slice(0,4),can_edit:true,version:'fixture-v1',expires_in:60,platform:{sign_in:false},rates:{configured:true,commission_bps:1500},reviews:[]});
const editor=()=>({store,name:'Lune Atelier',creator_name:'Lune',owner:true,design:document,revision:1,assets:[],items,packs:[],team:[],editor_candidates:[],schedules:[],versions:[{id:'a'.repeat(32),revision:1,state:'draft'}],audit:[],report:{messages:[]},quota:{max_source_bytes:134217728}});
const aliases={'/shop':'marketplace.html','/shop.css':'marketplace.css','/shop.js':'marketplace.js','/admin':'admin.html','/creator-stores':'creator-stores.html','/store-studio':'creator-stores.html','/design-system':'design-system.html'};
if(unified){
 const version=JSON.parse(fs.readFileSync(path.join(web,'design-assets/manifest.json'))).version;
 for(const file of new Set(Object.values(aliases).filter(file=>file.endsWith('.html')))){
  const fixture=path.resolve(__dirname,'../build-work/shop-design-fixtures',file);
  if(!fs.existsSync(fixture)||!fs.readFileSync(fixture,'utf8').includes('data-design="'+version+'"'))throw Error('Stale design HTML: run python tools/render_shop_design_fixtures.py before browser checks');
 }
}
const requests=[],mutations=[];
let ownedIDs=[items[0].id];
const performanceInit=`(()=>{window.audit={lcp:0,cls:0,shifts:[],events:[],longTasks:[]};for(const [type,fn] of [['largest-contentful-paint',e=>audit.lcp=e.startTime],['layout-shift',e=>{if(!e.hadRecentInput){audit.cls+=e.value;audit.shifts.push({value:e.value,at:e.startTime,sources:e.sources.map(s=>({node:s.node?.tagName+'.'+s.node?.className,previous:s.previousRect.toJSON(),current:s.currentRect.toJSON()}))})}}],['event',e=>{if(e.interactionId)audit.events.push({name:e.name,duration:e.duration,id:e.interactionId})}],['longtask',e=>audit.longTasks.push(e.duration)]])try{new PerformanceObserver(list=>list.getEntries().forEach(fn)).observe({type,buffered:true,durationThreshold:16})}catch{}})();`;
async function handler(req,res){
 const url=new URL(req.url,'http://localhost'),name=url.pathname;requests.push(name);
 const json=(data,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(req.method!=='GET'){mutations.push(name);json({error:'Writes are disabled in this audit'},403);return;}
 const file=aliases[name]||name.slice(1),fixture=path.resolve(__dirname,'../build-work/shop-design-fixtures',file),target=unified&&file.endsWith('.html')&&fs.existsSync(fixture)?fixture:path.resolve(web,file);
 if((target.startsWith(web+path.sep)||target===fixture)&&fs.existsSync(target)&&fs.statSync(target).isFile()&&/\.(html|js|css|ttf|woff2|svg|png|webp|json)$/.test(target)){
  const type={'.html':'text/html','.js':'text/javascript','.css':'text/css','.ttf':'font/ttf','.woff2':'font/woff2','.svg':'image/svg+xml','.png':'image/png','.webp':'image/webp','.json':'application/json'}[path.extname(target)];res.writeHead(200,{'Content-Type':type});const raw=fs.readFileSync(target);res.end(unified&&file.endsWith('.html')?raw.toString('utf8').replace('<head>','<head><script>Math.random=()=>1;</script>'):raw);return;
 }
 if(name==='/favicon.ico'){res.writeHead(204);res.end();return;}
 if(name==='/catalog'||name==='/admin/catalog'){json({items,owner:avatar});return;}
 if(name==='/stores'){json({stores});return;}
 if(name==='/shop/session'){json({avatar,csrf:'audit-only',can_sell:true,personal_upload:true});return;}
 if(name==='/me'||name==='/v1/me/entitlements'){json({avatar,revision:'audit-'+ownedIDs.length,owned:ownedIDs,owned_items:items.filter(x=>ownedIDs.includes(x.id)),personal_items:[],equipped:{}});return;}
 if(name==='/creator/me'){json({avatar,can_sell:true,personal_upload:true,terms_version:'creator-direct-payments-1',terms_accepted:true,store:stores[0],listing_fee:7,upload_balance:100,rates:{configured:true,upload_fee:7,commission_bps:1500},earnings:{sales:12,net:2300,payable:900},items:items.slice(0,4)});return;}
 if(name==='/creator/drafts'){json({drafts:[]});return;}
 if(name==='/v1/store-builder/info'){json({enabled:!url.searchParams.has('legacy')});return;}
 if(name==='/v1/store-builder/directory'){json({stores:[page(),{...page(),id:'store_'+'2'.repeat(16),name:'AFTERHOURS'},{...page(),id:'store_'+'3'.repeat(16),name:'FORM / Studio'}]});return;}
 if(name==='/v1/store-builder/page'){json({...page(),expires_in:process.env.AELO_DESIGN_FAST_REFRESH==='1'?1:60});return;}
 if(name==='/v1/store-builder/editor'){json(editor());return;}
 if(name==='/v1/store-builder/mine'){json({stores});return;}
 if(name==='/admin/customers'){json({customers:[]});return;}
 if(name==='/admin/role-styles'){json({styles:{owner:{label:'Owner'},creator:{label:'Creator'}}});return;}
 if(name==='/admin/staff'){json({users:[]});return;}
 if(name==='/admin/alpha'){json({keys:[],required:false});return;}
 if(name==='/admin/design-system/status'){json({stage:'internal',version:'fixture-design-v1',metrics:[]});return;}
 if(name==='/admin/marketplace/settings'){json({configured:true,upload_fee:7,commission_bps:1500});return;}
 if(name==='/admin/marketplace/stores'){json({stores});return;}
 if(name==='/admin/marketplace/access'){json({access:[]});return;}
 if(name==='/admin/marketplace/payouts'){json({balances:[],requests:[],payouts:[]});return;}
 if(name==='/admin/terminal'){json({enabled:false,ready:false,jobs:[]});return;}
 if(name==='/admin/store-builder/queue'){json({versions:[],reports:[]});return;}
 json({error:'No audit fixture for '+name},404);
}
const cases=[
 {id:'shop-home',url:'/shop',ready:"document.querySelector('.product-card')"},
 {id:'creator-directory',url:'/creator-stores',ready:"document.querySelector('.sb-tile:not(.sb-skeleton)')"},
 {id:'creator-store',url:'/creator-stores#store/'+store,ready:"document.querySelector('.sb-store')"},
 {id:'item-dialog',url:'/shop',ready:"document.querySelector('.product-card')&&document.getElementById('connection-label').textContent==='Connected'",action:"document.querySelectorAll('.product-open')[2].click()",after:"document.getElementById('product-dialog').open"},
 {id:'checkout-handoff',url:'/shop',ready:"document.querySelector('.product-card')&&document.getElementById('connection-label').textContent==='Connected'",action:"document.querySelectorAll('.product-open')[2].click()",after:"document.getElementById('product-dialog').open",final:"document.getElementById('product-buy').addEventListener('click',e=>e.preventDefault());document.getElementById('product-buy').click()"},
 {id:'my-items',url:'/shop#collection',ready:"document.querySelector('.product-card')"},
 {id:'creator-dashboard',url:'/shop#studio',ready:"!document.getElementById('studio-content').hidden&&document.getElementById('credit-value').textContent==='Pay per upload'"},
 {id:'store-editor',url:'/store-studio#editor/'+store,ready:"document.querySelector('.sb-inspector')"},
 {id:'admin-login',url:'/admin',ready:"document.getElementById('owner-login-shell')"},
 {id:'admin-overview',url:'/admin',ready:"document.getElementById('connect')",action:"document.getElementById('key').value='local-audit-only';document.getElementById('connect').click()",after:"document.getElementById('desk').hidden===false&&document.getElementById('overview-products').textContent==='18'"},
 {id:'admin-store-review',url:'/admin',ready:"document.getElementById('connect')",action:"document.getElementById('key').value='local-audit-only';document.getElementById('connect').click()",after:"document.getElementById('desk').hidden===false",final:"document.querySelector('#workspace-nav [data-page=store-designs]').click()"}
];
if(unified)cases.push({id:'component-guide',url:'/design-system',ready:"document.querySelector('.as-component-section')"});
module.exports={handler,cases,store,document,items,mutations,setOwned:ids=>ownedIDs=ids};
if(require.main===module)run(handler,async({navigate,evaluate,until,viewport,send,screenshot,errors,pause})=>{
 await send('Page.addScriptToEvaluateOnNewDocument',{source:(unified?'Math.random=()=>1;':'')+(unified&&process.env.AELO_AUDIT_PHASE!=='performance'?"try{localStorage.setItem('aelo.shop.preview-motion','pause')}catch{};":'')+performanceInit});await send('Network.enable');
 const results=[];
 // Optional web fonts deliberately keep first-paint fallback metrics. Warm
 // the real font files for deterministic visual captures; cold performance
 // measurements below keep their original network and loading behavior.
 if(unified&&process.env.AELO_AUDIT_PHASE!=='performance'){
  await navigate('/shop');await evaluate(`Promise.all(['Inter','Manrope','Serif','Mono','Gothic'].flatMap(f=>[400,600,700].map(w=>document.fonts.load(w+' 14px "Aelo '+f+'"'))))`);
 }
 if(process.env.AELO_AUDIT_PHASE!=='performance')for(const [label,width,height] of [['mobile',390,844],['tablet',768,1024],['desktop',1440,1000],['viewer',900,700]]){
  if(process.env.AELO_AUDIT_VIEW&&process.env.AELO_AUDIT_VIEW!==label)continue;
  await viewport(width,height);
  for(const theme of ['light','dark'])for(const item of cases){
   await navigate('/shop');await until("document.readyState==='complete'");await evaluate(`localStorage.setItem('aelo.shop.appearance','${theme}')`);
   await navigate(item.url+(label==='viewer'?(item.url.includes('#')?'':'?viewer=1&avatar='+avatar):''));await until(item.ready);
   if(item.action)await evaluate(item.action);if(item.after)await until(item.after);if(item.final)await evaluate(item.final);
   await pause(90);
   if(unified)await evaluate("(async()=>{for(let pass=0;pass<4;pass++){await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const active=document.getAnimations().filter(a=>Number.isFinite(a.effect.getTiming().iterations)&&['running','pending'].includes(a.playState));if(!active.length)break;await Promise.allSettled(active.map(a=>a.finished));}})()");
   if(unified)await evaluate(`(async()=>{await document.fonts.ready;const visible=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&r.bottom>0&&r.top<innerHeight;};await Promise.allSettled([...document.images].filter(i=>i.src&&visible(i)).map(i=>i.decode()));const backgrounds=[...document.querySelectorAll('.art-tile,.sb-atlas')].filter(visible).map(e=>getComputedStyle(e).backgroundImage).filter(x=>x!=='none');await Promise.allSettled(backgrounds.map(src=>{const i=new Image();i.src=src.slice(5,-2);return i.decode();}));})()`);
   if(unified)await until(`(()=>{const visible=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&r.bottom>0&&r.top<innerHeight;};return [...document.querySelectorAll('.art')].filter(visible).every(e=>!e._aeloArt)&&[...document.images].filter(visible).every(i=>i.complete&&i.naturalWidth>0);})()`);
   if(unified)assert(await evaluate(`(()=>{return [...document.querySelectorAll('.sb-collage-piece img')].every(i=>{const b=i.getBoundingClientRect(),p=i.parentElement.getBoundingClientRect();return !b.width||(b.left>=p.left-.5&&b.right<=p.right+.5&&b.top>=p.top-.5&&b.bottom<=p.bottom+.5);});})()`),'Collage artwork must fit inside its own cell');
   const data=await evaluate(`(()=>{const e=document.querySelector('.primary-button,.sb-primary,button'),s=e&&getComputedStyle(e),body=getComputedStyle(document.body);return {lcp:window.audit.lcp,cls:window.audit.cls,overflow:document.documentElement.scrollWidth>innerWidth+1,body:{font:body.font,fontSize:body.fontSize,color:body.color,background:body.backgroundColor},button:s&&{font:s.font,padding:s.padding,radius:s.borderRadius,color:s.color,background:s.backgroundColor,minHeight:s.minHeight},styles:[...document.styleSheets].map(s=>s.href||'inline'),resources:performance.getEntriesByType('resource').filter(x=>x.initiatorType==='link').map(x=>({url:new URL(x.name).pathname,duration:x.duration,bytes:x.decodedBodySize}))};})()`);
   const file=`${item.id}-${label}-${theme}.png`;await screenshot(path.join(out,file),item.id==='component-guide');results.push({page:item.id,width,height,theme,file,...data});
  }
 }
 if(results.length)fs.writeFileSync(path.join(out,process.env.AELO_AUDIT_VIEW?'screenshots-'+process.env.AELO_AUDIT_VIEW+'.json':'screenshots.json'),JSON.stringify({kind:'Local real-source fixtures; synthetic account/store data; viewport captures',cart:'No website cart or hosted checkout page exists; checkout-handoff captures the existing viewer payment handoff without following the app link.',results,errors,mutations},null,2));
 assert.equal(mutations.length,0,'An audit must never submit a write');
 if(process.env.AELO_AUDIT_PHASE==='matrix'){console.log(JSON.stringify({screenshots:results.length,overflow:results.filter(x=>x.overflow).map(x=>[x.page,x.width,x.theme]),runtime_errors:errors.length,mutations:mutations.length}));return;}
 // Controlled public-page laboratory measurements, not field Core Web Vitals.
 await viewport(390,844);await send('Emulation.setCPUThrottlingRate',{rate:4});
 await send('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:200000,uploadThroughput:93750});
 const perf=[];
 for(const route of ['/shop','/creator-stores'])for(let sample=0;sample<3;sample++){
  await send('Network.setCacheDisabled',{cacheDisabled:true});await navigate(route);await until(route==='/shop'?"document.querySelector('.product-card')":"document.querySelector('.sb-tile')");await pause(700);
  const target=await evaluate("(()=>{const e=document.querySelector('[data-theme-toggle]'),b=e.getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2};})()");
  await send('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...target});await send('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...target});await pause(80);
  const card=await evaluate("(()=>{const e=document.querySelector('.product-card,.sb-tile');e.scrollIntoView({block:'center'});const b=e.getBoundingClientRect();return{x:b.x+b.width/2,y:b.y+b.height/2}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:1,y:1});
  await evaluate("window.auditHover=new Promise(resolve=>{const frames=[];let start=performance.now(),last=start;function step(t){frames.push(t-last);last=t;if(t-start<500)requestAnimationFrame(step);else{frames.sort((a,b)=>a-b);resolve({p95:frames[Math.floor(frames.length*.95)],slow:frames.filter(x=>x>25).length,count:frames.length})}}requestAnimationFrame(step)})");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...card});
  const timing=await evaluate(`new Promise(resolve=>{const frames=[];let start=performance.now(),last=start;function step(t){frames.push(t-last);last=t;if(t-start<500)requestAnimationFrame(step);else{frames.sort((a,b)=>a-b);resolve({...audit,frame_p95_ms:frames[Math.floor(frames.length*.95)],frames_over_25ms:frames.filter(x=>x>25).length,frame_count:frames.length,interaction_max_ms:Math.max(0,...audit.events.map(x=>x.duration)),css_bytes:performance.getEntriesByType('resource').filter(x=>x.name.includes('.css')).reduce((sum,x)=>sum+x.decodedBodySize,0)})}}requestAnimationFrame(step)})`);
  const hover=await evaluate('window.auditHover');perf.push({route,sample,...timing,hover});
 }
 fs.writeFileSync(path.join(out,'performance.json'),JSON.stringify({scope:'Three cold loopback samples per route, CPU 4x, 150 ms RTT, 1.6 Mbps; viewport 390x844; captured lab Event Timing is not field INP. hover contains rAF sampling during a real pointer-enter; this is not a hardware 60-fps certification.',samples:perf},null,2));
 if(unified)assert.ok(perf.every(x=>x.lcp<2500&&x.cls<.05&&x.interaction_max_ms<200),'Mobile performance budgets exceeded');
 console.log(JSON.stringify({screenshots:results.length,overflow:results.filter(x=>x.overflow).map(x=>[x.page,x.width,x.theme]),runtime_errors:errors.length,mutations:mutations.length,performance_samples:perf.length}));
}).catch(error=>{console.error(error);process.exitCode=1;});
