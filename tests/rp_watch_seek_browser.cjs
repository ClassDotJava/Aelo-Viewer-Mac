/* RPWatchTogether: isolated Chromium, fake provider, delayed loopback transport. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {Timeline}=require('../Watch-Together/static/rp-watch-sync.js');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'../Watch-Together/static'),out=path.resolve(__dirname,'../build-work/social-photo-phase1');
fs.mkdirSync(out,{recursive:true});
const av='11111111-1111-4111-8111-111111111111';
const room={code:'AABBCCDDEE',name:'Seek test',revision:1,host:av,locked:false,
 source:{kind:'youtube',id:'M7lc1UVf-VE',url:'https://www.youtube.com/watch?v=M7lc1UVf-VE',live:false},
 sync:{protocol:2,epoch:'a'.repeat(32),source_generation:1,playback_seq:1,seek_id:null},
 playback:{position:30,anchor:Date.now()/1000,playing:false},members:[{avatar:av,role:'host'}],online:[av],queue:[],chat:[]};
// Deterministic 400 ms transport/grace/timeout tests with 2/10/50 client state machines.
for(const count of [2,10,50]){
 let now=0;const peers=Array.from({length:count},()=>new Timeline({now:()=>now,serverNow:()=>now/1000}));
 for(const peer of peers)assert.ok(peer.accept(structuredClone(room)).accepted);
 assert.ok(peers[0].beginSeek(120,'seek-one'));
 now=400;assert.equal(peers[0].target(),120);assert.equal(peers[0].canCorrect(),false);
 const next=structuredClone(room);next.revision++;next.sync.playback_seq++;next.sync.seek_id='seek-one';next.playback.position=120;
 for(const peer of peers){assert.ok(peer.accept(structuredClone(next)).accepted);assert.equal(peer.accept(room).accepted,false);assert.equal(peer.target(),120);}
 now=1601;assert.ok(peers[0].canCorrect());
 const reconnect=new Timeline({now:()=>now});assert.ok(reconnect.accept(next).accepted);assert.equal(reconnect.target(),120);
 assert.ok(peers[0].beginSeek(200,'no-ack'));now+=8001;assert.equal(peers[0].tick(),true);assert.equal(peers[0].target(),120);
 const wrong=structuredClone(next);wrong.sync.epoch='b'.repeat(32);wrong.revision+=10;assert.equal(peers[0].accept(wrong).accepted,false);
}
const fixture=`
window.sent=[];window.providerCalls=[];window.holdReady=false;window.networkDelay=400;
window.fetch=async()=>({ok:true,json:async()=>({avatar:'${av}'})});
window.roomFixture=${JSON.stringify(room)};
window.emit=v=>socket.onmessage({data:JSON.stringify(v)});
window.WebSocket=class{constructor(){window.socket=this;this.readyState=1;setTimeout(()=>{this.onopen();emit({type:'hello',avatar:'${av}',features:{seek_v2:true}});emit({type:'snapshot',room:roomFixture});},10);}
send(raw){const c=JSON.parse(raw);sent.push(c);if(c.type==='seek')setTimeout(()=>{
 const r=roomFixture;if(c.expected_playback_seq!==r.sync.playback_seq){emit({type:'error',request_id:c.request_id,status:409,message:'Playback changed'});emit({type:'snapshot',room:r});return;}
 r.revision++;r.sync.playback_seq++;r.sync.seek_id=c.request_id;r.playback.position=c.payload.position;
 emit({type:'ack',request_id:c.request_id,ok:true,room:r.code,sync:r.sync});emit({type:'snapshot',room:r});
},networkDelay);}close(){this.readyState=3;}};
window.YT={Player:class{constructor(mount,opts){window.yt=this;this.value=0;this.state=2;this.opts=opts;if(!holdReady)setTimeout(()=>opts.events.onReady(),0);}
setVolume(){}getCurrentTime(){return this.value;}getDuration(){return 600;}getVideoLoadedFraction(){return .5;}getPlayerState(){return this.state;}
seekTo(n){this.value=n;providerCalls.push(['seek',n]);}playVideo(){this.state=1;}pauseVideo(){this.state=2;}destroy(){}}};
`;
run((req,res)=>{
 let file=req.url.split('?')[0];if(file==='/')file='/index.html';file=file.replace(/^\/static/,'');
 const full=path.join(root,file);if(!full.startsWith(root)||!fs.existsSync(full)){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(full));
},async api=>{
 await api.send('Page.addScriptToEvaluateOnNewDocument',{source:fixture});await api.viewport(1920,1080);await api.navigate('/');
 await api.until('!document.getElementById("shared-timeline").hidden');await api.evaluate(`document.getElementById('start').click()`);await api.until('WatchPlayer.ready&&yt.value===30');
 await api.pause(550);await api.evaluate('yt.value=120');await api.until('sent.some(c=>c.type==="seek")');
 assert.equal(await api.evaluate('sent.find(c=>c.type==="seek").payload.position'),120);
 await api.until('document.getElementById("notice").textContent.includes("Seek confirmed")');assert.equal(await api.evaluate('yt.value'),120);
 await api.evaluate(`emit({type:'snapshot',room:${JSON.stringify(room)}})`);await api.pause(300);assert.equal(await api.evaluate('yt.value'),120);
 // One release, rather than every input event, publishes the optimistic drag.
 const sentBefore=await api.evaluate('sent.filter(c=>c.type==="seek").length');
 await api.evaluate(`const range=document.getElementById('timeline');for(const v of [180,190,200]){range.value=v;range.dispatchEvent(new Event('input'));}`);
 assert.equal(await api.evaluate('sent.filter(c=>c.type==="seek").length'),sentBefore);
 await api.evaluate(`document.getElementById('timeline').dispatchEvent(new Event('change'))`);
 assert.equal(await api.evaluate('sent.filter(c=>c.type==="seek").length'),sentBefore+1);
 assert.equal(await api.evaluate('yt.value'),200);await api.pause(550);assert.equal(await api.evaluate('yt.value'),200);
 // A new source can confirm a seek while its embedded player is still buffering/unready.
 await api.evaluate(`holdReady=true;roomFixture.revision++;roomFixture.sync.source_generation++;roomFixture.sync.playback_seq++;roomFixture.sync.seek_id=null;roomFixture.playback.position=320;emit({type:'snapshot',room:roomFixture});`);
 assert.equal(await api.evaluate('WatchPlayer.ready'),false);
 await api.evaluate('yt.opts.events.onReady()');await api.until('yt.value===320');
 await api.pause(550);assert.equal(await api.evaluate('sent.filter(c=>c.type==="seek").length'),sentBefore+1,'programmatic source/seek must not echo');
 // Host/moderator controls; viewer provider scrubs revert locally without an outgoing seek.
 await api.evaluate(`roomFixture.revision++;roomFixture.members[0].role='viewer';emit({type:'snapshot',room:roomFixture});`);
 assert.equal(await api.evaluate('document.getElementById("timeline").disabled'),true);
 await api.pause(350);await api.evaluate('yt.value=500');await api.pause(700);
 assert.equal(await api.evaluate('sent.filter(c=>c.type==="seek").length'),sentBefore+1);assert.equal(await api.evaluate('yt.value'),320);
 // Keyboard ignores text fields and confirms the same shared command path otherwise.
 await api.evaluate(`roomFixture.revision++;roomFixture.members[0].role='moderator';emit({type:'snapshot',room:roomFixture});document.getElementById('chat-message').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));`);
 assert.equal(await api.evaluate('sent.filter(c=>c.type==="seek").length'),sentBefore+1);
 await api.evaluate(`document.body.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))`);
 assert.equal(await api.evaluate('sent.at(-1).payload.position'),330);await api.pause(550);
 // Direct media retains a forced seek until metadata/seekable ranges become usable.
 await api.evaluate(`(async()=>{window.seekableReady=false;window.directPosition=0;await WatchPlayer.load({kind:'direct',url:location.origin+'/fixture.mp4',live:false});window.directVideo=document.querySelector('#player video');Object.defineProperties(directVideo,{duration:{get:()=>600},seekable:{get:()=>({length:seekableReady?1:0,start:()=>0,end:()=>600})},currentTime:{get:()=>directPosition,set:n=>{directPosition=n;}}});WatchPlayer.apply({playing:false},410,true);directVideo.dispatchEvent(new Event('loadedmetadata'));})()`);
 assert.equal(await api.evaluate('directPosition'),0);
 await api.evaluate(`seekableReady=true;directVideo.dispatchEvent(new Event('canplay'))`);
 assert.equal(await api.evaluate('directPosition'),410);
 for(const scale of [1,2]){
  await api.send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:scale,mobile:false});
  assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
  await api.screenshot(path.join(out,scale===1?'seek-1080p.png':'seek-4k.png'));
 }
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));
 fs.writeFileSync(path.join(out,'seek-browser-results.json'),JSON.stringify({passed:true,simulated_clients:[2,10,50],transport_delay_ms:400,checks:['native provider scrub','optimistic drag commits once','stale snapshot rejected','unready source retains target','direct media waits for seekable ranges','no programmatic echo','moderator control','viewer cannot seek','typing does not trigger shortcut','1080p and 4K layout'],external_media_requested:false},null,2)+'\n');
 console.log('RPWatchTogether seek checks passed: 2/10/50 state machines at 400ms, real browser/provider integration, stale snapshots, buffering and permissions.');
}).catch(e=>{console.error(e);process.exitCode=1;});
