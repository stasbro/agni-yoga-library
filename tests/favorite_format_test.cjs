const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.join(__dirname,'../dist');
const context=vm.createContext({esc:s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))});
vm.runInContext(fs.readFileSync(path.join(root,'favorites.js'),'utf8').split('const favoriteRichCache=')[0],context);
let count=0;
for(const book of JSON.parse(fs.readFileSync(path.join(root,'catalog.json'),'utf8'))){const file=path.join(root,'data',book.id+'.json');if(!fs.existsSync(file))continue;for(const row of JSON.parse(fs.readFileSync(file,'utf8'))){context.item=row;const formatted=vm.runInContext('formattedFavorite(item)',context);assert(formatted.formattedHTML);if(row.html)assert.strictEqual(formatted.formattedHTML,row.html);else assert.strictEqual((formatted.formattedHTML.match(/<br>/g)||[]).length,(String(row.text||'').split(/\n\s*\n/).join('').match(/\n/g)||[]).length);count++;}}
context.item={text:'Первая строка\nВторая строка\n\nНовый абзац <script>'};const sample=vm.runInContext('formattedFavorite(item)',context);assert.strictEqual(sample.formattedHTML,'<p>Первая строка<br>Вторая строка</p><p>Новый абзац &lt;script&gt;</p>');
context.item={text:'Снимок',formattedHTML:'<p>Сохранённый <strong>текст</strong></p>'};assert.strictEqual(vm.runInContext('formattedFavorite(item)',context).formattedHTML,context.item.formattedHTML);
console.log(`PASS: formatting preserved for ${count} paragraphs; line breaks, escaping and existing snapshots`);
