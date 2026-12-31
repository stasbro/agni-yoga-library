const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(__dirname+'/../dist/app.js','utf8');
const storage=new Map();
const context=vm.createContext({accountUser:null,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)}});
vm.runInContext(source.slice(source.indexOf('function bookmarksStorageKey'),source.indexOf('function bookmarkButton')),context);
storage.set('manual-bookmarks-v1:guest',JSON.stringify([{hash:'#read/67/1'},{hash:'#read/67/2'},{hash:'#read/85/4'}]));
assert.strictEqual(vm.runInContext('savedBookmarks().length',context),3);
context.accountUser={id:'another'};
assert.strictEqual(vm.runInContext('savedBookmarks().length',context),0);
context.accountUser=null;
storage.set('manual-bookmarks-v1:guest','broken');
assert.strictEqual(vm.runInContext('savedBookmarks().length',context),0);
console.log('PASS: multiple manual bookmarks, account isolation and corrupt-storage recovery');

storage.set('manual-bookmarks-v1:guest',JSON.stringify([{hash:'#collection/244/post%3D4160'}]));
assert.strictEqual(vm.runInContext('savedBookmarks().length',context),1);
