const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({});
vm.runInContext(fs.readFileSync('dist/reading-effects.js','utf8'),context);
function progress(top,height,header=64,viewport=900){return vm.runInContext(`readingProgress({top:${top},height:${height}},${header},${viewport})`,context)}
assert.equal(progress(200,300),null,'A short introduction must not show a full progress bar');
assert.equal(progress(200,2000),0);
assert.equal(progress(64,2000),0);
assert.equal(progress(64-(2000-836)/2,2000),.5);
assert.equal(progress(64-(2000-836),2000),1);
assert.equal(progress(-3000,2000),1);
assert.equal(progress(64,836),null);
console.log('PASS: short pages hide progress; long letters progress from zero through halfway to completion');
