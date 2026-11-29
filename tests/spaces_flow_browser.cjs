/* Geometry checks of an explicitly labeled source-XUI fixture; no viewer launch. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),out=path.join(root,'build-work/spaces-flow/layout');
const report={kind:'source-XUI geometry only',nativeViewer:false,cases:[],screenshots:[]};
require('./browser_fixture_083.cjs').run((req,res)=>{
 if(req.url!=='/fixture'){res.writeHead(404);res.end();return;}
 res.setHeader('Content-Type','text/html; charset=utf-8');res.end(fs.readFileSync(path.join(out,'fixture.html')));
},async({viewport,navigate,evaluate,until,screenshot,errors})=>{
 await navigate('/fixture');await until('window.ready===true');
 for(const width of [1920,2560,3840])for(const scale of [.6,.8,1,1.25,1.5])for(const theme of ['light','dark']){
  await viewport(width,width*9/16);
  for(const mode of ['overview','flow']){
   await evaluate(`window.draw(${JSON.stringify(mode)},${JSON.stringify(theme)},${scale})`);
   const check=await evaluate(`(()=>{
    const r=document.querySelector('#root').getBoundingClientRect(),bad=[],boxes=[];
    const elements=document.querySelectorAll(${JSON.stringify(mode==='overview'?'#root>button,#root>input,#root>select,.card':'.flow,.scroll')});
    for(const el of elements){let b=el.getBoundingClientRect();if(b.left<r.left-.5||b.top<r.top-.5||b.right>r.right+.5||b.bottom>r.bottom+.5)bad.push(el.textContent||el.className);boxes.push({left:b.left,top:b.top,width:b.width,height:b.height});}
    return {bad,boxes,scroll:document.querySelector('.scroll')?.scrollHeight||0};
   })()`);
   assert.equal(check.bad.length,0,JSON.stringify({width,scale,theme,mode,bad:check.bad}));
   if(mode==='flow'){
    await evaluate(`document.querySelector('.scroll').scrollTop=9999`);
    assert(await evaluate(`(()=>{let e=document.querySelector('[data-name=path_status]').getBoundingClientRect(),s=document.querySelector('.scroll').getBoundingClientRect();return e.bottom<=s.bottom+1&&e.top>=s.top})()`),'Path controls must remain reachable by scrolling');
   }
   report.cases.push({width,scale,theme,mode,...check});
   if(width===1920&&((scale===1&&theme==='dark')||(scale===1.5&&theme==='light'))){
    if(mode==='flow')await evaluate(`document.querySelector('.scroll').scrollTop=0`);
    const name=`${mode}-${theme}-${scale}.png`;await screenshot(path.join(out,name));report.screenshots.push(name);
   }
  }
 }
 assert.equal(errors.length,0,JSON.stringify(errors));
 fs.writeFileSync(path.join(out,'browser-report.json'),JSON.stringify(report,null,2)+'\n');
 console.log(`Passed ${report.cases.length} source-XUI geometry cases; ${report.screenshots.length} screenshots. Native rendering/performance remains unmeasured.`);
}).catch(error=>{console.error(error);process.exitCode=1;});
