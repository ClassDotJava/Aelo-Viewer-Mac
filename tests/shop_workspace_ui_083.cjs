'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop'),avatar='22222222-2222-4222-8222-222222222222',stage='44444444-4444-4444-8444-444444444444';
let connected=true,revision=1;const drafts=new Map(),posts=[],calls=[];
const product={id:'custom_fixture',name:'Original Moon',kind:'sticker',theme:'gothic',price:100,description:'Original',published:false,available:true,custom:true,creator:avatar,store_id:'fixture_studio',store_name:'Fixture studio',asset:'c'.repeat(64),frames:8,fps:8,edit_revision:'a'.repeat(64)};
const csrf='fixture-only',rates={configured:true,upload_fee:7,commission_bps:1000};
const handler=async(req,res)=>{
 const url=new URL(req.url,'http://localhost'),route=url.pathname;calls.push(route);const json=(value,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(value));};
 const staticFiles={'/shop':'marketplace.html','/admin':'admin.html','/shop.js':'marketplace.js','/shop.css':'marketplace.css','/appearance.css':'appearance.css','/appearance.js':'appearance.js'};
 for(const name of ['shop-ui-common.js','shop-workspace.js','shop-workspace.css','creator-worker.js','owner-workspace.js','owner-studio.js','owner-studio.css'])staticFiles['/'+name]=name;
 if(staticFiles[route]){res.writeHead(200,{'Content-Type':route.endsWith('.js')?'text/javascript':route.endsWith('.css')?'text/css':'text/html'});res.end(fs.readFileSync(path.join(web,staticFiles[route])));return;}
 if(route==='/favicon.ico'){res.writeHead(204);res.end();return;}
 if(route==='/fixture/slow')return;
 if(route==='/assets/'+product.asset+'.png'){
  res.writeHead(200,{'Content-Type':'image/png','Cache-Control':'public,max-age=3600'});
  res.end(fs.readFileSync(path.join(web,'previews','love_letter_border.atlas.png')));return;
 }
 if(route.startsWith('/previews/')){res.writeHead(404);res.end();return;}
 let raw='';for await(const chunk of req)raw+=chunk;const body=JSON.parse(raw||'{}');
 if(req.method==='POST')posts.push({route,body});
 if(route==='/catalog'){json({items:[{...product,id:'test_owned',name:'Owned detail',published:true}]});return;}
 if(route==='/stores'){json({stores:[{id:'fixture_studio',name:'Fixture studio'}]});return;}
 if(route.startsWith('/admin/')){
  const outputs={catalog:{items:[product],owner:avatar,shop_url:'https://fixture.invalid'},'role-styles':{styles:{}},staff:{users:[],invites:[]},roles:{roles:[]},'marketplace/settings':rates,'marketplace/stores':{stores:[]},'marketplace/access':{access:[]},'marketplace/payouts':{balances:[],requests:[],payouts:[]},'workspace/search':{results:[{type:'listing',id:product.id,name:product.name,detail:'Studio'}]},'workspace/reviews':{items:[{item:product.id,name:product.name,creator:avatar,state:'pending',note:''}]},'workspace/audit':{audit:[{id:1,at:1700000000,action:'fixture_review',avatar,item:product.id,note:'Owner fixture'}]},'workspace/reports':{balances:[],payouts:[],sales:[],sends_payments:false},'workspace/review':{ok:true,count:1}};
  json(outputs[route.slice(7)]||{events:[],keys:[],styles:{}});return;
 }
 if(!connected){json({error:'Connect your avatar'},401);return;}
 if(route==='/shop/session'){json({avatar,csrf});return;}
 if(route==='/me'||route==='/v1/me/entitlements'){json({avatar,revision:String(revision),owned:['test_owned'],owned_items:[],equipped:{}});return;}
 if(route==='/creator/me'){json({avatar,items:[product],can_sell:true,personal_upload:true,terms_version:'creator-direct-payments-1',terms_accepted:true,store:{name:'Fixture studio',active:true},rates,earnings:{sales:0,net:0,payable:0}});return;}
 if(route==='/creator/drafts'){
  if(req.method==='POST'){assert.equal(req.headers['x-aelo-csrf'],csrf);if(body.action==='delete'){drafts.delete(body.id);json({ok:true});return;}const value={id:body.id,revision:body.revision+1,updated:1700000000,fields:body.fields};drafts.set(body.id,value);json(value);return;}
  json({drafts:[...drafts.values()]});return;
 }
 if(route==='/v1/uploads/prepare'){assert(body.image.length>20);assert.equal(req.headers['x-aelo-csrf'],csrf);json({id:stage,avatar,stage:'prepared',listing_fee:7,currency:'L$'});return;}
 if(route==='/creator/batch'){assert.equal(body.items[0].price,120);product.price=120;product.name=body.items[0].name;product.edit_revision='b'.repeat(64);++revision;json({ok:true,count:1});return;}
 if(route==='/shop/history'){json({avatar,next_cursor:'',receipts:[{id:stage,item:'test_owned',name:'Owned detail',amount:100,status:'fulfilled',kind:'purchase',created:1700000000,transaction_id:stage,currency:'L$'}]});return;}
 json({error:'No fixture for '+route},404);
};
run(handler,async({evaluate:E,until,pause,viewport,navigate,screenshot,errors,send})=>{
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]});
 await viewport(1920,1080);await navigate('/shop#studio');await until("document.querySelector('#studio-content:not([hidden])')&&document.querySelector('#creator-batch-tools')");
 await until("document.querySelector('.table-scroll input[type=checkbox]')");
 await E("window.studioArt=document.querySelector('#creator-products .art-tile');studioArt.scrollIntoView({block:'center'})");
 await until("studioArt.getAnimations()[0]?.playState==='running'");
 await E("document.querySelector('#creator-products .outline-button').click()");
 await until("document.querySelector('#edit-art .art-tile')?.getAnimations()[0]?.playState==='running'");
 await E("window.editorArt=document.querySelector('#edit-art .art-tile');document.getElementById('edit-dialog').close()");
 await until("!editorArt.isConnected&&editorArt.getAnimations().length===0");
 await E("location.hash='#store/fixture_studio'");await until("document.getElementById('store-title').textContent==='Fixture studio'&&!document.getElementById('page-store').hidden");
 await E("document.querySelector('#products .art-tile').scrollIntoView({block:'center'})");
 await until("document.querySelector('#products .art-tile')?.getAnimations()[0]?.playState==='running'");
 assert.equal(await E("document.querySelector('#products .product-info h3').textContent"),'Owned detail');
 await E("location.hash='#studio'");await until("!document.getElementById('page-studio').hidden");
 assert(await E("document.querySelector('#creator-products .art-tile')===studioArt"),'unchanged creator thumbnail was replaced');
 await E(`(async()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=64;const c=canvas.getContext('2d');c.fillStyle='#dedede';c.fillRect(8,8,48,48);const blob=await new Promise(r=>canvas.toBlob(r));const data=new DataTransfer();data.items.add(new File([blob],'original.png',{type:'image/png'}));const input=document.querySelector('#creator-batch-tools input[type=file]');input.files=data.files;input.dispatchEvent(new Event('change'));})()`);
 await until("document.querySelector('.draft-card img:not([hidden])')&&document.querySelector('.draft-card [role=status]').textContent.includes('saved')");assert.equal(drafts.size,1);
 await E("[...document.querySelectorAll('#creator-batch-tools button')].find(b=>b.textContent==='Prepare ready artwork').click()");await until("document.querySelector('.draft-card a:not([hidden])')");assert(await E("document.querySelector('.draft-card a').href.endsWith('/upload/"+stage+"')"));
 await until("document.querySelector('.draft-card [role=status]').textContent.includes('quoted separately')");assert.equal(posts.filter(p=>p.route==='/v1/uploads/prepare').length,1);assert(!posts.some(p=>/orders|payment|payout|equip/.test(p.route)));
 await E("location.hash='#history'");await until("!document.getElementById('page-history').hidden&&document.querySelector('.receipt-row')");assert(await E("document.querySelector('.receipt-row').textContent.includes('fulfilled')"));
 await E("location.hash='#discover'");await until("!document.getElementById('catalog-area').hidden");await E("document.getElementById('ownership-filter').value='owned';document.getElementById('ownership-filter').dispatchEvent(new Event('change'))");assert.equal(await E("document.querySelectorAll('.product-card').length"),1);
 await E("location.hash='#studio'");await pause(150);
 await E(`(()=>{const file=new File(['item,name,description,theme,price\\r\\ncustom_fixture,"Moon, revised",Original,gothic,120\\r\\n'],'list.csv',{type:'text/csv'});const data=new DataTransfer();data.items.add(file);const input=document.querySelector('input[aria-label="Import listing metadata CSV"]');input.files=data.files;input.dispatchEvent(new Event('change'));})()`);
 await until("document.querySelector('.table-scroll input[type=checkbox]').checked");assert.equal(posts.filter(p=>p.route==='/creator/batch').length,0);
 await E("[...document.querySelectorAll('button')].find(b=>b.textContent==='Save selected').click()");await until("document.querySelector('.table-scroll input[aria-label^=Name]').value==='Moon, revised'");assert.equal(posts.filter(p=>p.route==='/creator/batch').length,1);
 const deadline=await E("(async()=>{const start=performance.now();try{await AeloShopUI.request('/fixture/slow',{},40);}catch(e){return {message:e.message,elapsed:performance.now()-start};}})()");assert(deadline.elapsed<1000&&deadline.message.includes('too long'));
 assert(await E("AeloShopUI.csvText([['=SUM(A1:A2)']]).startsWith(\"\\\"'=\")"));assert(await E("(()=>{try{AeloShopUI.csv('\"unclosed');return false;}catch{return true;}})()"));
 for(const [w,h] of [[375,812],[1920,1080],[3840,2160]]){await viewport(w,h);for(const mode of ['light','dark']){await E("document.documentElement.dataset.theme="+JSON.stringify(mode));assert(await E('document.documentElement.scrollWidth<=innerWidth'),'horizontal overflow at '+w+' '+mode);if(w>=1920){await E("document.getElementById('creator-batch-tools').scrollIntoView({block:'start'});");await screenshot(path.join(root,'build-work','redesign-shop-'+mode+'-'+w+'.png'));}}}
 connected=false;await E("document.getElementById('refresh-studio').click()");await until("document.getElementById('connection-label').textContent==='Sign in'");assert.equal(await E("document.querySelectorAll('.draft-card,.receipt-row').length"),0);
 await viewport(1920,1080);await navigate('/admin');await until("document.getElementById('owner-reviews')");await E("document.getElementById('key').value='fixture-only-owner-key';document.getElementById('connect').click()");await until("!document.getElementById('desk').hidden");
 await E("document.querySelector('#workspace-nav button[data-page=review]').click()");await until("document.querySelector('#owner-reviews tbody input')");await E("document.querySelector('#workspace-nav button[data-page=search]').click()");await until("document.querySelector('#owner-search tbody')?.textContent.includes('listing')");await E("document.querySelector('#workspace-nav button[data-page=audit]').click()");await until("document.querySelector('#owner-audit tbody')?.textContent.includes('fixture_review')");
 assert.equal(errors.length,0,JSON.stringify(errors));console.log(JSON.stringify({backgroundThumbnail:true,drafts:true,progressAndGridHandoff:true,batchCSV:true,receiptPrivacyUI:true,ownershipFilter:true,requestDeadline:true,viewports:[375,1920,3840],lightDark:true,staffSearchReviewAudit:true,liveRequests:0}));
}).catch(e=>{console.error(e);process.exitCode=1;});
