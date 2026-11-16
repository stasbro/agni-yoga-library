const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.join(__dirname,'../dist'),source=fs.readFileSync(path.join(root,'app.js'),'utf8');
const context=vm.createContext({rows:JSON.parse(fs.readFileSync(path.join(root,'data/85.json'),'utf8'))});
vm.runInContext(source.slice(source.indexOf('function readingOrder('),source.indexOf('function pluralForm(')),context);
const order=vm.runInContext('readingOrder(rows)',context);
assert.strictEqual(order[0],2);assert.strictEqual(order.length,101);assert(!order.includes(0));assert(!order.includes(1));
console.log('PASS: notebook 327 starts on page 3, with no navigation to empty pages 1 and 2');
