/* Compile and draw the Materialize shader pair in an isolated WebGL 2 fixture. */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { run } = require('./browser_fixture_083.cjs');

const root = path.resolve(__dirname, '../source/indra/newview/app_settings/shaders/class1/interface');
const sources = ['materializeV.glsl', 'materializeF.glsl'].map((name) => fs.readFileSync(path.join(root, name), 'utf8'));

function exercise([vertex, fragment], width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const gl = canvas.getContext('webgl2', { depth: true, antialias: false });
    if (!gl) throw Error('WebGL 2 is unavailable');
    function compile(type, source) {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, '#version 300 es\nprecision highp float;\nprecision highp int;\n' + source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
        return shader;
    }
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, vertex));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragment));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const location = (name) => gl.getUniformLocation(program, name);
    gl.uniformMatrix4fv(location('modelview_projection_matrix'), false, [
        1, 0, 0, 0, 0, .42, -.18, 0, 0, .85, 0, 0, 0, -.74, 0, 1,
    ]);
    gl.uniform3f(location('materialize_right'), 1, 0, 0);
    gl.uniform3f(location('materialize_accent'), .16, .68, .95);
    gl.uniform3f(location('materialize_highlight'), .8, .95, 1);
    gl.uniform4f(location('materialize_motion'), 0, 0, .075, 0);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.clearColor(0, 0, 0, 0);

    function render(progress, silhouette, reveal, depth = 1) {
        gl.clearDepth(depth);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.uniform4fv(location('materialize_origin'), [0, 0, 0, 1.8]);
        gl.uniform4fv(location('materialize_state'), [progress, 1, silhouette, reveal]);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, 12, 1);
        const data = new Uint8Array(4);
        const alpha = (x, y) => {
            gl.readPixels(Math.floor(x * width / 256), Math.floor(y * height / 256),
                1, 1, gl.RGBA, gl.UNSIGNED_BYTE, data);
            return data[3];
        };
        return { leg: alpha(147, 70), head: alpha(128, 206), ring: alpha(174, 33) };
    }
    const output = {
        presence: render(0, 1, -1), progress: render(.56, 1, -1), filled: render(.94, 1, -1),
        reveal: render(1, 1, .65), minimal: render(.56, 0, -1), occluded: render(.56, 1, -1, .1),
    };
    gl.clearDepth(1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const crowdOrigins = [], crowdControls = [];
    for (let i = 0; i < 40; i++) {
        crowdOrigins.push(-1 + (i % 8) * .26, Math.floor(i / 8) * .7, 0, .9);
        crowdControls.push(.56, 1, i < 6 ? 1 : 0, -1);
    }
    gl.uniform4fv(location('materialize_origin'), crowdOrigins);
    gl.uniform4fv(location('materialize_state'), crowdControls);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, 12, 40);
    output.error = gl.getError();
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return output;
}

run((_, response) => response.writeHead(200, { 'content-type': 'text/html' }).end('<!doctype html><title>Materialize shader fixture</title>'),
    async (browser) => {
        await browser.navigate('/');
        await browser.until('document.title === "Materialize shader fixture"');
        for (const [width, height] of [[1920, 1080], [2560, 1440], [3840, 2160]]) {
            const output = await browser.evaluate('(' + exercise + ')(' + JSON.stringify(sources) + ',' + width + ',' + height + ')');
            const detail = width + '×' + height + ' ' + JSON.stringify(output);
            assert.equal(output.error, 0, detail);
            assert.ok(output.presence.head > 0 && output.presence.leg > 0, detail);
            assert.ok(output.progress.leg > output.presence.leg + 35 &&
                Math.abs(output.progress.head - output.presence.head) < 10, detail);
            assert.ok(output.filled.head > output.progress.head + 35 && output.reveal.head < output.filled.head, detail);
            assert.ok(output.minimal.head === 0 && output.minimal.leg === 0 && output.minimal.ring > 0, detail);
            assert.deepEqual(output.occluded, { leg: 0, head: 0, ring: 0 }, detail);
        }
        assert.equal(browser.errors.length, 0);
        console.log('Materialize shaders passed presence, milestone fill, reveal, Minimal, depth, and 40-instance checks at 1080p, 1440p, and 4K.');
    }).catch((error) => {
        console.error(error);
        process.exitCode = 1;
    });
