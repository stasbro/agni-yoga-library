const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.join(__dirname,'../dist');const c=vm.createContext({console,URL,URLSearchParams});
vm.runInContext(fs.readFileSync(path.join(root,'morphology.js'),'utf8'),c);
vm.runInContext(fs.readFileSync(path.join(root,'book-search.js'),'utf8'),c);
c.rows=[{title:'Разворот № 3',navLabel:'3',text:'Длинное начало. '.repeat(50)+'Сердцем познаём мир.'},{title:'Разворот № 4',text:'Мир без нужного слова'},{title:'Скрытый',text:'Сердце мира',omitFromReader:true}];
c.book={id:85,kind:'archive-notebook'};
assert.equal(vm.runInContext('bookSearchHits(rows,"сердце",book).length',c),1);
assert.equal(vm.runInContext('bookSearchHits(rows,"сердце мир",book).length',c),1);
assert.equal(vm.runInContext('bookSearchHits(rows,"",book).length',c),0);
assert(vm.runInContext('bookSearchExcerpt(rows[0].text,"сердце")',c).includes('Сердцем'));
assert.equal(vm.runInContext('bookSearchLabel(rows[0],0,book)',c),'Разворот № 3');
assert(vm.runInContext('bookSearchRoute(85,"сердце/мир",2)',c).includes('%2F'));
console.log('PASS: word-form search, omitted pages, context excerpts and query encoding');

c.location={href:'http://localhost:8765/',pathname:'/',hash:''};c.document={querySelector:()=>({href:'http://localhost:8765/'})};
vm.runInContext(fs.readFileSync(path.join(root,'navigation.js'),'utf8'),c);
vm.runInContext("libraryRoutes={books:{85:{slug:'tetrad-327',first:2,parts:['intro-1','intro-2','intro-3']}}}",c);
const url=vm.runInContext('libraryURL(bookSearchRoute(85,"сердце/мир & <a>",2))',c);
assert.equal(url.searchParams.get('book-search'),'сердце/мир & <a>');
c.targetURL=url;assert.equal(vm.runInContext('libraryRouteFromPath(targetURL)',c),vm.runInContext('bookSearchRoute(85,"сердце/мир & <a>",2)',c));
console.log('PASS: full search URL round-trip preserves query and pagination');

c.esc=value=>String(value).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
vm.runInContext(fs.readFileSync(path.join(root,'app.js'),'utf8').split('\n').find(line=>line.startsWith('function highlightSearch(')),c);
c.unsafe='<img src=x onerror=alert(1)> Сердце';
assert(!vm.runInContext('highlightSearch(unsafe,"сердце")',c).includes('<img'));
assert(vm.runInContext('highlightSearch(unsafe,"сердце")',c).includes('<mark>Сердце</mark>'));
console.log('PASS: result highlighting escapes untrusted text');

const returnStore=new Map();c.sessionStorage={getItem:key=>returnStore.get(key)||null,setItem:(key,value)=>returnStore.set(key,value)};c.window={scrollY:240};c.location.hash='#read/85/7';
vm.runInContext('rememberBookSearchOrigin()',c);assert.equal(vm.runInContext('bookSearchReturnTarget(book).hash',c),'#read/85/7');assert.equal(vm.runInContext('bookSearchReturnTarget(book).scroll',c),240);
vm.runInContext('bookSearchOrigin=null',c);assert.equal(vm.runInContext('bookSearchReturnTarget(book).hash',c),'#read/85/7','origin survives a results-page reload');
returnStore.set('book-search-origin',JSON.stringify({hash:'javascript:alert(1)',scroll:10}));vm.runInContext('bookSearchOrigin=null',c);assert.equal(vm.runInContext('bookSearchReturnTarget(book).hash',c),'#book/85');
console.log('PASS: exact source page, scroll restoration and invalid return target rejection');
