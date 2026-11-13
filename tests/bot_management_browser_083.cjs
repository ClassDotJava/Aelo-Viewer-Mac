/* Isolated owner controls. No live account, object, secret or real L$ is used. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const web=path.resolve(__dirname,'../Decoration-Shop'),posts=[],point={region:'Fixture Region',x:128,y:128,z:25};
const pendingId='88888888-8888-4888-8888-888888888888';
let online=true,start='last',moving=false;
run(async(req,res)=>{
 const name=new URL(req.url,'http://127.0.0.1').pathname;
 const file=name==='/admin'?'admin.html':['/owner-studio.js','/owner-studio.css','/bot-management.js','/bot-management.css','/owner-workspace.js','/shop-ui-common.js','/appearance.js','/appearance.css'].includes(name)?name.slice(1):null;
 if(file){res.setHeader('Content-Type',file.endsWith('.html')?'text/html':file.endsWith('.css')?'text/css':'text/javascript');res.end(fs.readFileSync(path.join(web,file)));return;}
 const json=value=>{res.setHeader('Content-Type','application/json');res.end(JSON.stringify(value));};
 if(req.method==='POST'){
  let raw='';for await(const chunk of req)raw+=chunk;const data=JSON.parse(raw);posts.push(data);assert.equal(name,'/admin/bot-management');
  if('online'in data)online=data.online;if('start'in data)start=data.start;
  if(data.action==='terminal_move')moving=true;
  if(data.action==='stop'){assert.equal(data.id,pendingId);moving=false;}
  json({ok:true});return;
 }
 const values={
  '/admin/catalog':{owner:'22222222-2222-4222-8222-222222222222',items:[]},'/admin/customers':{customers:[]},'/admin/role-styles':{styles:{}},'/admin/staff':{users:[],invites:[]},
  '/admin/marketplace/settings':{configured:true,upload_fee:5,commission_bps:1000,upload_fees:{}},'/admin/marketplace/stores':{stores:[]},'/admin/marketplace/access':{access:[]},'/admin/marketplace/payouts':{balances:[],requests:[],payouts:[]},
  '/admin/workspace/overview':{counts:{},recent:[]},'/admin/events':{events:[]},'/admin/alpha':{keys:[],required:false},'/admin/roles':{roles:[]},'/admin/terminal':{enabled:true,configured:true,ready:true,paused:false,jobs:[]},
  '/admin/bot-management':{online,control:{online,start},worker_seen:1,now:1,snapshot:{location:point,outbox:0},terminal:{location:point,version:2},terminal_busy:moving,jobs:[...moving?[{id:pendingId,action:'terminal_relocate',state:'working',can_stop:true}]:[],{id:'99999999-9999-4999-8999-999999999999',action:'terminal_relocate',state:'done',result:{code:'relocated'}}],locations:[{id:'33333333-3333-4333-8333-333333333333',name:'<img src=x onerror=alert(1)>',location:point}]}
 };
 if(name==='/favicon.ico'){res.statusCode=204;res.end();return;}json(values[name]||{});
},async api=>{
 await api.viewport(1920,1080);await api.navigate('/admin');await api.until('document.querySelector("#workspace-nav")');
 await api.evaluate('document.getElementById("key").value="fixture-owner-key";document.getElementById("connect").click()');
 await api.until('!document.getElementById("desk").hidden');await api.evaluate('document.querySelector("#workspace-nav button[data-page=bot]").click()');
 await api.until('document.getElementById("bot-summary")?.textContent.includes("online")');
 assert.equal(await api.evaluate('document.querySelectorAll("#bot-desk img").length'),0,'location name became markup');
 await api.evaluate('window.confirm=()=>true;[...document.querySelectorAll("#bot-desk button")].find(b=>b.textContent==="Take offline").click()');
 await api.until('document.getElementById("bot-summary").textContent.includes("paused")');
 await api.evaluate('[...document.querySelectorAll("#bot-desk button")].find(b=>b.textContent==="Bring online").click()');
 await api.until('document.getElementById("bot-summary").textContent.includes("online")');
 await api.evaluate('document.getElementById("bot-start-mode").value="home";document.querySelector("#bot-desk .bot-startup").requestSubmit()');
 await api.until('document.getElementById("bot-start-mode").value==="home"');
 await api.until('[...document.querySelectorAll("#bot-desk button")].filter(b=>!b.closest("#bot-wallet")).every(b=>!b.disabled)');
 await api.evaluate('var f=document.querySelectorAll("#bot-desk .bot-location-form")[0];var a=f.querySelectorAll("input");a[1].value="Other Region";f.requestSubmit()');
 await api.until('[...document.querySelectorAll("#bot-desk button")].filter(b=>!b.closest("#bot-wallet")).every(b=>!b.disabled)');
 await api.evaluate('var f=document.querySelectorAll("#bot-desk .bot-location-form")[1];f.querySelectorAll("input")[1].value="Other Region";document.getElementById("bot-relocation-permission").checked=true;f.requestSubmit()');
 await api.until('!document.getElementById("bot-active-stop").hidden&&!document.getElementById("bot-active-stop").disabled');
 await api.evaluate('document.getElementById("bot-active-stop").click()');
 await api.until('document.getElementById("bot-active-stop").hidden');
 assert(posts.some(p=>p.action==='teleport'&&p.location.region==='Other Region'&&p.request_id),JSON.stringify({posts,status:await api.evaluate('document.getElementById("status").textContent'),forms:await api.evaluate('[...document.querySelectorAll("#bot-desk .bot-location-form")].map(f=>[f.checkValidity(),[...f.querySelectorAll("input")].map(x=>[x.value,x.validationMessage])])')}));
 assert(posts.some(p=>p.action==='terminal_move'&&p.confirm_permission===true&&p.location.region==='Other Region'));
 assert(posts.some(p=>p.action==='stop'&&p.id===pendingId));
 assert(posts.some(p=>p.action==='settings'&&p.online===false));assert(posts.some(p=>p.start==='home'));
 for(const [w,h] of [[1920,1080],[780,1080],[390,844]]){await api.viewport(w,h);assert(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),'owner controls overflow at '+w);}
 await api.screenshot(path.resolve(__dirname,'../build-work/bot-management-mobile.png'));
 await api.viewport(1920,1080);await api.screenshot(path.resolve(__dirname,'../build-work/bot-management-desktop.png'));
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));console.log('Owner bot UI: online/offline, startup, destinations, stop action, consent, text safety and desktop/mobile layouts passed.');
}).catch(error=>{console.error(error);process.exitCode=1;});
