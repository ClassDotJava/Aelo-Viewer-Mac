/* Isolated local source-art review, never a viewer/user-browser session. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'..'),out=path.join(root,'build-work/premium-gui-2026-11-27');
const themes=JSON.parse(fs.readFileSync(path.join(root,'design/premium-gui-2026-11-27/artwork.json'),'utf8')).themes;
const report={method:'Actual assets and recorded production C++ paint quads in isolated headless Chrome; not viewer runtime',themes:[],screenshots:[]};
run((req,res)=>{
 const target=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
 if(!target.startsWith(root+path.sep)){res.writeHead(403);res.end();return;}
 try{const body=fs.readFileSync(target);res.setHeader('Content-Type',target.endsWith('.png')?'image/png':target.endsWith('.json')?'application/json':'text/html; charset=utf-8');res.end(body);}
 catch{res.writeHead(404);res.end();}
},async({navigate,evaluate,until,viewport,screenshot,send,errors})=>{
 await viewport(1600,1110);await navigate('/design/premium-gui-2026-11-27/review.html');await until('window.ready===true');
 for(const theme of themes){
  await evaluate(`document.querySelector('#theme').value=${JSON.stringify(theme.id)};window.render()`);
  await until('window.ready===true');
  const audit=await evaluate('window.audit()');
  assert.equal(audit.themes,23);assert.equal(audit.loaded,16);
  assert(audit.topBar>0&&audit.window>0&&audit.dock>0,theme.id+' has missing artwork');
  assert.equal(audit.texturedControls,0,theme.id+' still has button/field artwork');
  const header=await evaluate('[18,102,103].flatMap(role=>[1,1.5].map(dpi=>({role,...window.auditHeader(role,dpi)})))');
  report.themes.push({id:theme.id,...audit,header});
  if(['deep_current','kitty_hotline','sakura_daydream','mecha_pulse','contact_sheet','crimson_court','chromaforge','static_hearts','cozy_breeze','moonveil'].includes(theme.id)){
   const file=theme.id+'-1600.png';await screenshot(path.join(out,file),true);report.screenshots.push(file);
   if(theme.id==='kitty_hotline'||theme.id==='contact_sheet'){
    const box=await evaluate(`(()=>{const r=document.querySelector('canvas').getBoundingClientRect();return {x:r.x,y:r.y,scale:r.width/1600,...window.headerBounds()}})()`);
    const clip={x:box.x+(30+box.left-4)*box.scale,y:box.y+(box.headerY+56-box.top-4)*box.scale,
     width:(box.right-box.left+8)*box.scale,height:(box.top-box.bottom+8)*box.scale,scale:1};
    const image=await send('Page.captureScreenshot',{format:'png',clip});
    const closeup=theme.id+'-header.png';fs.writeFileSync(path.join(out,closeup),Buffer.from(image.data,'base64'));report.screenshots.push(closeup);
   }
  }
 }
 assert.equal(errors.length,0,JSON.stringify(errors));
 assert(report.themes.every(t=>t.header.every(h=>h.wellPixelsOutsideArtwork===0)),JSON.stringify(report.themes.filter(t=>t.header.some(h=>h.wellPixelsOutsideArtwork))));
 fs.writeFileSync(path.join(out,'browser-report.json'),JSON.stringify(report,null,2)+'\n');
 console.log(`Passed all 23 source-art layouts, including dedicated top bars. Saved ${report.screenshots.length} previews.`);
}).catch(error=>{console.error(error);process.exitCode=1;});
