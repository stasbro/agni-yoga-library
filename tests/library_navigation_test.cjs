const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({URL,URLSearchParams,document:{querySelector:()=>({href:'http://127.0.0.1:8765/'})},location:{href:'http://127.0.0.1:8765/',pathname:'/',hash:''}});
vm.runInContext(fs.readFileSync('dist/topic-collections.js','utf8'),context);
vm.runInContext(fs.readFileSync('dist/navigation.js','utf8'),context);
for(const key of ['grani','agni-yoga','shelf','mahatma']){
 const route=vm.runInContext(`libraryRouteFromPath(new URL('http://127.0.0.1:8765/${key}/'))`,context);
 assert.equal(route,'#section/'+key);
 assert.equal(vm.runInContext(`libraryURL('${route}').pathname`,context),'/'+key+'/');
}
console.log('PASS: all library sections preserve clean URLs and hash compatibility');
const archiveQuery=new URLSearchParams({view:'all',year:'1953',q:'Космическое право'}).toString();
context.archiveHash='#notebooks-catalog/'+encodeURIComponent(archiveQuery);
const archiveURL=vm.runInContext('libraryURL(archiveHash).href',context);
context.archiveURL=archiveURL;
assert.equal(vm.runInContext('libraryRouteFromPath(new URL(archiveURL))',context),context.archiveHash);
console.log('PASS: archive filters and Cyrillic search survive shareable URL round trips');

context.topicHash='#collection/244/'+encodeURIComponent(new URLSearchParams({page:'2',q:'Космос',post:'4160'}).toString());
context.topicURL=vm.runInContext('libraryURL(topicHash).href',context);
assert.equal(vm.runInContext('libraryRouteFromPath(new URL(topicURL))',context),context.topicHash);
context.routes=JSON.parse(fs.readFileSync('dist/routes-manifest.json','utf8'));
vm.runInContext('libraryRoutes=routes',context);
context.readContext='#read/85/0/'+encodeURIComponent(new URLSearchParams({'from-collection':'244','collection-page':'2','collection-post':'4160','collection-q':'Космос','collection-excerpt':'1'}).toString());
context.readURL=vm.runInContext('libraryURL(readContext).href',context);
assert.equal(vm.runInContext('libraryRouteFromPath(new URL(readURL))',context),context.readContext);
console.log('PASS: collection pages and source links retain query, pagination and exact return post');

for(const [path,hash] of [['journal/','#journal'],['journal/blavatskaya-o-vstreche-s-uchitelem/','#journal/blavatskaya-o-vstreche-s-uchitelem']]){
 assert.equal(vm.runInContext(`libraryRouteFromPath(new URL('http://127.0.0.1:8765/${path}'))`,context),hash);
 assert.equal(vm.runInContext(`libraryURL('${hash}').pathname`,context),'/'+path);
}
console.log('PASS: journal listing and article support direct URLs and client navigation');

for(const slug of ['blavatskaya-ob-uchenichestve','zhivoy-usopshiy-o-voyne-i-lyubvi']){
 assert.equal(vm.runInContext(`libraryRouteFromPath(new URL('http://127.0.0.1:8765/journal/${slug}/'))`,context),'#journal/'+slug);
 assert.equal(vm.runInContext(`libraryURL('#journal/${slug}').pathname`,context),'/journal/'+slug+'/');
}
console.log('PASS: supplied journal articles have bookmarkable URLs');
