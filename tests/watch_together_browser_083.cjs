'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'../Watch-Together/static');
const av='11111111-1111-4111-8111-111111111111';
const fixture=`
window.sent=[];window.providerCalls=[];window.socket=null;
window.fetch=async(url,options)=>({ok:true,json:async()=>url==='/v1/activity-requests'
 ? {requests:[],approvals:window.approvals||[]}
 : {avatar:'${av}',expires:Date.now()/1000+7200}});
window.FakeSocket=class{constructor(){window.socket=this;this.readyState=1;setTimeout(()=>{this.onopen();this.onmessage({data:JSON.stringify({type:'hello',avatar:'${av}'})});},10);}send(raw){const data=JSON.parse(raw);window.sent.push(data);}close(){this.readyState=3;}};window.WebSocket=FakeSocket;
window.roomFixture={code:'AABBCCDDEE',name:'Weekend cinema',revision:1,host:'${av}',locked:false,expires:Date.now()/1000+7200,source:{kind:'youtube',id:'M7lc1UVf-VE',url:'https://www.youtube.com/watch?v=M7lc1UVf-VE',live:false},playback:{position:0,anchor:Date.now()/1000,playing:false},members:[{avatar:'${av}',role:'host',muted:false}],online:['${av}'],queue:[],chat:[]};
window.emit=v=>socket.onmessage({data:JSON.stringify(v)});
window.YT={Player:class{constructor(mount,opts){providerCalls.push(['youtube',opts]);this.opts=opts;this.state=2;setTimeout(()=>opts.events.onReady(),0);}setVolume(n){providerCalls.push(['volume',n]);}getCurrentTime(){return 3;}getPlayerState(){return this.state;}seekTo(n){providerCalls.push(['seek',n]);}playVideo(){this.state=1;providerCalls.push(['play']);}pauseVideo(){this.state=2;}destroy(){}}};
window.Twitch={Player:class{static READY='ready';static PLAYBACK_BLOCKED='blocked';static OFFLINE='offline';constructor(id,opts){providerCalls.push(['twitch',opts]);}addEventListener(event,cb){if(event==='ready')setTimeout(cb,0);}setVolume(n){}getCurrentTime(){return 2;}isPaused(){return true;}play(){providerCalls.push(['twitchPlay']);}seek(n){providerCalls.push(['twitchSeek',n]);}}};
`;
run((req,res)=>{
 let file=req.url.split('?')[0];if(file==='/')file='/index.html';file=file.replace(/^\/static/,'');
 const full=path.join(root,file);if(!full.startsWith(root)||!fs.existsSync(full)){res.writeHead(404).end();return;}
 const data=fs.readFileSync(full);
 res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html');res.end(data);
},async api=>{
 // Intercept only loopback fixture code; never touch a real shop or provider.
 await api.send('Page.addScriptToEvaluateOnNewDocument',{source:fixture});
 await api.viewport(1200,920);await api.navigate('/#handoff='+('x'.repeat(43)));await api.until('window.socket&&window.socket.onmessage');
 assert.equal(await api.evaluate('location.hash'),'');
 await api.evaluate(`document.getElementById('room-name').value='Weekend cinema';document.getElementById('create').requestSubmit();`);
 assert.equal(await api.evaluate('sent.at(-1).type'),'create');
 await api.evaluate(`emit({type:'ack',request_id:sent.at(-1).request_id,room:roomFixture.code,ok:true});emit({type:'snapshot',room:roomFixture});`);
 await api.until('!document.getElementById("room").hidden');
 await api.evaluate('window.activityReports=[];RPWatchNames.activity=value=>activityReports.push(value);');
 await api.evaluate(`document.getElementById('start').click()`);await api.until('WatchPlayer.ready');
 await api.until('activityReports.at(-1)===true');
 assert.equal(await api.evaluate('providerCalls[0][0]'),'youtube');
 await api.evaluate(`WatchPlayer.apply({playing:true},20,true)`);
 assert.ok(await api.evaluate('providerCalls.some(c=>c[0]==="seek"&&c[1]===20)'));
 await api.evaluate(`document.getElementById('play').click()`);assert.equal(await api.evaluate('sent.at(-1).type'),'play');
 await api.evaluate(`emit({type:'error',request_id:sent.at(-1).request_id,status:409,message:'Room changed'});`);
 assert.match(await api.evaluate('document.getElementById("notice").textContent'),/latest room state/);
 await api.evaluate(`roomFixture.chat=[{avatar:roomFixture.host,text:'<img src=x onerror=alert(1)>'}];emit({type:'snapshot',room:roomFixture});document.querySelector('[data-tab="chat"]').click();`);
 assert.equal(await api.evaluate('document.querySelectorAll("#chat-list img").length'),0);
 const uuidPattern=/\b[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\b/i;
 await api.evaluate(`roomFixture.chat[0].text=roomFixture.host;emit({type:'snapshot',room:roomFixture});`);
 assert.match(await api.evaluate('document.getElementById("chat-list").innerText'),/Unknown resident/);
 await api.evaluate(`RPWatchNative.initialize({nonce:'${av}',activity:true,nativeNames:false,mode:'Floating'});`);
 assert.match(await api.evaluate('document.getElementById("chat-list").innerText'),/Loading…/);
 await api.evaluate(`emit({type:'room.event',room:roomFixture.code,action:'mute',avatar:roomFixture.host,target:'22222222-2222-4222-8222-222222222222'});emit({type:'room.event',room:roomFixture.code,action:'typing',avatar:'22222222-2222-4222-8222-222222222222'});`);
 assert.match(await api.evaluate('document.getElementById("chat-list").innerText'),/changed chat access/);
 assert.match(await api.evaluate('document.getElementById("chat-typing").innerText'),/is typing/);
 assert.doesNotMatch(await api.evaluate('document.body.innerText'),uuidPattern);
 for(const [width,height] of [[1920,1080],[3840,2160]]){
  await api.viewport(width,height);
  assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 }
 await api.viewport(1200,920);
 await api.screenshot(path.resolve(__dirname,'../build-work/watch-task/watch-desktop.png'));
 await api.evaluate(`roomFixture.members[0].role='viewer';emit({type:'snapshot',room:roomFixture});`);
 assert.equal(await api.evaluate('document.getElementById("play").disabled'),true);
 await api.viewport(560,660);await api.evaluate(`document.getElementById('compact').click()`);
 assert.equal(await api.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 await api.screenshot(path.resolve(__dirname,'../build-work/watch-task/watch-mini.png'));
 await api.evaluate(`WatchPlayer.load({kind:'twitch',id:'twitch',live:true,url:'https://www.twitch.tv/twitch'})`);await api.until('WatchPlayer.ready');
 await api.evaluate(`WatchPlayer.apply({playing:true},100,true)`);
 assert.equal(await api.evaluate('providerCalls.filter(c=>c[0]==="twitchSeek").length'),0);
 assert.equal(await api.evaluate('providerCalls.find(c=>c[0]==="twitch")[1].parent[0]'), '127.0.0.1');
 await api.evaluate(`document.getElementById('leave').click();emit({type:'ack',request_id:sent.at(-1).request_id,ok:true,room:roomFixture.code,name:roomFixture.name,grace_until:Date.now()/1000+600});`);
 assert.equal(await api.evaluate('activityReports.at(-1)'),false);
 assert.equal(await api.evaluate('document.getElementById("host-grace").hidden'),false);
 await api.evaluate(`document.getElementById('create').requestSubmit();document.getElementById('create').requestSubmit();emit({type:'ack',request_id:sent.at(-1).request_id,ok:true,existing:true,room:roomFixture.code,name:roomFixture.name,grace_until:Date.now()/1000+600});`);
 assert.equal(await api.evaluate('sent.filter(x=>x.type==="create").length'),2);
 assert.equal(await api.evaluate('document.activeElement.id'),'rejoin-room');
 await api.evaluate(`window.approvals=[{id:'a'.repeat(32),host:'${av}'}];emit({type:'hello',avatar:'${av}',features:{activity_requests:true}});`);
 await api.until('!document.getElementById("activity-inbox").hidden');
 await api.evaluate('document.querySelector("#activity-inbox button").click()');
 assert.deepEqual(await api.evaluate('({type:sent.at(-1).type,payload:sent.at(-1).payload,room:sent.at(-1).room})'),
  {type:'join.activity',payload:{id:'a'.repeat(32)}});
 assert.equal(api.errors.length,0,JSON.stringify(api.errors));
 console.log('Watch Together desktop/compact UI, room controls, conflict recovery, XSS text and official provider adapter checks passed. No external media requested.');
}).catch(e=>{console.error(e);process.exitCode=1;});
