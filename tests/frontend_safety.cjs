// Offline JavaScript safety regression checks. No browser or network calls.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = new Map();
const element = key => {if (!elements.has(key)) elements.set(key,{addEventListener(){},innerHTML:'',textContent:'',hidden:true}); return elements.get(key);};
const context = vm.createContext({URL,console,setTimeout,clearTimeout,
  document:{querySelector:element,addEventListener(){}},window:{addEventListener(){}},
  location:{hash:'#feedback'},localStorage:{getItem(){return null;},setItem(){},removeItem(){}},
  fetch:async()=>{throw new Error('Offline safety test: no network');}});
vm.runInContext(fs.readFileSync('static/app.js','utf8'),context);
const run = js => vm.runInContext(js,context);
assert.equal(run("safeUrl('javascript:alert(1)')"),'');
assert.equal(run("safeUrl('data:text/html,bad')"),'');
assert.equal(run("safeUrl('https://user:password@example.com')"),'');
assert.equal(run("inline('<img src=x onerror=alert(1)>')"),'&lt;img src=x onerror=alert(1)&gt;');
assert.ok(!run("inline('[attack](javascript:alert)')").includes('<a'));
assert.ok(run("inline('[source](https://example.com)')").includes('rel="noopener noreferrer"'));
assert.ok(!run("markdown('# <script>alert(1)</script>')").includes('<script>'));
assert.ok(!run("markdown('- <svg onload=alert(1)>')").includes('<svg'));
run("session={feedback:[{id:'EX-1800'},{id:'EX-6949'}]}");
assert.ok(run("inline('[EX-1800, EX-6949]')").includes('href="#evidence/EX-1800"'));
assert.ok(run("inline('[EX-1800, EX-6949]')").includes('href="#evidence/EX-6949"'));
assert.equal(run("inline('[R4]')"),'[R4]');
assert.equal(run("inline('[EX-1800, <script>]')"),'[EX-1800, &lt;script&gt;]');
console.log('12 frontend URL/HTML safety and grouped-evidence assertions passed.');
