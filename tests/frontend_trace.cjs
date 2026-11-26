// Offline safety checks for the Traceability screen. No browser, no network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = new Map();
const element = key => {if (!elements.has(key)) elements.set(key,{addEventListener(){},innerHTML:'',textContent:'',hidden:true}); return elements.get(key);};
const context = vm.createContext({URL,console,setTimeout,clearTimeout,encodeURIComponent,
  document:{querySelector:element,addEventListener(){},getElementById(){return null;}},window:{addEventListener(){}},
  location:{hash:'#traceability'},localStorage:{getItem(){return null;},setItem(){},removeItem(){}},
  fetch:async()=>{throw new Error('Offline test: no network');}});
vm.runInContext(fs.readFileSync('static/app.js','utf8'),context);
vm.runInContext(fs.readFileSync('static/trace.js','utf8'),context);
const run = js => vm.runInContext(js,context);
const bad = '<img src=x onerror=alert(1)>';
// helper escaping
assert.ok(!run(`flagList([{severity:'error',code:'${bad}',message:'<script>x</script>'}])`).includes('<img'));
assert.ok(!run(`flagList([{severity:'error',code:'c',message:'<script>x</script>'}])`).includes('<script>'));
assert.ok(!run(`evidenceLinks([{id:'${bad}',known:true},{id:'<b>',known:false}])`).includes('<img'));
assert.ok(run(`evidenceLinks([{id:'EX-1',known:true}])`).includes('href="#evidence/EX-1"'));
assert.ok(run(`evidenceLinks([{id:'F9',known:false}])`).includes('F9?'));
assert.ok(!run(`ledgerCard({open_questions:['${bad}'],warnings:[{message:'<script>'}],duplicate_candidates:[{ids:['<a>','b'],reason:'<svg onload=1>'}],conflict_candidates:[]})`).match(/<(img|script|svg|a>)/));
const cmp = `{from:{id:1,origin:'${bad}'},to:{id:2,origin:'manual'},added:['<x>'],removed:[],changed:[{id:'R1<',text_changed:true,evidence_added:['<e>'],evidence_removed:[],acceptance_added:[],acceptance_removed:[],new_flags:['<f>']}],unchanged:[],possible_renumbering:[{from:'<a>',to:'R2'}]}`;
assert.ok(!run(`compareCard(${cmp})`).match(/<(img|x|e|f|a)>/));
assert.ok(run('compareCard(null)').includes('At least two saved versions'));
assert.ok(run('compareCard({available:false})').includes('At least two saved versions'));
// full screen with hostile data, preloaded so no network is needed
run(`session={id:'s1',prd_markdown:'## Requirements\\n- R1: x',feedback:[],review:{}}`);
run(`traceKey=JSON.stringify([session.id, session.prd_markdown, session.analysis_revision, session.corrections]); traceLoading=false; traceLedger=null; traceCompare=null;
 traceData={summary:{requirements:1,with_valid_evidence_id:0,labelled_proposal_assumption_or_constraint_only:0,without_provenance:1,without_linked_acceptance:1,notice:'${bad}'},
 requirements:[{id:'R1',text:'${bad}',provenance:'none',provenance_labels:['<b>'],evidence:[{id:'${bad}',known:false}],acceptance:[{id:'AC1<',given_when_then:false}],flags:[{severity:'error',code:'no_provenance',message:'${bad}'}]}],
 assumptions:[],open_questions:[],evidence_not_cited_by_any_requirement:['<i>'],}`);
const out = run('traceScreen()');
assert.ok(!/<img|<script|<b>|<i>/.test(out.replace(/<\/?(b|i)>/g,m=>m).replace(/<strong>|<\/strong>|<small>|<\/small>/g,'')), 'unescaped markup leaked');
assert.ok(out.includes('0 of 1') && out.includes('traceability.csv') && out.includes('&lt;img'));
// empty states
run(`session=null`); assert.ok(run('traceScreen()').includes('Start with a feedback sample'));
run(`session={id:'s',prd_markdown:'',feedback:[]}`); assert.ok(run('traceScreen()').includes('Generate a PRD first'));
console.log('Traceability screen assertions passed (hostile strings escaped, empty states, no network).');

const inspected = run("sourceFitView({nli_enabled:true, citations:[{id:'<img>',match:{excerpt:'<script>',start:0,end:8},warnings:['<svg>'],quotations:[{quote:'<i>',tier:'none',start:null}]}],alternative:null})");
assert.ok(inspected.includes('Check with local model') && !/<(img|script|svg|i)>/.test(inspected));
