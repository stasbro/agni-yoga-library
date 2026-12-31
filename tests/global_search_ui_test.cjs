const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('dist/app.js','utf8');
const code=source.slice(source.indexOf('let globalSearchDismissBound;'),source.indexOf('async function renderSearchPage'));
let sequence=0;const timers=new Map(),roots=[],listeners={};
function root(name){
 const input={value:'',attributes:{},setAttribute(k,v){this.attributes[k]=v},focus(){this.focused=true}},clear={addEventListener(type,fn){this[type]=fn}},form={};
 const label={querySelector(s){return s==='input'?input:clear},closest(){return form}};
 const value={classList:{contains(c){return c===name}},isConnected:true,events:{},contains(e){return [input,clear,form].includes(e)},querySelector(){return label},append(panel){this.panel=panel},addEventListener(type,fn){this.events[type]=fn}};
 roots.push(value);return Object.assign(value,{input,form,clear});
}
const context=vm.createContext({document:{createElement(tag){assert.equal(tag,'div','an existing search form must be reused');return{hidden:false,innerHTML:''}},querySelectorAll(){return roots},addEventListener(type,fn){listeners[type]=fn}},setTimeout(fn){const id=++sequence;timers.set(id,fn);return id},clearTimeout(id){timers.delete(id)},globalSearch:async()=>({total:5060,results:[]}),searchRoute:q=>'#search/'+q,loader:()=>'',esc:String,highlightSearch:String,location:{hash:''}});
vm.runInContext(code,context);
const home=root('home-search'),header=root('header-search');context.home=home;context.header=header;
vm.runInContext('wireGlobalSearch(home);wireGlobalSearch(header)',context);
async function flush(){for(const [id,fn] of [...timers]){timers.delete(id);await fn()}}
(async()=>{
 home.input.value='сердце';home.input.onfocus();await flush();assert(!home.panel.hidden);assert(home.panel.innerHTML.includes('5060'));
 home.dismissSearchPreview();assert(home.panel.hidden);home.input.onfocus();await flush();assert(!home.panel.hidden,'refocusing an unchanged query reopens results');
 home.input.oninput();home.input.onkeydown({key:'Escape'});await flush();assert(home.panel.hidden,'Escape must cancel delayed searches');
 home.input.oninput();home.events.focusout({relatedTarget:{}});await flush();assert(home.panel.hidden,'keyboard focus leaving the field cancels pending results');
 header.input.value='мир';header.input.oninput();home.input.oninput();await flush();assert(!home.panel.hidden&& !header.panel.hidden,'binding another field must not disable the first');
 listeners.pointerdown({target:home.input});assert(!home.panel.hidden);assert(header.panel.hidden);
 home.form.onsubmit({preventDefault(){}});assert.equal(context.location.hash,'#search/сердце');
 home.clear.click();assert.equal(home.input.value,'');assert(home.panel.hidden);
 console.log('PASS: shared search reuses forms, reopens previews, cancels stale results, and keeps header/home independent');
})().catch(error=>{console.error(error);process.exitCode=1});
