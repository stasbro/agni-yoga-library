const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
let focused=false;
const user={innerHTML:''},trigger={attributes:{},setAttribute(k,v){this.attributes[k]=v}},panel={hidden:true,getAnimations(){return[]},querySelector(){return{focus(){focused=true}}}};
const context=vm.createContext({accountUser:null,document:{querySelectorAll(){return[]},querySelector(s){return s==='#site-menu-user'?user:s==='#library-menu-toggle'?trigger:s==='#library-menu'?panel:null}},reducedMotion:()=>true,esc:s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/site-menu.js'),'utf8'),context);
vm.runInContext('renderSiteMenuUser()',context);assert(user.innerHTML.includes('data-site-login'));assert(!user.innerHTML.includes('data-site-logout'));
context.accountUser={name:'<img src=x onerror=bad()>',email:'"<script>bad()</script>'};vm.runInContext('renderSiteMenuUser()',context);
assert(user.innerHTML.includes('href="#profile"'));assert(user.innerHTML.includes('data-site-logout'));assert(!user.innerHTML.includes('<img'));assert(!user.innerHTML.includes('<script>'));
vm.runInContext('setLibraryMenu(true,true)',context);assert(!panel.hidden);assert(focused);assert.equal(trigger.attributes['aria-expanded'],'true');
vm.runInContext('setLibraryMenu(false)',context);assert(panel.hidden);assert.equal(trigger.attributes['aria-expanded'],'false');
context.accountUser=null;vm.runInContext('renderSiteMenuUser()',context);assert(!user.innerHTML.includes('script'));assert(!user.innerHTML.includes('site-profile-email'));
console.log('PASS: menu escapes account data, clears it on logout and keeps disclosure state accessible');

const searchTrigger={attributes:{},setAttribute(k,v){this.attributes[k]=v},focus(){focused='trigger'}},searchClasses=new Set();
const searchRoot={classList:{toggle(k,on){on?searchClasses.add(k):searchClasses.delete(k)},contains(k){return searchClasses.has(k)}}};
const searchForm={inert:true,attributes:{},setAttribute(k,v){this.attributes[k]=v},querySelector(){return{focus(){focused='input'}}}};
const previousQuery=context.document.querySelector;
context.document.querySelector=s=>s==='.header-search'?searchRoot:s==='#header-search-form'?searchForm:s==='#header-search-toggle'?searchTrigger:previousQuery(s);
context.requestAnimationFrame=callback=>callback();
vm.runInContext('setHeaderSearch(true)',context);assert(!searchForm.inert);assert.equal(focused,'input');assert.equal(searchTrigger.attributes['aria-expanded'],'true');assert.equal(searchForm.attributes['aria-hidden'],'false');
vm.runInContext('setHeaderSearch(false,true)',context);assert(searchForm.inert);assert.equal(focused,'trigger');assert.equal(searchTrigger.attributes['aria-expanded'],'false');
console.log('PASS: header search focuses its input, hides closed controls from keyboard and restores focus on Escape');

// Safari touch taps need not focus buttons. Leaving the pointer or losing focus
// without a destination must not dismiss the menu before a link can be tapped.
const wrapperEvents={},wrapper={addEventListener(type,fn){wrapperEvents[type]=fn},contains(node){return node===trigger||node===panel}};
const inertButton={setAttribute(){},focus(){}},dialog={querySelector(){return inertButton},addEventListener(){}};
const oldQuery=context.document.querySelector;
context.document.querySelector=s=>s==='.library-navigation'?wrapper:s==='#site-menu'?dialog:s==='#header-search-close'||s==='#menu'?inertButton:oldQuery(s);
context.document.addEventListener=()=>{};context.wireGlobalSearch=()=>{};
const searchEvents={};searchRoot.addEventListener=(type,fn)=>searchEvents[type]=fn;searchForm.addEventListener=()=>{};
searchForm.querySelector=()=>({setAttribute(){},focus(){}});panel.addEventListener=()=>{};
vm.runInContext('initSiteMenu();setLibraryMenu(true)',context);
wrapperEvents.focusout({relatedTarget:null});assert.equal(trigger.attributes['aria-expanded'],'true');assert(!panel.hidden);
assert(!wrapperEvents.pointerleave,'touch pointer exit must not auto-close a click disclosure');
wrapperEvents.focusout({relatedTarget:{}});assert(panel.hidden);
console.log('PASS: touch focus loss leaves the disclosure open; actual outside keyboard focus closes it');

searchRoot.contains=node=>node==='suggestion';
vm.runInContext('setHeaderSearch(true)',context);
searchEvents.focusout({relatedTarget:'suggestion'});assert(searchClasses.has('is-open'),'clicking a suggestion must not hide it before navigation');
searchEvents.focusout({relatedTarget:null});assert(searchClasses.has('is-open'),'a transient body focus must not cancel a touch tap');
searchEvents.focusout({relatedTarget:{}});assert(!searchClasses.has('is-open'));
console.log('PASS: header suggestions survive focus transfer until their link can navigate');
