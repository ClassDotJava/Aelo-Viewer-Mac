/* Production owner control in an isolated browser; never changes live account access. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {run}=require('./browser_fixture_083.cjs'),root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop'),manifest=JSON.parse(fs.readFileSync(path.join(web,'design-assets/manifest.json')));
const avatar='22222222-2222-4222-8222-222222222222';let maturity=0,posts=[],held=null;
const html=`<!doctype html><html data-theme="light"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/design-assets/${manifest.css}"><body class="aelo-shop"><main><button id="unlock">Owner Studio</button><div id="desk" hidden></div></main><script>let staffToken='',staffPermission='';async function api(action,body){const r=await fetch('/admin/'+action,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});const j=await r.json();if(!r.ok)throw Error(j.error);return j;}document.getElementById('unlock').onclick=()=>{document.getElementById('desk').hidden=false;AeloOwnerStoreBuilder.loadAccess();};</script><script src="/owner-store-builder.js"></script></body></html>`;
run(async(req,res)=>{
 const url=new URL(req.url,'http://localhost'),send=(data,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(url.pathname==='/')return res.end(html);
 if(url.pathname==='/shop/session')return send({avatar});
 if(url.pathname==='/admin/store-builder/viewing-access'){
  if(req.method==='POST'){let raw='';for await(const part of req)raw+=part;const body=JSON.parse(raw);posts.push(body);maturity=body.maturity;return send({avatar,display_name:'Test viewer',maturity});}
  if(url.searchParams.get('avatar')!==avatar)return send({error:'Connect this account first'},404);
  const result={avatar,display_name:'Test viewer',maturity};if(held){held=()=>send(result);return;}return send(result);
 }
 const file=path.resolve(web,'.'+url.pathname);if(!file.startsWith(web+path.sep)||!fs.existsSync(file)){res.writeHead(404);return res.end();}
 res.setHeader('Content-Type',file.endsWith('.js')?'application/javascript':'text/css');res.end(fs.readFileSync(file));
},async({navigate,evaluate,until,viewport,screenshot,errors})=>{
 const folder=path.join(root,'build-work/store-viewing-access');fs.mkdirSync(folder,{recursive:true});const checks=[];
 await viewport(1440,1000);await navigate('/');await evaluate("document.getElementById('unlock').click()");
 await until("!document.getElementById('owner-store-viewing-access').hidden");
 await evaluate("document.getElementById('owner-store-designs').hidden=true;document.getElementById('store-access-connected').click()");
 await until("document.getElementById('store-access-status').textContent.includes('Current access: General')");
 assert.equal(await evaluate("document.getElementById('store-access-avatar').value"),avatar);checks.push('Uses connected Aelo account without entering UUID');
 await evaluate("const r=document.getElementById('store-access-rating');r.value='1';r.dispatchEvent(new Event('change'));const note=document.getElementById('store-access-reason');note.value='Owner checked Moderate eligibility';note.dispatchEvent(new Event('input'));");
 assert.equal(await evaluate("document.getElementById('store-access-save').disabled"),true);checks.push('Cannot save before explicit eligibility confirmation');
 await evaluate("const box=document.getElementById('store-access-confirmed');box.checked=true;box.dispatchEvent(new Event('change'));document.getElementById('store-access-save').click()");
 await until("document.getElementById('store-access-status').textContent.includes('Viewing access saved: General + Moderate')");
 assert.equal(maturity,1);assert.deepEqual(posts,[{avatar,maturity:1,confirmed:true,note:'Owner checked Moderate eligibility'}]);checks.push('Saves the exact confirmed target and rating with audit reason');
 assert.equal(await evaluate("document.getElementById('store-access-save').disabled"),true);checks.push('Confirmation cleared after save');
 await screenshot(path.join(folder,'owner-access-desktop.png'));
 for(const width of [320,390,768,1440]){await viewport(width,1000);assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth+1'),false,'Overflow at '+width);checks.push('Responsive at '+width);}
 await viewport(390,844);await screenshot(path.join(folder,'owner-access-mobile.png'));
 await evaluate("const account=document.getElementById('store-access-avatar');account.value='99999999-9999-4999-8999-999999999999';account.dispatchEvent(new Event('input'));document.getElementById('store-access-load').click()");
 await until("document.getElementById('store-access-status').textContent.includes('Connect this account first')");
 assert.equal(await evaluate("document.getElementById('store-access-save').disabled"),true);checks.push('Unknown/changed account cannot be edited');
 held=true;await evaluate("document.getElementById('store-access-avatar').value='"+avatar+"';document.getElementById('store-access-load').click()");
 await until("document.getElementById('store-access-save').disabled");await evaluate("document.getElementById('desk').hidden=true");
 // Wait for the held response to exist; do not write into the hidden owner view.
 for(let i=0;i<50&&typeof held!=='function';i++)await new Promise(r=>setTimeout(r,10));assert.equal(typeof held,'function');held();held=null;
 await until("document.getElementById('store-access-avatar').value===''");
 assert.equal(await evaluate("document.getElementById('owner-store-viewing-access').hidden"),true);checks.push('Logout clears data and discards late responses');
 await evaluate("staffToken='fixture-moderator';staffPermission='moderator';document.getElementById('desk').hidden=false;AeloOwnerStoreBuilder.loadAccess()");
 assert.equal(await evaluate("document.getElementById('owner-store-viewing-access').hidden"),true);checks.push('Moderators do not receive owner controls');
 assert.deepEqual(errors,[]);fs.writeFileSync(path.join(folder,'browser-check.json'),JSON.stringify({checks,posts,errors},null,2));console.log('PASS: '+checks.length+' owner viewing-access browser checks');
}).catch(error=>{console.error(error);process.exitCode=1;});
