/* Actual generated store bundle, isolated browser/account fixtures; no live data writes. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const {run}=require('./browser_fixture_083.cjs'),root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop');
const code=`import sys,json\nfrom pathlib import Path\nfrom types import SimpleNamespace\nfrom unittest.mock import patch\nsys.path.insert(0,${JSON.stringify(web)})\nimport shop_design,store_builder_schema\napi=SimpleNamespace(ROOT=Path(${JSON.stringify(web)}))\nwith patch.object(shop_design,'selection',return_value=(True,[])):\n html=shop_design.render('creator-stores.html',{},api)[0].decode()\nprint(json.dumps(dict(html=html,design=store_builder_schema.default_design())))`;
const python=process.platform==='win32'?['py',['-3.12','-c',code]]:['python3',['-c',code]];
const fixture=JSON.parse(cp.execFileSync(python[0],python[1],{encoding:'utf8'}));
const id='store_0123456789abcdef',general={id:'store_1111111111111111',name:'General Atelier',description:'Fixture',badges:[],followers:0},moderate={id,name:'Moderate Atelier',description:'Fixture',badges:[],followers:0};
let allowance='moderate',signedIn=true,legacy=false,requests=[],published='11111111111111111111111111111111';
const approved='22222222222222222222222222222222';
const editor=()=>({store:id,name:'Test Atelier',creator_name:'Creator',owner:true,revision:2,design:fixture.design,assets:[],items:[],packs:[],team:[],schedules:[],report:{messages:[]},live:{version:published,plain:0},versions:[{id:approved,revision:2,state:'approved',maturity:'moderate',review_note:'',validation:{messages:[]}},{id:'11111111111111111111111111111111',revision:1,state:'approved',maturity:'general',review_note:'',validation:{messages:[]}}]});
const ranks={general:0,moderate:1,adult:2},names=['general','moderate','adult'];
run(async(req,res)=>{
 const url=new URL(req.url,'http://localhost'),send=(data,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(req.method==='POST'){
  let raw='';for await(const part of req)raw+=part;const data=raw?JSON.parse(raw):{};requests.push({path:url.pathname,body:data});
  if(url.pathname.endsWith('/publish'))published=data.version;
  return send({ok:true});
 }
 if(url.pathname==='/creator-stores'||url.pathname==='/store-studio'){res.setHeader('Content-Type','text/html');return res.end(legacy?fs.readFileSync(path.join(web,'creator-stores.html')):fixture.html);}
 if(url.pathname==='/shop/session')return send(signedIn?{csrf:'fixture',avatar:'fixture-viewer'}:{error:'Sign in'},signedIn?200:401);
 if(url.pathname==='/me'||url.pathname==='/v1/me/entitlements')return send({owned:[]});
 if(url.pathname.endsWith('/info'))return send({enabled:true});
 if(url.pathname.endsWith('/editor'))return send(editor());
 if(url.pathname.endsWith('/directory')){
  const selected=url.searchParams.get('maturity')||'general',allowed=signedIn?allowance:'general',effective=names[Math.min(ranks[selected],ranks[allowed])];requests.push({path:url.pathname,maturity:selected});
  return send({stores:ranks[effective]>=1?[general,moderate]:[general],next_cursor:'',expires_in:60,browsing:{requested:selected,allowed,effective,signed_in:signedIn}});
 }
 if(url.pathname.endsWith('/page'))return send({error:'Store unavailable'},404);
 const file=path.resolve(web,'.'+url.pathname);if(!file.startsWith(web+path.sep)||!fs.existsSync(file)){res.writeHead(404);return res.end();}
 res.setHeader('Content-Type',file.endsWith('.js')?'application/javascript':file.endsWith('.css')?'text/css':'application/octet-stream');res.end(fs.readFileSync(file));
},async({navigate,evaluate,until,viewport,errors,screenshot})=>{
 const folder=path.join(root,'build-work/store-visibility-fix');fs.mkdirSync(folder,{recursive:true});const checks=[];
 await viewport(1536,1000);await navigate('/creator-stores');await until("document.querySelector('#store-content-rating')&&document.querySelector('#store-visibility-status')?.textContent.includes('Showing General')");
 assert.equal(await evaluate("document.querySelector('#store-content-rating').value"),'general');
 assert.equal(await evaluate("document.querySelector('#store-main').textContent.includes('Moderate Atelier')"),false);
 assert.equal(await evaluate("[...document.querySelectorAll('#store-main button')].some(x=>x.textContent==='Store preferences')"),true);checks.push('Rating filter and preferences visible directly on Creators');
 await evaluate("const r=document.querySelector('#store-content-rating');r.focus();r.value='moderate';r.dispatchEvent(new Event('change'))");
 await until("document.querySelector('#store-main').textContent.includes('Moderate Atelier')");
 assert.equal(await evaluate("document.activeElement.id"),'store-content-rating');
 assert.equal(await evaluate("JSON.parse(localStorage.getItem('aelo.store.preferences')).maturity"),'moderate');
 assert.equal(requests.filter(x=>x.maturity).at(-1).maturity,'moderate');checks.push('Eligible account sees Moderate after changing filter; choice/focus preserved');
 await screenshot(path.join(folder,'creators-desktop.png'));
 await navigate('/creator-stores');await until("document.querySelector('#store-content-rating')?.value==='moderate'&&document.querySelector('#store-main').textContent.includes('Moderate Atelier')");checks.push('Saved filter survives navigation');
 allowance='general';await navigate('/creator-stores');await until("document.querySelector('#store-visibility-status')?.textContent.includes('general viewing permission')");
 assert.equal(await evaluate("document.querySelector('#store-main').textContent.includes('Moderate Atelier')"),false);checks.push('Account restriction explained; filter grants no permission');
 signedIn=false;await navigate('/creator-stores');await until("document.querySelector('#store-visibility-status')?.textContent.includes('Sign in with an eligible account')");checks.push('Anonymous viewer receives sign-in explanation');
 for(const width of [320,390,768,1536]){await viewport(width,900);assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth+1'),false,'Overflow at '+width);checks.push('No horizontal overflow at '+width);}
 await viewport(390,844);await screenshot(path.join(folder,'creators-mobile.png'));
 await evaluate("[...document.querySelectorAll('#store-main button')].find(x=>x.textContent==='Store preferences').click()");
 assert.equal(await evaluate("document.querySelector('#sb-dialog').open"),true);
 assert.equal(await evaluate("[...document.querySelectorAll('#sb-dialog label')].some(x=>x.textContent.includes('Content rating'))"),true);
 await evaluate("document.querySelector('#sb-dialog').close()");checks.push('Store preferences open directly without Display menu');
 legacy=true;await navigate('/creator-stores');await until("document.querySelector('#store-content-rating')&&document.querySelector('#store-visibility-status')?.textContent.includes('Sign in')");
 assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth+1'),false);checks.push('Legacy page retains visible rating control');
 signedIn=true;legacy=false;allowance='moderate';await viewport(1440,1000);await navigate('/store-studio#editor/'+id);await until("document.querySelector('.sb-editor-head')");
 await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='History / Publish').click()");
 await until("document.querySelector('#sb-dialog-body').textContent.includes('Live: revision 1')");
 await evaluate("[...document.querySelectorAll('.sb-review-row')].find(x=>x.textContent.includes('Revision 2')).querySelectorAll('button')[1].click()");
 await until("document.querySelector('#sb-dialog-body').textContent.includes('Live: revision 2 · moderate')");
 assert.equal(published,approved);assert.equal(await evaluate("document.querySelector('#sb-dialog-body').textContent.includes('Content rating filter')"),true);
 checks.push('History identifies live revision/rating and updates after publishing');
 assert.deepEqual(errors,[]);assert.equal(requests.filter(r=>r.path.endsWith('/publish')).length,1);
 fs.writeFileSync(path.join(folder,'browser-check.json'),JSON.stringify({checks,requests,errors},null,2));console.log('PASS: '+checks.length+' browser checks');
}).catch(error=>{console.error(error);process.exitCode=1;});
