/* Real new artwork and production motion observer, in isolated local Chrome. */

'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');

const {run}=require('./browser_fixture_083.cjs');

const root=path.resolve(__dirname,'..'),web=path.join(root,'Decoration-Shop'),out=path.join(root,'docs/decoration-art-2026');fs.mkdirSync(out,{recursive:true});

const report=JSON.parse(fs.readFileSync(path.join(root,'design/decoration-art-2026/build-report.json'))),index=JSON.parse(fs.readFileSync(path.join(web,'previews/decoration-art-v2/index.json')));

assert.equal(Object.keys(index).length,131);assert(Object.values(index).every(a=>a.animated));

const cards=report.artwork.map(r=>`<article><div class="art ${r.kind}"><img data-id="${r.id}" alt="${r.id.replaceAll('_',' ')}" src="${index[r.id].poster}"></div><h2>${r.id.replaceAll('_',' ')}</h2></article>`).join('');

const html=`<!doctype html><html lang="en"><meta charset="utf-8"><title>New decoration artwork review</title><style>body{background:#15181e;color:#eaf1f6;font:14px system-ui;margin:24px}h1{font-size:22px}main{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px}article{background:#232832;border-radius:12px;overflow:hidden}h2{font-size:12px;font-weight:500;margin:10px}.art{height:280px;padding:8px}.chat,.nametag{height:110px}.border{height:210px}.card{height:170px}img{width:100%;height:100%;object-fit:contain}article:has(.chat),article:has(.nametag){grid-column:span 2}@media(max-width:700px){main{grid-template-columns:repeat(2,minmax(0,1fr))}.art{height:250px}}</style><script src="/shop-ui-common.js" defer></script><script src="/fixture-fit.js" defer></script><body><h1>131 original decorations | actual shipped pixels</h1><main>${cards}</main></body></html>`;

const handler=(req,res)=>{const url=new URL(req.url,'http://fixture');if(url.pathname==='/'){res.setHeader('Content-Type','text/html');res.end(html);return;}if(url.pathname==='/fixture-fit.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync(path.join(__dirname,'decoration_art_fit.js')));return;}const native=/^\/native\/([a-z_]+)\.png$/.exec(url.pathname);const base=native?path.join(root,'source/indra/newview/skins/default/textures/aurexa/decoration-art-v2'):web;const file=native?path.join(base,native[1]+'.png'):path.resolve(base,'.'+url.pathname);if(!file.startsWith(base+path.sep)||!fs.existsSync(file)){res.statusCode=404;res.end();return;}res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.webp')?'image/webp':'image/png');res.end(fs.readFileSync(file));};

run(handler,async({navigate,viewport,evaluate,until,pause,screenshot,errors,send})=>{

 await viewport(1440,1050);await navigate('/');

 await until("[...document.images].every(i=>i.complete&&i.naturalWidth>0)");

 await evaluate(`window.artIndex=${JSON.stringify(index)};AeloShopUI.setPreviewMotion('pause');for(const image of document.images)AeloShopUI.animateArtworkPreview(image,artIndex[image.dataset.id]);`);await pause(150);

 const geometry=await evaluate("[...document.images].map(i=>{const r=i.getBoundingClientRect(),p=i.parentElement.getBoundingClientRect();return {id:i.dataset.id,contained:r.left>=p.left&&r.right<=p.right&&r.top>=p.top&&r.bottom<=p.bottom,poster:i.src.endsWith(artIndex[i.dataset.id].poster),width:i.naturalWidth,height:i.naturalHeight};})");

 assert(geometry.every(i=>i.contained&&i.poster));await screenshot(path.join(out,'all-artwork-desktop.png'),true);

 await evaluate(`window.fitRows=${JSON.stringify(report.artwork)};`);

 await evaluate(`(async()=>{const grid=document.createElement('section');grid.style.cssText='display:grid;grid-template-columns:repeat(4,1fr);gap:12px';grid.id='native-fit';for(const row of fitRows.filter(r=>r.kind==='frame')){const card=document.createElement('article'),canvas=document.createElement('canvas');canvas.width=650;canvas.height=780;canvas.style.cssText='width:100%;height:auto';const c=canvas.getContext('2d'),im=new Image();im.src='/native/'+row.id+'.png';await im.decode();c.fillStyle='#20252e';c.fillRect(0,0,650,780);drawDecorationFit(c,im,row,650,780);const label=document.createElement('h2');label.textContent=row.id;card.append(canvas,label);grid.append(card);}document.body.append(grid);})()`);

 await evaluate("document.querySelector('main').style.display='none';document.querySelector('h1').textContent='Native frame fitting | original proportions | no viewer launched'");await screenshot(path.join(out,'native-frame-fitting.png'),true);

 await evaluate("document.getElementById('native-fit').remove();document.querySelector('main').style.display='grid';window.scrollTo(0,0)");

 await evaluate("AeloShopUI.setPreviewMotion('play')");await pause(250);await until("[...document.images].slice(0,6).every(i=>i.src.endsWith(artIndex[i.dataset.id].animated)&&i.complete)");

 const active=await evaluate("[...document.images].filter(i=>i.src.endsWith(artIndex[i.dataset.id].animated)).length");assert(active>0&&active<131);

 await evaluate("AeloShopUI.setPreviewMotion('pause')");await until("[...document.images].every(i=>i.src.endsWith(artIndex[i.dataset.id].poster))");

 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1050,deviceScaleFactor:4,mobile:false});await evaluate("AeloShopUI.setPreviewMotion('play')");await pause(250);

 assert(await evaluate("[...document.images].slice(0,6).every(i=>i.src.endsWith(artIndex[i.dataset.id].poster))"),'High DPI must retain the sharper full poster instead of enlarging a small movie');

 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});await evaluate("AeloShopUI.setPreviewMotion('match-system')");await pause(100);assert(await evaluate("[...document.images].every(i=>i.src.endsWith(artIndex[i.dataset.id].poster))"));

 await send('Emulation.setDeviceMetricsOverride',{width:390,height:900,deviceScaleFactor:1,mobile:true});await screenshot(path.join(out,'all-artwork-mobile.png'),true);

 assert.equal(errors.length,0);fs.writeFileSync(path.join(out,'browser.json'),JSON.stringify({artworks:131,visible_animations:active,geometry,high_dpi:'sharp posters',reduced_motion:'paused',errors},null,2));console.log(JSON.stringify({artworks:131,visible_animations:active,errors:0}));

}).catch(error=>{console.error(error);process.exitCode=1;});

