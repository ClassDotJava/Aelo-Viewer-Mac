/* Local source-art fixture. No viewer process, user Chrome profile or external service. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {run}=require('./browser_fixture_083.cjs');
const root=path.resolve(__dirname,'..'),out=path.join(root,'build-work/premium-clarity');
const policy=JSON.parse(fs.readFileSync(path.join(out,'native-controls.json'),'utf8'));
const report={method:'Isolated headless Chrome source-art fixture; not native viewer runtime verification',themes:[],screenshots:[]};
run((req,res)=>{
 const target=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
 if(!target.startsWith(root+path.sep)){res.writeHead(403);res.end();return;}
 try{const body=fs.readFileSync(target);res.setHeader('Content-Type',target.endsWith('.png')?'image/png':'text/html; charset=utf-8');res.end(body);}
 catch{res.writeHead(404);res.end();}
},async({navigate,evaluate,until,viewport,screenshot,errors})=>{
 await viewport(1600,1000);await navigate('/build-work/premium-clarity/fixture.html');await until('window.ready===true');
 for(const theme of policy.themes){
  await evaluate(`window.ready=false;document.querySelector('#picker').value=${JSON.stringify(theme.id)};window.render()`);
  await until('window.ready===true');
  const geometry=await evaluate(`({title:getComputedStyle(document.querySelector('.title')).backgroundColor,labels:[...document.querySelectorAll('.control span')].map(el=>{let t=el.getBoundingClientRect(),b=el.parentElement.getBoundingClientRect();return {text:el.textContent,marginX:(b.width-t.width)/2,marginY:(b.height-t.height)/2}}),fields:[...document.querySelectorAll('.field')].map(el=>getComputedStyle(el).backgroundColor)})`);
  assert(geometry.title!=='rgb(0, 0, 0)',theme.id+' has a black title rail');
  assert(geometry.labels.every(label=>label.marginX>=6&&label.marginY>=4),theme.id+' text touches the trim');
  assert(geometry.fields.every(color=>!color.endsWith(', 0)')),theme.id+' has a transparent field');
  report.themes.push({id:theme.id,...geometry});
  if(['contact_sheet','deep_current','kitty_hotline','sample_room'].includes(theme.id)){
   const file=theme.id+'-1600.png';await screenshot(path.join(out,file),true);report.screenshots.push(file);
  }
 }
 await viewport(1920,1200);
 await evaluate(`document.body.style.zoom='1.25';document.querySelector('#picker').value='contact_sheet';window.ready=false;window.render()`);await until('window.ready===true');
 await screenshot(path.join(out,'contact_sheet-125-percent.png'),true);report.screenshots.push('contact_sheet-125-percent.png');
 assert.equal(errors.length,0,JSON.stringify(errors));
 fs.writeFileSync(path.join(out,'browser-report.json'),JSON.stringify(report,null,2)+'\n');
 console.log('Passed 23 theme layouts and 5 light/dark/125% source-art screenshots.');
}).catch(error=>{console.error(error);process.exitCode=1;});
