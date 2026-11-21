/* Real atlas cells and shipped shared CSS; isolated loopback browser only. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'..'),shop=path.join(root,'Decoration-Shop');
const manifest=JSON.parse(fs.readFileSync(path.join(shop,'design-assets/manifest.json')));
const output=path.join(root,'docs/decoration-quality');fs.mkdirSync(output,{recursive:true});
const products=[['puppy_cloud_border','square'],['lunar_moth_frame','portrait'],['ribbon_daydream_banner','wide'],['dreem_stickers','square']];
const tiles=products.map(([id,shape])=>`<article class="product-card"><button class="product-open"><div class="art"><div class="art-tile ${shape}" data-source="${id}"></div></div></button><div class="product-info"><h3>${id}</h3></div></article>`).join('');
const stores=products.map(([id,shape])=>`<article class="sb-product"><div class="sb-product-art"><div class="sb-atlas" data-shape="${shape}" data-source="${id}"></div></div><h3>${id}</h3></article>`).join('');
const html=`<!doctype html><html lang="en" data-design="${manifest.version}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/design-assets/${manifest.css}"><script src="/shop-ui-common.js" defer></script><title>Decoration fitting verification</title><body class="aelo-shop"><main><h1>Complete decoration previews</h1><div class="product-grid">${tiles}</div><h2>Creator stores</h2><div class="sb-grid">${stores}</div></main></body></html>`;
const handler=(req,res)=>{
 const url=new URL(req.url,'http://localhost'),name=url.pathname;
 if(name==='/'){res.setHeader('Content-Type','text/html');res.end(html);return;}
 let file;if(name==='/shop-ui-common.js')file=path.join(shop,'shop-ui-common.js');
 else if(/^\/design-assets\/[\w.-]+$/.test(name)||/^\/previews\/[\w.-]+\.png$/.test(name))file=path.join(shop,name.slice(1));
 if(!file||!fs.existsSync(file)){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',file.endsWith('.css')?'text/css':file.endsWith('.js')?'text/javascript':file.endsWith('.png')?'image/png':'font/woff2');res.end(fs.readFileSync(file));
};
run(handler,async({navigate,evaluate,until,viewport,pause,send,screenshot,errors})=>{
 const checks=[];
 for(const width of [390,768,900,1440])for(const theme of ['light','dark']){
  await viewport(width,1000);await navigate('/');
  await evaluate(`document.documentElement.dataset.theme=${JSON.stringify(theme)};`);
  await evaluate(`Promise.all([...document.querySelectorAll('[data-source]')].map(async tile=>{const url='/previews/'+tile.dataset.source+'.atlas.png';const image=new Image();image.src=url;await image.decode();tile.style.backgroundImage='url('+url+')';AeloShopUI.animateAtlasPreview(tile,{frames:12,fps:8});}));`);
  await pause(80);
  const geometry=()=>evaluate(`(()=>[...document.querySelectorAll('[data-source]')].map(tile=>{const b=tile.getBoundingClientRect(),p=tile.parentElement.getBoundingClientRect(),aspect=tile.dataset.shape==='wide'||tile.classList.contains('wide')?4:tile.dataset.shape==='portrait'||tile.classList.contains('portrait')?.5:1;return {id:tile.dataset.source,width:b.width,height:b.height,aspect,contained:b.left>=p.left-.5&&b.right<=p.right+.5&&b.top>=p.top-.5&&b.bottom<=p.bottom+.5};}))()`);
  for(const row of await geometry()){assert(row.contained,JSON.stringify({width,theme,...row}));assert(Math.abs(row.width/row.height-row.aspect)<.01);checks.push({width,theme,...row});}
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:width<600?180:250,y:170});await pause(450);
  for(const row of await geometry())assert(row.contained,'Hover must preserve the complete artwork: '+JSON.stringify(row));
  await evaluate("AeloShopUI.setPreviewMotion('pause')");
  if(width===1440||width===390)await screenshot(path.join(output,`shop-decoration-fit-${width}-${theme}.png`),true);
 }
 await evaluate("AeloShopUI.setPreviewMotion('play')");
 const before=await evaluate("getComputedStyle(document.querySelector('[data-source]')).backgroundPosition");await pause(160);
 assert.notEqual(before,await evaluate("getComputedStyle(document.querySelector('[data-source]')).backgroundPosition"),'Animated cells must still advance');
 assert.equal(errors.length,0,JSON.stringify(errors));
 const result={version:manifest.version,geometry_checks:checks.length,hover:'pass',animation:'pass',runtime_errors:errors.length,checks};
 fs.writeFileSync(path.join(output,'shop-fit.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify({version:manifest.version,geometry_checks:checks.length,hover:'pass',animation:'pass',runtime_errors:errors.length}));
}).catch(error=>{console.error(error);process.exitCode=1;});
