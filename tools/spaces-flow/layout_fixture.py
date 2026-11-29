"""Native-XUI geometry fixture; does not start or imitate a logged-in viewer."""
from pathlib import Path
import json,xml.etree.ElementTree as ET,html
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build-work/spaces-flow/layout';OUT.mkdir(parents=True,exist_ok=True)
xui=ROOT/'source/indra/newview/skins/default/xui/en'
flow=ET.parse(xui/'floater_aelo_flow.xml').getroot().find('.//panel[@name="flow_content"]')
rows=[]
for child in flow:
    a=child.attrib
    rows.append(dict(tag=child.tag,name=a.get('name',''),left=int(a.get('left',0)),top=int(a.get('top',0)),width=int(a.get('width',0)),height=int(a.get('height',0)),label=a.get('label') or ''.join(child.itertext()).strip(),control=a.get('control_name',''),options=[dict(label=o.get('label',''),value=o.get('value','')) for o in child if o.tag=='combo_box.item']))
settings=ET.parse(ROOT/'source/indra/newview/app_settings/settings.xml').getroot().find('map')
values={}
for k,v in zip(list(settings)[::2],list(settings)[1::2]):
    fields=dict(zip([n.text for n in list(v)[::2]],list(v)[1::2]))
    if k.text.startswith(('RPSpaces','RPFlow')):values[k.text]=fields['Value'].text
payload=json.dumps(dict(flow=rows,settings=values))
page=r'''<!doctype html><meta charset="utf-8"><title>Spaces / Flow native layout fixture</title>
<style>*{box-sizing:border-box}body{margin:0;font:13px system-ui;background:#535b64;overflow:hidden}#root{position:absolute;transform-origin:top left;color:var(--ink);background:var(--surface)}body[data-theme=dark]{--surface:#202833;--control:#2c3744;--ink:#eff3f8;--muted:#bdc9d7;--line:#5c6c80;--accent:#82bcff}body[data-theme=light]{--surface:#f1f5fa;--control:#fff;--ink:#172638;--muted:#4d6078;--line:#a9b6c8;--accent:#2862bc}button,input,select{font:inherit;color:var(--ink);background:var(--control);border:1px solid var(--line);border-radius:5px;white-space:nowrap}button{padding:0 8px}h1{font-size:24px;margin:0}p{margin:0;white-space:pre-line}.card{position:absolute;background:var(--control);border:1px solid var(--line);border-radius:10px}.card h3{margin:12px 14px 4px;font-size:14px}.hint{color:var(--muted);padding:0 14px}.preview{position:absolute;left:12px;right:12px;top:78px;bottom:42px;background:var(--surface);display:grid;place-items:center;color:var(--muted)}.actions{display:flex;gap:4px;position:absolute;bottom:8px;left:8px;right:8px;height:26px}.caption{position:absolute;bottom:10px;left:24px;color:var(--muted)}.flow{position:absolute;width:660px;background:var(--surface);border:1px solid var(--line);border-radius:10px}.scroll{position:absolute;left:0;right:0;top:28px;bottom:8px;overflow:auto}.content{height:1112px;position:relative}.widget{position:absolute;margin:0}.widget.text{white-space:pre-line;color:var(--ink)}.checkbox{display:flex;align-items:center;gap:8px}.checkbox input{margin:0}.fixture-label{position:absolute;right:20px;bottom:10px;font-size:12px;color:var(--muted)}
</style><body data-theme="dark"><div id="root"></div><script>
const native=__PAYLOAD__,root=document.querySelector('#root');
function el(tag,text,box,parent=root){let x=document.createElement(tag);if(text)x.textContent=text;if(box)Object.assign(x.style,{position:'absolute',left:box[0]+'px',top:box[1]+'px',width:box[2]+'px',height:box[3]+'px'});parent.append(x);return x;}
window.draw=(mode,theme,scale)=>{document.body.dataset.theme=theme;let w=innerWidth/scale,h=innerHeight/scale;root.style.cssText=`width:${w}px;height:${h}px;transform:scale(${scale})`;root.replaceChildren();
if(mode==='overview'){
 let narrow=w<1040,top=narrow?204:160,area={l:24,t:top,w:w-48,h:h-top-148};
 el('h1','Every window, within reach',[24,36,narrow?w-204:600,30]);el('button','Return to space',[w-148,38,124,30]);el('p','Shopping · Mode unchanged · Theme inherited',[24,78,w-48,26]);let find=el('input','',narrow?[24,112,w-48,30]:[650,38,w-810,30]);find.placeholder='Find a window…';
 for(let i=0;i<Math.min(4,Math.floor((w-272)/136));i++)el('button',['Social','Shopping','Creating','Play'][i],[24+i*136,narrow?154:110,128,30]);let spaces=el('select','',[w-232,narrow?154:110,208,30]);el('option','All spaces',null,spaces);
 let columns=Math.min(5,Math.max(1,Math.floor((area.w+16)/296))),rows=Math.max(1,Math.floor((area.h+16)/218)),count=Math.min(12,columns*rows);rows=Math.min(rows,Math.ceil(count/columns));let cw=(area.w-(columns-1)*16)/columns,ch=Math.min(240,(area.h-(rows-1)*16)/rows);
 for(let i=0;i<count;i++){let c=el('section','',[area.l+(i%columns)*(cw+16),area.t+Math.floor(i/columns)*(ch+16),cw,ch]);c.className='card';let title=document.createElement('h3');title.textContent=['Inventory','Conversations','Preferences','Creator Workspace'][i%4];c.append(title);let hint=document.createElement('div');hint.className='hint';hint.textContent='Layout fixture · no private contents';c.append(hint);let preview=document.createElement('div');preview.className='preview';preview.textContent='Cached preview placeholder';c.append(preview);let actions=document.createElement('div');actions.className='actions';for(let label of ['Pin','Minimize','Add / move','×'])el('button',label,null,actions);c.append(actions);}
 let x=24,y=h-116;for(let [label,width] of [['Previous',80],['Next',80],['Save arrangement',150],['New space',112],['Edit space',112],['Duplicate',92],['Delete',80],['Export',92],['Import',92],['Shortcuts…',100]]){if(x+width>w-24){x=24;y+=32;}el('button',label,[x,y,width,28]);x+=width+8;}
 el('p','Native-XUI layout fixture · native contents, animation and performance are not simulated.',[24,h-50,w-48,34]);
}else{
 let height=Math.min(680,h-48),flow=el('section','',[(w-660)/2,(h-height)/2,660,height]);flow.className='flow';let scroll=el('div','',null,flow);scroll.className='scroll';let content=el('div','',null,scroll);content.className='content';
 for(let r of native.flow){let text=r.label;if(r.name==='status')text='Off\nNo native frame samples yet.';if(r.name==='path_status')text='No camera path has been started.';let e;
 if(r.tag==='check_box'){e=el('label','',null,content);e.className='widget checkbox';let input=document.createElement('input');input.type='checkbox';input.checked=native.settings[r.control]==='1';e.append(input,document.createTextNode(text));}
 else if(r.tag==='button')e=el('button',text,null,content);
 else if(r.tag==='combo_box'){e=el('select','',null,content);for(let o of r.options){let option=el('option',o.label,null,e);option.value=o.value;}if(native.settings[r.control]!==undefined)e.value=native.settings[r.control];}
 else if(r.tag==='line_editor'){e=el('input','',null,content);e.placeholder=text;}
 else if(r.tag==='spinner'){e=el('label',text+'   '+(native.settings[r.control]||''),null,content);e.style.padding='4px';}
 else if(r.tag==='panel'){e=el('div','',null,content);e.style.background='var(--control)';}
 else e=el('p',text,null,content);
 e.dataset.name=r.name;e.classList.add('widget');Object.assign(e.style,{left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px'});
 }
}
window.ready=true;};window.draw('overview','dark',1);
</script>'''
(OUT/'fixture.html').write_text(page.replace('__PAYLOAD__',payload),encoding='utf-8')
print(OUT/'fixture.html')
