const fs=require('fs'),vm=require('vm'),assert=require('assert');
const handlers={},deleted=[],unregistered=[];
const caches={keys:async()=>['ay-shell-old','ay-offline-books-v1','another-application','account-state'],delete:async name=>deleted.push(name)};
const worker=vm.createContext({caches,self:{skipWaiting:async()=>{},registration:{unregister:async()=>unregistered.push('worker')},addEventListener:(event,fn)=>handlers[event]=fn}});
vm.runInContext(fs.readFileSync('dist/sw.js','utf8'),worker);
(async()=>{
 let pending;handlers.activate({waitUntil:p=>pending=p});await pending;
 assert.deepEqual(deleted,['ay-shell-old','ay-offline-books-v1']);assert.deepEqual(unregistered,['worker']);assert.equal(handlers.fetch,undefined,'retired worker must not intercept online reading');assert.equal(handlers.message,undefined,'retired worker must not accept book downloads');
 deleted.length=0;unregistered.length=0;
 const client=vm.createContext({URL,caches,libraryBaseURL:new URL('https://example.test/ay/'),navigator:{serviceWorker:{getRegistrations:async()=>[{scope:'https://example.test/ay/',unregister:async()=>unregistered.push('library')},{scope:'https://example.test/another/',unregister:async()=>unregistered.push('another')}]}}});
 vm.runInContext(fs.readFileSync('dist/offline.js','utf8'),client);await vm.runInContext('initOffline()',client);
 assert.deepEqual(unregistered,['library']);assert.deepEqual(deleted,['ay-shell-old','ay-offline-books-v1']);
 console.log('PASS: offline retirement removes only library workers and disposable caches, leaving account data and other apps intact');
})().catch(error=>{console.error(error);process.exitCode=1});
