/* Disposable loopback fixture. No live endpoints, downloads or money transfers. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const web=path.resolve(__dirname,'../Decoration-Shop'),posts=[],unknown=[];
const job='99999999-9999-4999-8999-999999999999',avatar='22222222-2222-4222-8222-222222222222';let paused=false;
run(async(req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1'),name=url.pathname;
 const files={"/bot-management.js":"bot-management.js","/bot-management.css":"bot-management.css",'/admin':'admin.html','/owner-studio.js':'owner-studio.js','/owner-workspace.js':'owner-workspace.js','/owner-studio.css':'owner-studio.css','/shop-ui-common.js':'shop-ui-common.js','/appearance.js':'appearance.js','/appearance.css':'appearance.css'};
 if(files[name]){res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(path.join(web,files[name])));return;}
 const json=value=>{res.setHeader('Content-Type','application/json');res.end(JSON.stringify(value));};
 if(req.method==='POST'){
  let raw='';for await(const chunk of req)raw+=chunk;const data=JSON.parse(raw);posts.push({name,data});
  assert.equal(name,'/admin/terminal');if(data.action==='pause')paused=data.paused;json({ok:true});return;
 }
 const values={
  '/admin/catalog':{owner:avatar,items:[{id:'fixture_banner',name:'Fixture',theme:'cute',kind:'banner',price:100,available:true}]},
  '/admin/customers':{customers:[]},'/admin/role-styles':{styles:{}},'/admin/staff':{users:[],invites:[]},
  '/admin/marketplace/settings':{configured:true,upload_fee:5,commission_bps:1000,upload_fees:{}},
  '/admin/marketplace/stores':{stores:[]},'/admin/marketplace/access':{access:[]},'/admin/marketplace/payouts':{balances:[],requests:[],payouts:[]},
  '/admin/workspace/overview':{counts:{},recent:[]},'/admin/events':{events:[]},'/admin/alpha':{keys:[],required:false},'/admin/roles':{roles:[]},
  '/admin/terminal':{enabled:true,configured:true,ready:!paused,paused,jobs:[{id:job,kind:'creator',recipient:avatar,amount:90,state:'failed',detail:'<img src=x onerror=alert(1)>',transaction_id:null}]}
 };
 if(name in values){json(values[name]);return;}if(name==='/favicon.ico'){res.statusCode=204;res.end();return;}unknown.push(name);json({});
},async api=>{
 await api.viewport(1920,1080);await api.navigate('/admin');await api.until('document.querySelector("#workspace-nav")');
 await api.evaluate('document.getElementById("key").value="fixture-key-no-live-access";document.getElementById("connect").click()');
 await api.until('document.querySelector("#background-payout-terminal [role=status]").textContent.includes("ready")');
 await api.evaluate('document.querySelector("#workspace-nav button[data-page=sales]").click()');
 await api.until('!document.getElementById("marketplace-settlements").classList.contains("workspace-page-off")');
 assert.equal(await api.evaluate('document.querySelectorAll("#background-payout-terminal img").length'),0,'job text executed as markup');
 await api.evaluate('[...document.querySelectorAll("#background-payout-terminal button")].find(b=>b.textContent==="Pause new payout jobs").click()');
 await api.until('document.querySelector("#background-payout-terminal [role=status]").textContent.includes("paused")');
 await api.evaluate('[...document.querySelectorAll("#background-payout-terminal button")].find(b=>b.textContent==="Resume new payout jobs").click()');
 await api.until('document.querySelector("#background-payout-terminal [role=status]").textContent.includes("ready")');
 await api.evaluate('window.confirm=()=>true;var form=document.querySelector("#background-payout-terminal form");form.querySelector("input[minlength]").value="Grid-confirmed failure reviewed";form.querySelector("input[type=checkbox]").checked=true;form.requestSubmit()');
 await api.until('document.querySelector("#background-payout-terminal [role=status]").textContent.includes("ready")');await api.pause(150);
 assert(posts.some(p=>p.data.action==='retry'&&p.data.id===job&&p.data.checked_grid_history===true));
 for(const [w,h] of [[1920,1080],[3840,2160]]){await api.viewport(w,h);assert(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),'Owner layout overflow');}
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));
 assert(!/Cannot read|undefined|Error:/.test(await api.evaluate('document.getElementById("status").textContent')),'Unexpected owner error; fixture misses: '+unknown.join(','));
 await api.screenshot(path.resolve(__dirname,'../build-work/background-terminal-owner-4k.png'));
 console.log('Background terminal owner UI: status, pause/resume, reconciliation, text safety and 1080p/4K layouts passed.');
}).catch(e=>{console.error(e);process.exitCode=1;});
