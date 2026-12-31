const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '../dist');
for (const file of fs.readdirSync(root).filter(f => f.endsWith('.js'))) {
  new vm.Script(fs.readFileSync(path.join(root, file), 'utf8'), {filename: file});
}
const empty = () => ({favorites: [], library: {categories: [], items: {}, removedCategories: []}});
function setup() {
  const timers = [], stored = new Map();
  const context = vm.createContext({
    console, setTimeout: (fn, delay) => {timers.push({fn, delay}); return timers.length;}, clearTimeout() {},
    document: {hidden: false, querySelector: () => null}, getSelection: () => null,
    location: {hostname: 'localhost'}, AbortSignal,
    localStorage: {setItem: (k, v) => stored.set(k, v), getItem: k => stored.get(k) || null},
    app: {querySelector: () => null, classList: {contains: () => false}},
    favoriteStateOwner:null, favorites: [], favoriteLibrary: empty().library, favoriteLibraryKey: 'library'
  });
  vm.runInContext(fs.readFileSync(path.join(root, 'account.js'), 'utf8'), context);
  vm.runInContext("accountUser={id:'reader-a'};accountReady=true;accountBase=emptyAccountState();accountRevision=1", context);
  return {context, timers, run: code => vm.runInContext(code, context)};
}
(async () => {
  // Changes made while the remote read is pending must survive that response.
  {
    const {context, run} = setup(); let resolve;
    context.accountRequest = () => new Promise(r => {resolve = r;});
    const pending = run('pullAccountState()');
    run("favorites.push({url:'/local',hash:'#read/67/2',text:'Local edit'})");
    resolve({revision: 2, state: { ...empty(), favorites: [{url:'/remote',hash:'#read/67/3',text:'Remote edit'}] }});
    await pending;
    assert.deepEqual(JSON.parse(run('JSON.stringify(favorites.map(f=>f.url).sort())')), ['/local', '/remote']);
  }
  // A late response belonging to the old account cannot mutate the new account.
  {
    const {context, run} = setup(); let resolve;
    context.accountRequest = () => new Promise(r => {resolve = r;});
    run("favorites.push({url:'/a',hash:'#read/67/2',text:'A'})");
    const pending = run('syncAccountState()');
    run("accountEpoch++;accountUser={id:'reader-b'};accountRevision=20;accountBase=emptyAccountState();favorites=[]");
    resolve({revision: 2}); await pending;
    assert.equal(run('accountRevision'), 20);
    assert.equal(run('accountBase.favorites.length'), 0);
  }
  // Validation failures must not trigger an endless automatic retry loop.
  {
    const {context, run, timers} = setup();
    context.accountRequest = async () => {throw Object.assign(new Error('Invalid state'), {status: 400});};
    run("favorites.push({url:'/a',hash:'#read/67/2',text:'A'})");
    await run('syncAccountState()');
    assert.equal(timers.length, 0);
    assert.equal(run('accountSyncBlocked'), true);
  }
  // A login in another tab must not relabel this tab's in-memory favorites.
  {
    const {context, run} = setup();
    context.accountRequest=async()=>({revision:0,state:empty()});
    context.refreshFormattedFavorite=async item=>item;
    context.renderAccountHeader=()=>{};
    run("favoriteStateOwner='reader-a';favorites=[{url:'/private-a',text:'A',hash:'#read/67/2'}];localStorage.setItem('account-local-owner','reader-b')");
    await run("connectAccount({id:'reader-b'},'csrf-b')");
    assert.equal(run('favorites.length'),0);
    assert(run("localStorage.getItem('account-offline:reader-a')").includes('/private-a'));
  }
  // Storage failures must never leave synchronization permanently suppressed.
  {
    const {context, run} = setup();
    context.localStorage.setItem = () => {throw new Error('Storage full');};
    assert.throws(() => run('applyAccountState(emptyAccountState())'));
    assert.equal(run('accountApplying'), false);
  }
  // Fetching the same book concurrently reuses one in-flight request.
  {
    const source=fs.readFileSync(path.join(root,'app.js'),'utf8');
    const code=source.slice(source.indexOf('async function chapters('),source.indexOf('function actions('));
    let count=0,resolve;
    const context=vm.createContext({cache:new Map(),fetch:()=>{count++;return new Promise(r=>{resolve=r;});}});
    vm.runInContext(code,context);
    const first=vm.runInContext('chapters(67)',context),second=vm.runInContext('chapters(67)',context);
    assert.equal(count,1);resolve({ok:true,json:async()=>[]});
    await Promise.all([first,second]);
  }
  // A stored paragraph label is text, even if a crafted snapshot contains HTML.
  {
    const source=fs.readFileSync(path.join(root,'app.js'),'utf8');
    const code=source.split('\n').find(line=>line.startsWith('function favoriteHeading('));
    const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const context=vm.createContext({catalog:[],esc:escape,paragraphText:()=>({date:''}),actions:()=>'',referenceNumber:item=>item.coordinate||'—',item:{book:'Книга',text:'Текст',coordinate:'<img src=x onerror=alert(1)>',hash:'#read/67/2'}});
    vm.runInContext(code,context);
    const heading=vm.runInContext('favoriteHeading(item)',context);
    assert(!heading.includes('<img'));
    assert(heading.includes('&lt;img'));
  }
  // A failed initial state read can recover on reconnect without reloading the page.
  {
    const {context,run}=setup();let writes=0;
    run("accountReady=false;accountBase=null;favorites=[{url:'/local',hash:'#read/67/1',text:'Local'}]");
    context.accountRequest=async(path,data)=>{if(data){writes++;return {revision:1}}return {revision:0,state:empty()}};
    context.refreshFormattedFavorite=async item=>item;context.renderAccountHeader=()=>{};
    await run('syncAccountState()');assert.equal(run('accountReady'),true);assert.equal(writes,1);assert.equal(run('accountHasUnsyncedChanges()'),false);
  }
  // Concurrent devices merge once on revision conflict and finish cleanly.
  {
    const {context,run}=setup();let writes=0;
    run("favorites=[{url:'/base',hash:'#read/67/0',text:'Base'},{url:'/local',hash:'#read/67/1',text:'Local'}];accountBase={favorites:[favorites[0]],library:emptyAccountState().library}");
    context.accountRequest=async()=>{writes++;if(writes===1)throw Object.assign(new Error('Conflict'),{status:409,data:{revision:2,state:{...empty(),favorites:[{url:'/base',hash:'#read/67/0',text:'Base'},{url:'/remote',hash:'#read/67/2',text:'Remote'}]}}});return {revision:3}};
    await run('syncAccountState()');assert.equal(writes,2);assert.equal(run('accountHasUnsyncedChanges()'),false);assert.equal(run('accountSyncError'),'');assert.equal(run('favorites.length'),3);
  }
  // Edits arriving during a write are included in the next write, never marked saved early.
  {
    const {context,run}=setup();let finish,writes=0;
    run("favorites=[{url:'/one',hash:'#read/67/0',text:'One'}]");
    context.accountRequest=async()=>{writes++;if(writes===1)return new Promise(resolve=>{finish=resolve});return {revision:3}};
    const pending=run('syncAccountState()');run("favorites.push({url:'/two',hash:'#read/67/1',text:'Two'})");finish({revision:2});await pending;
    assert.equal(writes,2);assert.equal(run('accountHasUnsyncedChanges()'),false);assert.equal(run('accountBase.favorites.length'),2);
  }
  // A deletion on this device survives an unrelated remote addition.
  {
    const {run}=setup();
    assert.equal(run("mergeAccountList([{url:'/removed'}],[],[{url:'/removed'},{url:'/remote'}],'url').map(x=>x.url).join(',')"),'/remote');
  }
  console.log('PASS: JS syntax, concurrent edits, account isolation and permanent-error retry guards');
})().catch(error => {console.error(error); throw error;});
