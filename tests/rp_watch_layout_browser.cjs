/* Product page checks. Native SDK syntax is separate; no live service/provider used. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'../Watch-Together/static'),out=path.resolve(__dirname,'../build-work/social-photo-phase23');fs.mkdirSync(out,{recursive:true});
const A='11111111-1111-4111-8111-111111111111',B='22222222-2222-4222-8222-222222222222',C='33333333-3333-4333-8333-333333333333',nonce='99999999-9999-4999-8999-999999999999';
const room={code:'AABBCCDDEE',name:'Friday watch party',revision:1,host:A,locked:false,
 source:{kind:'youtube',id:'M7lc1UVf-VE',url:'https://www.youtube.com/watch?v=M7lc1UVf-VE',live:false},sync:{protocol:2,epoch:'a'.repeat(32),source_generation:1,playback_seq:1,seek_id:null},
 playback:{position:30,anchor:Date.now()/1000,playing:false},members:[{avatar:A,role:'host'},{avatar:B,role:'moderator'}],online:[A,B],queue:[{id:'fixture',by:B,votes:[],source:{url:'https://www.youtube.com/watch?v=M7lc1UVf-VE'}}],chat:[{avatar:B,text:'Ready for the film?'}]};
const fixture=`
window.createdIds=[];const random=crypto.randomUUID.bind(crypto);crypto.randomUUID=()=>{const id=random();createdIds.push(id);return id;};
window.shiftTime=0;const dateNow=Date.now.bind(Date);Date.now=()=>dateNow()+shiftTime;
window.sent=[];window.fetch=async()=>({ok:true,json:async()=>({avatar:'${A}'})});window.roomFixture=${JSON.stringify(room)};
window.emit=v=>socket.onmessage({data:JSON.stringify(v)});
window.WebSocket=class{constructor(){window.socket=this;this.readyState=1;setTimeout(()=>{this.onopen();emit({type:'hello',avatar:'${A}',features:{ui_v2:true,seek_v2:true}});emit({type:'snapshot',room:roomFixture});},10);}send(raw){sent.push(JSON.parse(raw));}close(){}};
`;
const themes={light:{background:'rgb(242,244,248)',surface:'rgb(255,255,255)',text:'rgb(32,41,54)',muted:'rgb(83,98,117)',accent:'rgb(89,71,189)',accentInk:'rgb(255,255,255)',focus:'rgb(88,71,189)'},dark:{background:'rgb(16,20,27)',surface:'rgb(28,35,46)',text:'rgb(237,241,247)',muted:'rgb(180,191,206)',accent:'rgb(194,182,255)',accentInk:'rgb(31,22,61)',focus:'rgb(194,182,255)'}};
const screenshots=[];
run((req,res)=>{
 let file=req.url.split('?')[0];if(file==='/')file='/index.html';file=file.replace(/^\/static/,'');const full=path.join(root,file);
 if(!full.startsWith(root)||!fs.existsSync(full)){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':file.endsWith('.svg')?'image/svg+xml':'text/html');res.end(fs.readFileSync(full));
},async api=>{
 await api.send('Page.addScriptToEvaluateOnNewDocument',{source:fixture});await api.viewport(1920,1080);await api.navigate('/');await api.until('document.documentElement.dataset.watchV2==="true"');
 assert.equal(await api.evaluate('/[0-9a-f]{8}-[0-9a-f-]{27}/i.test(document.body.innerText)'),false);
 await api.evaluate(`RPWatchNative.initialize({nonce:'${nonce}',nativeNames:true,nameMode:'both',mode:'Floating',theme:${JSON.stringify(themes.dark)}})`);
 await api.until('createdIds.length>=1');
 await api.evaluate(`RPWatchNative.names({nonce:'00000000-0000-4000-8000-000000000000',request:createdIds.at(-1),row:{avatar:'${A}',display:'Spoofed',username:'fake'}})`);
 assert.equal(await api.evaluate('document.getElementById("members").textContent.includes("Spoofed")'),false);
 await api.evaluate(`for(const row of [{avatar:'${A}',display:'Morgan',username:'morgan.example'},{avatar:'${B}',display:'River',username:'river.example'}])RPWatchNative.names({nonce:'${nonce}',request:createdIds.at(-1),row});`);
 await api.until('document.getElementById("members").textContent.includes("Morgan (@morgan.example)")');
 assert.match(await api.evaluate('document.getElementById("queue-list").textContent'),/Added by River/);
 assert.match(await api.evaluate('document.getElementById("chat-list").textContent'),/River/);
 await api.evaluate(`RPWatchNative.voice([{avatar:'${B}',voiceAvailable:true,speaking:true,typing:false}]);document.querySelector('[data-tab="people"]').click()`);
 assert.equal(await api.evaluate('document.querySelectorAll(".is-speaking").length'),1);
 await api.evaluate(`document.getElementById('watch-name-mode').value='username';document.getElementById('watch-name-mode').dispatchEvent(new Event('change'))`);
 assert.match(await api.evaluate('document.getElementById("members").textContent'),/morgan.example/);
 await api.evaluate(`document.getElementById('watch-name-mode').value='both';document.getElementById('watch-name-mode').dispatchEvent(new Event('change'))`);
 await api.evaluate(`RPWatchNative.picked({nonce:'${nonce}',avatar:'${B}'})`);
 assert.equal(await api.evaluate('document.getElementById("target-choice").value'),B);
 // Reactions are rendered as names + text, outside the provider player.
 await api.evaluate(`emit({type:'reaction',avatar:'${B}',kind:'heart'})`);
 assert.match(await api.evaluate('document.getElementById("reaction-rail").textContent'),/River/);
 for(const theme of ['light','dark'])for(const scale of [1,2])for(const tab of ['queue','chat','people']){
  await api.send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:scale,mobile:false});
  await api.evaluate(`RPWatchNative.theme(${JSON.stringify(themes[theme])});document.querySelector('[data-tab="${tab}"]').click();scrollTo(0,0)`);
  assert.equal(await api.evaluate('getComputedStyle(document.documentElement).color'),themes[theme].text.replaceAll(',',', '));
  assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
  assert.equal(await api.evaluate('/[0-9a-f]{8}-[0-9a-f-]{27}/i.test(document.body.innerText)'),false);
  const overlap=await api.evaluate(`(()=>{const nodes=[...document.querySelectorAll('button,input,select')].map(n=>({n,r:n.getBoundingClientRect()})).filter(x=>x.r.width&&x.r.height&&getComputedStyle(x.n).visibility!=='hidden');const hits=[];for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){const a=nodes[i],b=nodes[j];if(a.n.contains(b.n)||b.n.contains(a.n))continue;if(Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left)>2&&Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top)>2)hits.push([a.n.id,b.n.id]);}return hits;})()`);
  assert.deepEqual(overlap,[],JSON.stringify({theme,scale,tab,overlap}));
  const name='watch-'+tab+'-'+theme+'-'+(scale===1?'1080p':'4k')+'.png';await api.screenshot(path.join(out,name));const png=fs.readFileSync(path.join(out,name));assert.equal(png.readUInt32BE(16),1920*scale);assert.equal(png.readUInt32BE(20),1080*scale);screenshots.push(name);
 }
 for(const mode of ['Docked','Fullscreen','Mini','Floating']){
  await api.evaluate(`RPWatchNative.mode({mode:'${mode}'})`);assert.equal(await api.evaluate('document.body.dataset.watchMode'),mode);assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 }
 // Failed resolution never exposes protocol identifiers; a later valid reply recovers.
 await api.evaluate(`roomFixture.revision++;roomFixture.members.push({avatar:'${C}',role:'viewer'});emit({type:'snapshot',room:roomFixture});shiftTime=9000;`);
 await api.pause(600);assert.match(await api.evaluate('document.getElementById("members").textContent'),/Name unavailable/);
 assert.equal(await api.evaluate('/[0-9a-f]{8}-[0-9a-f-]{27}/i.test(document.body.innerText)'),false);
 await api.viewport(560,660);assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 await api.evaluate(`document.body.append(RPWatchNames.node('44444444-4444-4444-8444-444444444444'));RPWatchNames.paint()`);
 await api.send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
 assert.equal(await api.evaluate('getComputedStyle(document.querySelector(".name-loading")).animationName'),'none');
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));
 fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify({passed:true,screenshots,checks:['native token transfer','cold/warm/failure name labels','nonce rejection','queue/chat/moderation names','picker selection','name preference','local SL voice indicator','safe reactions','4 window-layout modes','reduced motion','no visible UUIDs','no overlapping controls'],native_viewer_runtime_tested:false},null,2)+'\n');
 console.log('Watch V2 product page passed: native-bridge doubles, names/privacy fallbacks, modes, light/dark, 1080p/4K, narrow layouts and reduced motion.');
}).catch(e=>{console.error(e);process.exitCode=1;});
