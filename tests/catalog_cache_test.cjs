const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const handlers={},stored=new Map([['/ay/catalog.json',{revision:'old'}]]);
let online=true,activated=false;
const cache={addAll:async()=>{},match:async key=>stored.get(key),put:async(key,value)=>stored.set(key,value)};
const context=vm.createContext({URL,Request:class{constructor(input,options={}){Object.assign(this,typeof input==='string'?{url:input}:input,options)}},Response:{error:()=>({error:true})},location:{origin:'https://example.com',hostname:'example.com'},self:{registration:{scope:'https://example.com/ay/'},addEventListener:(name,fn)=>handlers[name]=fn,skipWaiting:async()=>{activated=true}},caches:{open:async()=>cache},fetch:async()=>{if(!online)throw Error('offline');return{ok:true,revision:'new',clone(){return this}}}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/sw.js'),'utf8'),context);
(async()=>{
 let install;handlers.install({waitUntil:p=>install=p});await install;assert(activated,'a completed shell install activates the new worker');
 let response;const request={method:'GET',url:'https://example.com/ay/catalog.json?v=current',mode:'cors'};
 handlers.fetch({request,respondWith:p=>response=p});assert.equal((await response).revision,'new');assert.equal(stored.get('/ay/catalog.json').revision,'new');
 online=false;handlers.fetch({request,respondWith:p=>response=p});assert.equal((await response).revision,'new','offline requests retain the last successful catalog');
 console.log('PASS: updated catalog replaces stale cache and remains available offline');
})().catch(error=>{console.error(error);throw error});
