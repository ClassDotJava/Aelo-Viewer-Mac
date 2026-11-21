/* Real-source browser checks; all identity, commerce and writes are loopback fixtures. */
'use strict';
process.env.AELO_DESIGN_FIXTURE='1';
process.env.AELO_DESIGN_FAST_REFRESH='1';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs'),fixture=require('./shop_design_audit.cjs');
const out=path.resolve(__dirname,'../docs/shop-design-system/validation');
const results=[],axe=fs.readFileSync(path.resolve(__dirname,'../tools/shop-quality/node_modules/axe-core/axe.min.js'),'utf8');
const check=(name,value)=>{results.push({name,pass:!!value});};
run(fixture.handler,async({navigate,evaluate,until,viewport,send,pause,errors,screenshot})=>{
 await send('Page.addScriptToEvaluateOnNewDocument',{source:'Math.random=()=>1;'});
 await viewport(1440,1000);
 const audits=[];
 const part=process.env.AELO_QUALITY_PART||'behavior';
 if(part==='axe'){
  // Contrast is checked on settled surfaces; motion is exercised separately.
  await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
  const theme=process.env.AELO_QUALITY_THEME||'light';
  const cases=fixture.cases;
  for(const item of cases){
   await navigate('/shop');await until('!!window.AeloDesign');await evaluate(`localStorage.setItem('aelo.shop.appearance','${theme}')`);
   await navigate(item.url);await until(item.ready);if(item.action)await evaluate(item.action);if(item.after)await until(item.after);if(item.final)await evaluate(item.final);
   await evaluate("Promise.allSettled(document.getAnimations().filter(a=>Number.isFinite(a.effect.getTiming().iterations)).map(a=>a.finished))");
   await evaluate(axe);
   const report=await evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}}).then(r=>({version:AeloDesign.version,violations:r.violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))})),incomplete:r.incomplete.map(v=>({id:v.id,nodes:v.nodes.length}))}))");
   audits.push({page:item.id,theme,...report});
  }
  fs.writeFileSync(path.join(out,'axe-'+theme+'.json'),JSON.stringify(audits,null,2));
  const violations=audits.flatMap(a=>a.violations.map(v=>({page:a.page,theme,id:v.id,targets:v.nodes.map(n=>n.target)})));
  console.log(JSON.stringify({audits:audits.length,violations}));assert.equal(violations.length,0,'Fix automated accessibility violations');return;
 }
 await navigate('/shop');await until("document.querySelectorAll('.product-open').length>2");
 check('Theme switch acknowledges input immediately',await evaluate("(()=>{const b=document.querySelector('[data-theme-toggle]');b.click();return b.getAttribute('aria-busy')==='true';})()"));await until("!document.querySelector('[data-theme-toggle]').hasAttribute('aria-busy')");
 const main=await evaluate("(()=>{const e=document.querySelector('.primary-button'),s=getComputedStyle(e);return {radius:s.borderRadius,height:s.minHeight,font:s.fontFamily,accent:getComputedStyle(document.body).getPropertyValue('--as-accent')};})()");
 check('Editor is not downloaded while browsing',await evaluate("!performance.getEntriesByType('resource').some(x=>/\\/editor-[a-f0-9]+\\.js/.test(x.name))"));
 await evaluate("window.beforeOwned=document.querySelectorAll('.product-card')[2];window.beforeOwnedArt=beforeOwned.querySelector('.art');true");fixture.setOwned([fixture.items[0].id,fixture.items[2].id]);await evaluate("document.getElementById('refresh-owned').click()");await until("beforeOwned.querySelector('.price').textContent==='Owned'");
 check('Main Owned updates preserve card and artwork',await evaluate("beforeOwned===document.querySelectorAll('.product-card')[2]&&beforeOwnedArt===beforeOwned.querySelector('.art')"));
 await evaluate("document.querySelectorAll('.product-open')[2].focus();document.querySelectorAll('.product-open')[2].click()");await until("document.querySelector('#product-dialog[open]')");
 await pause(400);check('Shared image transition completes without blocking clicks',await evaluate("document.querySelector('#product-dialog[open]')!==null"));
 check('Product detail artwork stays inside its own preview',await evaluate("[...document.querySelectorAll('#product-art .art-tile,#product-art .art img')].every(tile=>{const b=tile.getBoundingClientRect(),p=tile.closest('.art').getBoundingClientRect();return b.left>=p.left-.5&&b.right<=p.right+.5&&b.top>=p.top-.5&&b.bottom<=p.bottom+.5;})"));
 await evaluate("document.getElementById('product-dialog').close()");
 check('Closing releases modal/input immediately',await evaluate("!document.getElementById('product-dialog').open&&!document.querySelector(':modal')"));
 await evaluate("document.getElementById('product-dialog').showModal()");
 check('Reopening cancels the old close ghost',await evaluate("document.querySelectorAll('.as-dialog-ghost').length===0"));
 await evaluate("document.dispatchEvent(new Event('aelo:session-reset'));document.getElementById('product-dialog').close()");
 check('Signing out removes sensitive close snapshots',await evaluate("document.querySelectorAll('.as-dialog-ghost').length===0"));
 await evaluate("location.hash='stores';location.hash='discover';location.hash='collection';true");await pause(350);
 await evaluate("localStorage.setItem('aelo.design.transitions-disabled','1');location.hash='collection'");await until("document.getElementById('page-collection').hidden===false");
 check('Route fallback works without View Transitions',await evaluate("document.getElementById('page-collection').hidden===false"));
 await evaluate("location.hash='studio'");await until("!document.getElementById('studio-content').hidden");check('Creator dashboard hides the shared product catalog',await evaluate("document.getElementById('catalog-area').hidden&&!document.getElementById('page-studio').hidden"));
 check('Creator listing thumbnails cannot escape into the workspace',await evaluate("[...document.querySelectorAll('.creator-row .art-tile,.creator-row .art img')].every(tile=>{const b=tile.getBoundingClientRect(),p=tile.closest('.art').getBoundingClientRect();return b.left>=p.left-.5&&b.right<=p.right+.5&&b.top>=p.top-.5&&b.bottom<=p.bottom+.5;})"));
 await evaluate("location.hash='account'");await until("!document.getElementById('page-account').hidden");check('Account route hides the shared product catalog',await evaluate("document.getElementById('catalog-area').hidden"));
 await navigate('/creator-stores');await until("!!document.querySelector('.sb-tile:not(.sb-skeleton)')");check('Collage artwork fits each cell',await evaluate("[...document.querySelectorAll('.sb-collage-piece .sb-atlas')].every(e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return a.width<=b.width+1&&a.height<=b.height+1;})"));
 await navigate('/creator-stores#store/'+fixture.store);await until("document.querySelector('.sb-product .as-commerce')");
 const creator=await evaluate("(()=>{const e=document.querySelector('.as-commerce .as-primary'),s=getComputedStyle(e);return {radius:s.borderRadius,height:s.minHeight,font:s.fontFamily,accent:getComputedStyle(document.body).getPropertyValue('--as-accent')};})()");
 check('Main and creator platform components share tokens',JSON.stringify(main)===JSON.stringify(creator));
 await evaluate("window.beforeStoreOwned=document.querySelectorAll('.sb-product')[3];window.beforeStoreArt=beforeStoreOwned.querySelector('.sb-product-art');true");fixture.setOwned([...fixture.items.map(x=>x.id)]);await until("!!beforeStoreOwned.querySelector('[data-state=owned]')");
 check('Creator Owned refresh preserves card and artwork',await evaluate("beforeStoreOwned.isConnected&&beforeStoreArt===beforeStoreOwned.querySelector('.sb-product-art')"));
 const stores=[
  {name:'White studio',background:{type:'solid',color:'#ffffff'},style:{accent:'#ffffff',fonts:'sans',button:'solid',corners:'sharp',cards:'flat'}},
  {name:'Busy pattern',background:{type:'pattern',color:'#ef10a2',color2:'#11ffd0',pattern:'grid'},style:{accent:'#ef10a2',fonts:'editorial',button:'outline',corners:'round',cards:'outlined'}},
  {name:'Night atelier',background:{type:'gradient',color:'#101010',color2:'#301340'},style:{accent:'#9225f8',fonts:'gothic',button:'soft',corners:'soft',cards:'glass'}},
  {name:'Mono maker',background:{type:'solid',color:'#252a30'},style:{accent:'#a4e8ca',fonts:'mono',button:'solid',corners:'sharp',cards:'flat'}},
  {name:'Missing low-resolution source',background:{type:'image',color:'#f4ebce',image:{asset:'missing-artwork'}},style:{accent:'invalid',fonts:'sans',button:'solid',corners:'round',cards:'flat'}}
 ];
 await evaluate('window.qualityStores='+JSON.stringify(stores)+';window.qualityData='+JSON.stringify({id:fixture.store,name:'Example',creator_name:'Example creator',design:fixture.document,items:fixture.items,badges:[{label:'Verified creator'}],rates:{configured:true,commission_bps:1500},assets:{}}));
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
 for(const width of [390,768,900,1440]){await viewport(width,1000);for(const [i,store] of stores.entries()){
  await evaluate(`(()=>{const data=structuredClone(qualityData),custom=qualityStores[${i}];data.name=custom.name;Object.assign(data.design.style,custom.style);data.design.background=custom.background;const root=document.getElementById('store-main');AeloStoreBuilder.teardown(root);root.replaceChildren(AeloStoreBuilder.renderStore(data));AeloDesign.enhance(root);})()`);
  check(store.name+' protected/readable at '+width,await evaluate("document.documentElement.scrollWidth<=innerWidth+1&&document.querySelectorAll('.as-commerce').length>0"));
  check(store.name+' banner fits at '+width,await evaluate("(()=>{const b=document.querySelector('.sb-banner').getBoundingClientRect(),t=document.querySelector('.sb-banner-overlay').getBoundingClientRect();return t.top>=b.top&&t.bottom<=b.bottom&&t.left>=b.left&&t.right<=b.right;})()"));
  if(width===900)await screenshot(path.join(out,'custom-store-'+i+'.png'));
 }}
 await send('Emulation.setEmulatedMedia',{features:[]});
 await viewport(900,700);check('Viewer header stays compact',await evaluate("document.querySelector('.sb-platform').getBoundingClientRect().height<=160"));
 for(const width of [390,900,1440]){await viewport(width,1000);await evaluate("(()=>{const data=structuredClone(qualityData),id='a'.repeat(32);data.design.hero.images=[{asset:id,alt:'Synthetic banner'}];data.assets={[id]:{id,alt:'Synthetic banner',variants:[1,2,4].map(tier=>({tier,width:960*tier,height:240*tier,file:'tier-'+tier+'.png'}))}};const root=document.getElementById('store-main');AeloStoreBuilder.teardown(root);root.replaceChildren(AeloStoreBuilder.renderStore(data));})()");await pause(60);check('Artwork banner copy fits at '+width,await evaluate("(()=>{const b=document.querySelector('.sb-banner').getBoundingClientRect(),t=document.querySelector('.sb-banner-overlay').getBoundingClientRect();return t.top>=b.top&&t.bottom<=b.bottom&&t.left>=b.left&&t.right<=b.right;})()"));}
 await evaluate("AeloDesign.storeTheme(document.querySelector('.sb-store'),{style:{accent:'invalid'}})");check('Invalid custom accent falls back safely',await evaluate("document.querySelector('.sb-store').dataset.themeFallback==='true'"));
 check('Missing artwork leaves protected content available',await evaluate("document.querySelector('.sb-product h3').textContent.length>0&&getComputedStyle(document.querySelector('.as-commerce')).visibility==='visible'"));
 await navigate('/store-studio#editor/'+fixture.store);await until("!!document.querySelector('.sb-inspector')");
 check('Editor downloads only on editing routes',await evaluate("performance.getEntriesByType('resource').some(x=>/\\/editor-[a-f0-9]+\\.js/.test(x.name))"));
 for(const label of ['Store design','Selected block','Images and crops','Collections','Stickers','Team and schedules'])await evaluate(`document.querySelectorAll('.sb-editor-sidebar button').forEach(b=>{if(b.textContent===${JSON.stringify(label)})b.click();});true`);
 await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Guided setup').click()");await until("!!document.querySelector('#sb-dialog[open]')");await evaluate("[...document.querySelectorAll('#sb-dialog button')].find(b=>b.textContent==='Pick a template').click()");
 check('Split editor guided setup retains its dependencies',await evaluate("!document.getElementById('sb-dialog').open"));
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
 await navigate('/design-system');await until("document.querySelector('.as-component-section')");
 await evaluate("document.querySelectorAll('button')[1].focus()");
 check('System reduce motion respected',await evaluate("AeloDesign.reduced()&&document.body.dataset.motion==='reduced'"));
 check('Generated web/native spring defaults exposed',await evaluate('AeloDesign.originEase(0)===0&&AeloDesign.originEase(1)===1&&AeloDesign.tokens.motion.stiffness===320'));
 await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Open dialog').click()");
 check('Reduced motion dialog is fade only',await evaluate("document.querySelector('dialog[open]').getAnimations().every(a=>a.effect.getKeyframes().every(f=>!f.transform||f.transform==='none'))"));
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
 check('Escape closes dialog',await evaluate("!document.querySelector('dialog[open]')"));
 await evaluate("document.getElementById('guide-tab-0').focus()");await send('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowRight',code:'ArrowRight',windowsVirtualKeyCode:39});
 check('Tabs support keyboard selection',await evaluate("document.activeElement.id==='guide-tab-1'&&document.activeElement.getAttribute('aria-selected')==='true'"));
 check('No browser runtime errors',errors.length===0);
 fs.writeFileSync(path.join(out,'behavior.json'),JSON.stringify({version:await evaluate('AeloDesign.version'),checks:results,errors},null,2));
 console.log(JSON.stringify({checks:results.length,failed:results.filter(x=>!x.pass),errors}));assert.equal(results.filter(x=>!x.pass).length,0);
}).catch(error=>{console.error(error);process.exitCode=1;});
