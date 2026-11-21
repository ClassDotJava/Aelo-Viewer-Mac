/* Real Chromium, isolated profile and loopback-only store service fixtures. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {run}=require('./browser_fixture_083.cjs'),web=path.resolve(__dirname,'../Decoration-Shop');
const zlib=require('node:zlib');
function png(width,height){
 const crc=buffer=>{let result=0xffffffff;for(const byte of buffer){result^=byte;for(let bit=0;bit<8;bit++)result=(result>>>1)^((result&1)?0xedb88320:0);}return (result^0xffffffff)>>>0;};
 const chunk=(kind,data)=>{const type=Buffer.from(kind),size=Buffer.alloc(4),sum=Buffer.alloc(4);size.writeUInt32BE(data.length);sum.writeUInt32BE(crc(Buffer.concat([type,data])));return Buffer.concat([size,type,data,sum]);};
 const header=Buffer.alloc(13);header.writeUInt32BE(width);header.writeUInt32BE(height,4);header[8]=8;header[9]=6;
 const row=Buffer.alloc(width*4+1);for(let x=1;x<row.length;x+=4){row[x]=90;row[x+1]=120;row[x+2]=160;row[x+3]=255;}
 return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',header),chunk('IDAT',zlib.deflateSync(Buffer.concat(Array.from({length:height},()=>row)))),chunk('IEND',Buffer.alloc(0))]);
}
const bannerId='c'.repeat(32),logoId='d'.repeat(32),assets=Object.fromEntries([[bannerId,960,240],[logoId,128,128]].map(([id,w,h])=>[id,{id,alt:'Fixture artwork',variants:[1,2,4].map(tier=>({tier,width:w*tier,height:h*tier,file:'tier-'+tier+'.png'}))}]));
const store='store_'+'1'.repeat(16),csrf='store-fixture-only',posts=[];
const design={schema:1,template:'boutique',branding:{tagline:'Small originals, made with care.',description:'A studio for little details.',tags:['gothic']},thumbnail:{mode:'collage'},hero:{mode:'static',heading:'The latest collection',text:'Thoughtful details for your world.'},background:{type:'pattern',color:'#c3afdf',color2:'#563a7d',pattern:'waves'},style:{accent:'#77568f',button:'solid',corners:'round',cards:'flat',icons:'outline',fonts:'editorial'},collections:[{id:'studio',name:'Studio collection',items:['piece_1']}],stickers:[],maturity:'general',blocks:['featured','collections','new_arrivals','best_sellers','sale','about','fit_guide','gallery','video','announcements','links','reviews','faq','contact','spacer','divider'].map(type=>({id:type,type,visible:true,title:type.replaceAll('_',' '),...(type==='faq'?{faq:[{question:'How do I buy?',answer:'Use the platform Buy button.'}]}:{}),...(['links','contact'].includes(type)?{links:[{label:'Marketplace',url:'https://marketplace.secondlife.com/stores/1'}]}:{}),...(['about','fit_guide','announcements'].includes(type)?{text:'The protected text surface remains readable over the custom background.'}:{}),...(['featured','new_arrivals','best_sellers','sale'].includes(type)?{columns:3}:{}),...(type==='spacer'?{height:24}:{})}))};
const items=Array.from({length:6},(_,i)=>({id:'piece_'+i,name:'Original detail '+i,price:100+i,available:true,created_at:i,sale_count:i}));
design.hero.images=[{asset:bannerId,alt:'Wide fixture artwork'}];design.logo={asset:logoId,alt:'Studio mark',shape:'circle'};
let revision=1,document=structuredClone(design);
const page=()=>({id:store,name:'Small Hours Atelier',creator_name:'Studio Creator',description:'Independent originals',followers:42,badges:[{label:'Verified creator'}],design:document,thumbnail:document.thumbnail,logo:document.logo,assets,items,featured:items.slice(0,4),can_edit:true,expires_in:60,platform:{sign_in:false},rates:{configured:true,commission_bps:1500},reviews:[{display_name:'A customer',stars:5,body:'Thoughtful details.'}]});
const state=()=>({store,name:'Small Hours Atelier',creator_name:'Studio Creator',owner:true,design:document,revision,assets:[],items,packs:[],team:[],editor_candidates:[],schedules:[],versions:[{id:'a'.repeat(32),revision,state:'draft'}],audit:[],report:{messages:[]},quota:{max_source_bytes:134217728}});
const fixtures={'/creator-stores':'creator-stores.html','/store-studio':'creator-stores.html','/shop-ui-common.js':'shop-ui-common.js','/store-builder.js':'store-builder.js','/store-builder.css':'store-builder.css','/appearance.js':'appearance.js'};
run(async(req,res)=>{
 const url=new URL(req.url,'http://localhost'),name=url.pathname;
 const json=(value,status=200)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(value));};
 if(fixtures[name]){res.writeHead(200,{'Content-Type':name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html'});res.end(fs.readFileSync(path.join(web,fixtures[name])));return;}
 if(name.startsWith('/store-fonts/')){res.writeHead(200,{'Content-Type':'font/ttf'});res.end(fs.readFileSync(path.join(web,name.slice(1))));return;}
 if(name.startsWith('/v1/store-builder/image/')){const [,id,file]=name.match(/image\/([^/]+)\/([^/]+)$/)||[];const variant=assets[id]?.variants.find(x=>x.file===file);if(variant){res.writeHead(200,{'Content-Type':'image/png'});res.end(png(variant.width,variant.height));return;}}
 if(name.startsWith('/previews/')||name==='/favicon.ico'){res.writeHead(404);res.end();return;}
 if(req.method==='POST'){
  let text='';for await(const chunk of req)text+=chunk;const body=JSON.parse(text||'{}');posts.push({name,body});assert.equal(req.headers['x-aelo-csrf'],csrf);
  if(name.endsWith('/save')){assert.equal(body.revision,revision);document=body.design;revision++;json({revision,version:'b'.repeat(32),report:{messages:[]}});return;}
  if(name.endsWith('/check')){json({messages:[],readability:{regular_min:4.5}});return;}
  json({ok:true});return;
 }
 if(name==='/shop/session'){json({csrf,avatar:'fixture-avatar'});return;}
 if(name==='/me'){json({owned:['piece_0']});return;}
 if(name==='/v1/store-builder/info'){json({enabled:true});return;}
 if(name==='/v1/store-builder/directory'){
  const offset=Number(url.searchParams.get('cursor')||'0'),list=Array.from({length:Math.min(24,200-offset)},(_,i)=>({...page(),id:'store_'+(i+offset).toString(16).padStart(16,'0')}));
  json({stores:list,next_cursor:offset+24<200?String(offset+24):''});return;
 }
 if(name==='/v1/store-builder/page'){json(page());return;}
 if(name==='/v1/store-builder/editor'){json(state());return;}
 if(name==='/v1/store-builder/mine'){json({stores:[{id:store,name:'Small Hours Atelier'}]});return;}
 json({error:'Unknown fixture endpoint'},404);
},async({navigate,evaluate,until,viewport,send,screenshot,errors,pause})=>{
 const evidence=[];await viewport(1920,1080);await navigate('/creator-stores');await until("document.querySelectorAll('.sb-tile').length===24");
 assert.equal(await evaluate("Array.from({length:256},(_,i)=>'#'+i.toString(16).padStart(2,'0').repeat(3)).every(color=>{const a=AeloStoreBuilder.luminance(color),b=AeloStoreBuilder.luminance(AeloStoreBuilder.ink(color));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)>=4.5;})"),true,'All neutral accent values need AA button contrast');
 assert.deepEqual(await evaluate("(()=>{const asset={variants:[{width:960,height:240,tier:1},{width:1920,height:480,tier:2},{width:3840,height:960,tier:4}]};return [AeloStoreBuilder.chosenTier(asset,1300,325).tier,AeloStoreBuilder.chosenTier(asset,390,331).tier,AeloStoreBuilder.chosenTier(asset,5000,1250)];})()"),[2,2,null],'Artwork density checks must use both displayed axes');
 assert.equal(await evaluate("document.querySelectorAll('a a').length"),0,'Directory cards must never nest checkout links');
 assert.equal(await evaluate("document.querySelectorAll('.sb-tile').length"),24,'Only one page of the 200-store fixture is mounted');
 await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Next').click()");await until("document.querySelector('.sb-pagination')?.textContent.includes('Page 2')");
 await navigate('/creator-stores#store/'+store);await until("document.querySelectorAll('.sb-block').length>=14");
 await until("[...document.querySelectorAll('.sb-banner img')].some(x=>x.complete&&x.naturalWidth===1920&&x.style.opacity==='1')");
 assert.equal(await evaluate("document.querySelector('.sb-logo img').naturalWidth"),128,'The real logo image should use its sharp, sufficient 1x source');
 await until("document.querySelector('.sb-product-art [role=img]')?.textContent==='Preview unavailable'");
 for(const [w,h] of [[1920,1080],[2560,1440],[3840,2160],[1024,768],[390,844]]){
  await viewport(w,h);for(const scale of [0.6,0.8,1,1.25,1.5]){
   await send('Emulation.setPageScaleFactor',{pageScaleFactor:scale});
   const result=await evaluate(`({overflow:document.documentElement.scrollWidth>innerWidth+1,products:[...document.querySelectorAll('.sb-product')].every(x=>x.getBoundingClientRect().width>0),buy:[...document.querySelectorAll('.sb-product a')].every(x=>x.textContent.includes('Buy')||x.textContent.includes('Preview')),blocks:document.querySelectorAll('.sb-block').length})`);
   assert.equal(result.overflow,false,JSON.stringify({w,h,scale,result}));assert.equal(result.products,true);assert.equal(result.buy,true);evidence.push({w,h,scale,...result});
  }
 }
 await send('Emulation.setPageScaleFactor',{pageScaleFactor:1});await viewport(1440,1000);
 await until("document.querySelector('.sb-banner img')?.style.opacity==='1'");
 const directory=path.resolve(__dirname,'../docs/creator-stores/validation');fs.mkdirSync(directory,{recursive:true});await evaluate("document.body.dataset.appearance='light'");await screenshot(path.join(directory,'store-light.png'));
 await evaluate("document.body.dataset.appearance='dark'");await screenshot(path.join(directory,'store-dark.png'));
 await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Plain mode').click()");assert.equal(await evaluate("document.querySelector('.sb-banner')===null? 'none':getComputedStyle(document.querySelector('.sb-banner')).display"),'none');
 await navigate('/store-studio#editor/'+store);await until("document.querySelector('.sb-inspector')");
 const title=await evaluate("document.querySelector('.sb-editor-head').textContent");assert.ok(title.includes('Small Hours'));
 await evaluate("const label=[...document.querySelectorAll('.sb-inspector label')].find(x=>x.firstChild.textContent==='Tagline');label.querySelector('input').value='Autosaved original';label.querySelector('input').dispatchEvent(new Event('change'));");
 await until("document.querySelector('.sb-live-state')?.textContent.includes('Draft saved')");assert.ok(posts.some(x=>x.name.endsWith('/save')&&x.body.design.branding.tagline==='Autosaved original'));
 await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Page / directory card').click()");assert.equal(await evaluate("document.querySelectorAll('.sb-preview>.sb-tile').length"),1);
 await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Guided setup').click()");assert.equal(await evaluate("document.querySelector('dialog').open"),true);
 await evaluate("document.querySelector('dialog').close()");await viewport(390,844);assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth+1'),false);
 await viewport(1440,1000);await screenshot(path.join(directory,'editor.png'));
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
 assert.equal(errors.length,0,JSON.stringify(errors));fs.writeFileSync(path.join(directory,'browser-matrix.json'),JSON.stringify({evidence,requests:posts.map(x=>x.name),errors},null,2));
 console.log('PASS: 200-store paging, 25 resolution/scale cases, all blocks, protected checkout, Plain mode, autosave, card preview and guided setup.');
}).catch(error=>{console.error(error);process.exitCode=1;});
