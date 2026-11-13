'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs'),root=path.resolve(__dirname,'../Decoration-Shop');
const posts=[],avatar='22222222-2222-4222-8222-222222222222',qid='44444444-4444-4444-8444-444444444444';
let fresh=true,payments=[];
const point={region:'Fixture',x:128,y:128,z:25};
run(async(req,res)=>{
 const name=new URL(req.url,'http://127.0.0.1').pathname;
 const file=name==='/admin'?'admin.html':['/owner-studio.js','/owner-studio.css','/bot-management.js','/bot-management.css','/owner-workspace.js','/shop-ui-common.js','/appearance.js','/appearance.css'].includes(name)?name.slice(1):null;
 if(file){res.setHeader('Content-Type',file.endsWith('.html')?'text/html':file.endsWith('.css')?'text/css':'text/javascript');res.end(fs.readFileSync(path.join(root,file)));return;}
 const json=v=>{res.setHeader('Content-Type','application/json');res.end(JSON.stringify(v));};
 if(req.method==='POST'){
  let raw='';for await(const chunk of req)raw+=chunk;const data=JSON.parse(raw);posts.push({path:name,data});assert.equal(name,'/admin/bot-wallet');
  if(data.action==='quote')return json({quote:qid,expires:Date.now()/1000+120,recipient:data.recipient,amount:data.amount,reason:data.reason,memo:'AELO-WALLET-'+qid+' | '+data.reason});
  if(data.action==='send'){payments=[{id:qid,recipient:avatar,amount:50,reason:'Artwork <img src=x onerror=alert(1)>',state:'queued',created:Date.now()/1000,updated:Date.now()/1000,result:{}}];return json({ok:true,payment:payments[0]});}
  return json({ok:true});
 }
 if(name==='/admin/bot-management')return json({online:true,control:{online:true,start:'last'},snapshot:{location:point},terminal:{location:point,version:2},terminal_busy:false,terminal_ready:true,jobs:[],locations:[],wallet:{avatar,balance:1250,observed:Date.now()/1000,fresh,reserved:400,pending:payments.length?50:0,available:payments.length?800:850,busy:payments.length>0,limits:{per_transfer:10000,daily:50000},payments}});
 const values={'/admin/catalog':{owner:avatar,items:[]},'/admin/customers':{customers:[]},'/admin/role-styles':{styles:{}},'/admin/staff':{users:[],invites:[]},'/admin/marketplace/settings':{configured:true,upload_fee:5,commission_bps:1000,upload_fees:{}},'/admin/marketplace/stores':{stores:[]},'/admin/marketplace/access':{access:[]},'/admin/marketplace/payouts':{balances:[],requests:[],payouts:[]},'/admin/workspace/overview':{counts:{},recent:[]},'/admin/events':{events:[]},'/admin/alpha':{keys:[],required:false},'/admin/roles':{roles:[]}};
 json(values[name]||{});
},async api=>{
 await api.viewport(1440,1000);await api.navigate('/admin');await api.until('document.querySelector("#workspace-nav")');
 await api.evaluate(`document.getElementById('key').value='fixture-owner';document.getElementById('connect').click()`);await api.until('!document.getElementById("desk").hidden');
 await api.evaluate(`document.querySelector('#workspace-nav button[data-page=bot]').click()`);await api.until('document.getElementById("bot-wallet-balance")?.textContent.includes("1,250")');
 await api.evaluate(`document.getElementById('bot-wallet-recipient').value='${avatar}';document.getElementById('bot-wallet-amount').value='50';document.getElementById('bot-wallet-reason').value='Artwork <img src=x onerror=alert(1)>';document.querySelector('#bot-wallet form').requestSubmit()`);
 await api.until('!document.getElementById("bot-wallet-review").hidden');
 assert.equal(posts.length,1);assert.equal(posts[0].data.action,'quote');assert.equal(await api.evaluate('document.querySelectorAll("#bot-wallet img").length'),0);
 assert.match(await api.evaluate('document.getElementById("bot-wallet-review-text").textContent'),/50.*22222222/s);
 await api.evaluate(`document.getElementById('bot-wallet').scrollIntoView()`);await api.screenshot(path.resolve(__dirname,'../build-work/wallet-review-desktop.png'));
 await api.viewport(430,930);await api.pause(100);assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 await api.screenshot(path.resolve(__dirname,'../build-work/wallet-review-mobile.png'));
 await api.evaluate(`document.getElementById('bot-wallet-confirm').click()`);await api.until('document.getElementById("bot-wallet-history").textContent.includes("queued")');
 assert.equal(posts.filter(p=>p.data.action==='send').length,1);assert.equal(posts[1].data.quote,qid);assert.equal(posts[1].data.confirmed,true);
 assert.equal(await api.evaluate('document.querySelectorAll("#bot-wallet img").length'),0);
 fresh=false;await api.evaluate(`[...document.querySelectorAll('#bot-desk button')].find(b=>b.textContent==='Refresh status').click()`);await api.until('document.getElementById("bot-wallet-balance").textContent.includes("last known")');
 assert.equal(await api.evaluate('document.querySelector("#bot-wallet button[type=submit]").disabled'),true);
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));console.log('Owner wallet desktop/mobile, explicit payment review, safe reason text, queued outcome and stale-balance controls passed. No real money used.');
}).catch(e=>{console.error(e);process.exitCode=1;});
