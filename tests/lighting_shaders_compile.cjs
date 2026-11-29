/* Compiles the deferred AO and shadow helpers in a headless WebGL2 context, with
   small stand-ins for the functions the viewer links beside them. Catches
   syntax and type errors before a viewer build. */
'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const {spawn} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const dir = path.join(root, 'source/indra/newview/app_settings/shaders/class1/deferred');
const strip = (text) => text.replace(/\/\*\[EXTRA_CODE_HERE\]\*\//g, '');
const units = {
  ao: strip(fs.readFileSync(path.join(dir, 'aoUtil.glsl'), 'utf8')) +
    '\nout vec4 fragColor;\nvoid main(){vec2 uv=gl_FragCoord.xy/vec2(256.0);vec4 p=getPositionAo(uv);fragColor=vec4(calcAmbientOcclusion(p,vec3(0.0,0.0,1.0),uv));}\n',
  shadow: '#define SUN_SHADOW\n#define SPOT_SHADOW\n' + strip(fs.readFileSync(path.join(dir, 'shadowUtil.glsl'), 'utf8')) +
    '\nvec4 getPosition(vec2 p){return vec4(p,-2.0,1.0);}\nout vec4 fragColor;\nvoid main(){vec2 uv=gl_FragCoord.xy/vec2(256.0);vec3 pos=vec3(uv,-2.0);' +
    'fragColor=vec4(sampleDirectionalShadow(pos,vec3(0.0,0.0,1.0),uv));}\n',
  holo: strip(fs.readFileSync(path.join(root, 'source/indra/newview/app_settings/shaders/class1/interface/aeloHoloF.glsl'), 'utf8')),
};
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'aelo-lighting-'));
const chrome = process.env.CHROME_BIN || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
let child, socket;
(async () => {
  try {
    child = spawn(chrome, ['--headless=new', '--no-first-run', '--enable-unsafe-swiftshader', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {windowsHide: true, stdio: ['ignore', 'ignore', 'pipe']});
    const url = await new Promise((resolve, reject) => { let log = ''; const t = setTimeout(() => reject(Error('Chrome startup timed out')), 20000); child.stderr.on('data', d => { log += d; const m = log.match(/DevTools listening on (ws:\/\/[^\s]+)/); if (m) { clearTimeout(t); resolve(m[1]); } }); });
    socket = new WebSocket(url); await new Promise((r, j) => { socket.onopen = r; socket.onerror = j; });
    let next = 0; const pending = new Map();
    socket.onmessage = e => { const r = JSON.parse(e.data); if (r.id) { const w = pending.get(r.id); pending.delete(r.id); r.error ? w.reject(Error(JSON.stringify(r.error))) : w.resolve(r.result); } };
    const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { const id = ++next; pending.set(id, {resolve, reject}); socket.send(JSON.stringify({id, method, params, ...(sessionId ? {sessionId} : {})})); });
    const {targetId} = await send('Target.createTarget', {url: 'about:blank'}), {sessionId} = await send('Target.attachToTarget', {targetId, flatten: true});
    const compile = (sources) => {
      const gl = document.createElement('canvas').getContext('webgl2');
      const out = {};
      for (const [name, body] of Object.entries(sources)) {
        const s = gl.createShader(gl.FRAGMENT_SHADER);
        gl.shaderSource(s, '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n' + body);
        gl.compileShader(s);
        out[name] = gl.getShaderParameter(s, gl.COMPILE_STATUS) ? 'ok' : gl.getShaderInfoLog(s);
      }
      return out;
    };
    const result = await send('Runtime.evaluate', {returnByValue: true, expression: '(' + compile.toString() + ')(' + JSON.stringify(units) + ')'}, sessionId);
    const value = result.result.value;
    console.log(JSON.stringify(value, null, 1));
    if (Object.values(value).some(v => v !== 'ok')) process.exitCode = 1;
  } finally {
    socket?.close(); if (child && !child.killed) child.kill();
    setTimeout(() => { try { fs.rmSync(profile, {recursive: true, force: true}); } catch {} }, 500);
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
