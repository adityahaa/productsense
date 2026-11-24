'use strict';
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const saved=new Map(),code=fs.readFileSync('static/recovery.js','utf8');
function context(){const handlers=[];const c={session:{id:'S'},groupDraft:null,groupDraftKey:'',corrections:'',clarificationDraft:'',toast:()=>{},storage:{get:k=>saved.get(k),set:(k,v)=>saved.set(k,v)},document:{addEventListener:(type,fn,capture)=>handlers.push({type,fn,capture}),getElementById:()=>null,querySelector:()=>null},window:{addEventListener:()=>{}},renderChanges:()=>{}};c.groupEditor=()=>{if(!c.groupDraft){c.groupDraftKey='S:0';c.groupDraft=[{id:'OP-1',title:'Original'}];}return c.groupDraft[0].title;};vm.createContext(c);vm.runInContext(code,c);return {c,handlers};}
let {c,handlers}=context();c.groupEditor();c.groupDraft[0].title='Edited scope';handlers.find(x=>x.type==='input').fn({target:{dataset:{gfield:'title'},value:'Edited scope'}});
let restored=context();assert.equal(restored.c.groupEditor(),'Edited scope');let blocked=false;restored.handlers.find(x=>x.type==='click'&&x.capture).fn({target:{closest:()=>({})},preventDefault(){},stopImmediatePropagation(){blocked=true;}});assert.ok(blocked);
handlers.find(x=>x.type==='input').fn({target:{id:'revision-request',dataset:{},value:'Keep this request after restart'}});assert.equal(JSON.parse(saved.get('productsense-fields-S'))['revision-request'],'Keep this request after restart');
console.log('3 recovery assertions passed: analysis restore, approval gate, revision draft persistence.');
