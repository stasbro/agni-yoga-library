const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.join(__dirname,'../dist'),source=fs.readFileSync(path.join(root,'app.js'),'utf8');
const context=vm.createContext({rows:JSON.parse(fs.readFileSync(path.join(root,'data/85.json'),'utf8'))});
vm.runInContext(source.slice(source.indexOf('function readingOrder('),source.indexOf('function pluralForm(')),context);
const order=vm.runInContext('readingOrder(rows)',context);
assert.strictEqual(order[0],2);assert.strictEqual(order.length,68);assert(!order.includes(0));assert(!order.includes(1));
for(const i of order){assert.equal(context.rows[i].navLabel,String(i+1));assert.equal(context.rows[i].title,'Разворот № '+(i+1));assert(context.rows[i].tocTitle!==context.rows[i].title)}
context.currentBook={kind:'archive-notebook'};context.esc=String;
vm.runInContext(source.match(/function pageNumber\(row\)\{[^\n]+/)[0],context);
for(const i of order)assert.equal(vm.runInContext('pageNumber(rows['+i+'])',context),String(i+1));
console.log('PASS: each source spread has one page and matching pagination, title and contents preview');
