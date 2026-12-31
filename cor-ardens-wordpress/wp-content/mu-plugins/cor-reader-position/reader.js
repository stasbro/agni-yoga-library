(() => {
  'use strict';
  const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
  const words=s=>Array.from(s.matchAll(/[\p{L}\p{N}_]+/gu),m=>({v:m[0].toLocaleLowerCase('ru').replace(/ё/g,'е'),start:m.index,end:m.index+m[0].length}));
  const hitPrefix='#cor-find=', resumeHash='#cor-resume';
  function attachSearchLink(link) {
    if(link.dataset.corLinked)return;
    const snippet=link.matches('.search-result-card')?$('p',link):link.lastElementChild;
    const mark=snippet&&$('mark',snippet);
    if(!mark)return;
    const before=document.createRange();before.selectNodeContents(snippet);before.setEndBefore(mark);
    const full=words(snippet.textContent), i=words(before.toString()).length;
    if(!full[i])return;
    const left=full.slice(Math.max(0,i-12),i).map(w=>w.v), right=full.slice(i+1,i+13).map(w=>w.v);
    const u=new URL(link.href,location.href);
    if(u.origin!==location.origin || u.hash)return;
    if(!/^\/(books|collections|journal)\//.test(u.pathname))return;
    u.hash=hitPrefix+encodeURIComponent(JSON.stringify([left,full[i].v,right]));
    link.href=u.href;link.dataset.corLinked='1';
  }
  function wire(root=document){if(root.matches?.('.search-result-card,.search-preview-link'))attachSearchLink(root);$$('.search-result-card,.search-preview-link',root).forEach(attachSearchLink);}
  wire();
  const observe=new MutationObserver(records=>{for(const rec of records)for(const n of rec.addedNodes)if(n.nodeType===1)wire(n);});
  observe.observe(document.body,{childList:true,subtree:true});
  const app=$('main#app'), content=$('#content');
  const roots=$$('.reading-copy',app||document).filter(r=>!r.parentElement.closest('.reading-copy'));
  if(!roots.length)return;
  // Keep a mapping between normalized words and the actual DOM, including inline markup.
  function corpus(){
    let text='',nodes=[];
    for(const root of roots){
      const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.parentElement.closest('script,style,button,.actions,.footnote-ref,.note-ref,aside,[hidden]')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT});
      let lastBlock=null;
      for(let n;(n=walker.nextNode());){
        const block=n.parentElement.closest('p,li,h1,h2,h3,h4,blockquote,div,td')||root;
        if(lastBlock!==block){text+=' ';lastBlock=block;}
        nodes.push({n,start:text.length,end:text.length+n.length});text+=n.data;
      }
    }
    return {nodes,tokens:words(text)};
  }
  function rangeFor(c,w){
    const a=c.nodes.find(n=>w.start>=n.start&&w.start<n.end),b=c.nodes.find(n=>w.end>n.start&&w.end<=n.end);
    if(!a||!b)return;
    const r=document.createRange();r.setStart(a.n,w.start-a.start);r.setEnd(b.n,w.end-b.start);return r;
  }
  function center(r){const box=r.getBoundingClientRect();scrollTo({top:scrollY+box.top-innerHeight*.40,behavior:'instant'});}
  function findHit(){
    if(!location.hash.startsWith(hitPrefix))return false;
    let spec;try{spec=JSON.parse(decodeURIComponent(location.hash.slice(hitPrefix.length)));}catch{return false;}
    if(!Array.isArray(spec)||spec.length!==3||!Array.isArray(spec[0])||typeof spec[1]!=='string'||!Array.isArray(spec[2]))return false;
    const [left,needle,right]=spec,c=corpus(),t=c.tokens, hits=[];
    t.forEach((w,i)=>{if(w.v!==needle)return;let score=0;
      for(let j=1;j<=Math.min(left.length,12);j++){if(t[i-j]?.v!==left[left.length-j])break;score++;}
      for(let j=0;j<Math.min(right.length,12);j++){if(t[i+j+1]?.v!==right[j])break;score++;}
      hits.push({w,score});
    });
    hits.sort((a,b)=>b.score-a.score);
    const best=hits[0];
    if(!best || (hits.length>1&&(best.score<2||best.score===hits[1].score)))return false;
    const r=rangeFor(c,best.w);if(!r)return false;
    if(window.Highlight&&window.CSS?.highlights){CSS.highlights.set('cor-search-hit',new Highlight(r));center(r);}
    else if(r.startContainer===r.endContainer){const m=document.createElement('mark');m.className='cor-search-hit';r.surroundContents(m);m.scrollIntoView({block:'center',behavior:'instant'});}
    else center(r);
    return true;
  }
  const key='cor-reader-positions-v1', book=app?.dataset.currentBook;
  const isBook=book&&book!=='0'&&content&&app.matches('.reader:not(.cor-spravochnik-reader)');
  function load(){try{return JSON.parse(localStorage.getItem(key)||'{}')||{};}catch{return {};}}
  function saveRow(row){try{const data=load();data[book]=row;localStorage.setItem(key,JSON.stringify(data));}catch{}}
  const path=location.pathname+location.search, previous=isBook?load()[book]:null;
  const blocks=roots.flatMap(r=>{const items=$$('p,li,h2,h3,h4,blockquote',r).filter(n=>!n.closest('aside')&&!n.querySelector('p,li,h2,h3,h4,blockquote'));return items.length?items:[r];});
  const fingerprint=b=>words(b.textContent).slice(0,20).map(w=>w.v).join(' ');
  let enabled=false, priorLink=null;
  function position(){
    let i=blocks.findIndex(b=>b.getBoundingClientRect().bottom>innerHeight*.33);
    if(i<0)i=blocks.length-1;if(i<0)return null;
    const b=blocks[i],rect=b.getBoundingClientRect();
    let label=$('.paragraph-meta-label',app)?.textContent.trim()||$('#page-toc',app)?.textContent.trim()||'Текст';
    if(/^\d+$/.test(label)) label=['grani','agni-yoga'].includes(app.dataset.readerKind)?'§ '+label:'Страница '+label;
    return {path,index:i,anchor:fingerprint(b),fraction:Math.max(0,Math.min(1,(innerHeight*.33-rect.top)/Math.max(1,rect.height))),label};
  }
  function save(){if(!isBook||!enabled)return;const row=position();if(row)saveRow(row);}
  function restore(){
    if(!previous||previous.path!==path)return false;
    const matches=blocks.filter(b=>fingerprint(b)===previous.anchor);
    const b=blocks[previous.index]&&fingerprint(blocks[previous.index])===previous.anchor?blocks[previous.index]:matches.length===1?matches[0]:null;
    if(!b)return false;
    const box=b.getBoundingClientRect();scrollTo({top:Math.max(0,scrollY+box.top+box.height*(Number(previous.fraction)||0)-innerHeight*.33),behavior:'instant'});return true;
  }
  if(isBook&&previous&&typeof previous.path==='string'&&previous.path.startsWith('/books/')){
    const u=new URL(previous.path,location.origin);
    if(u.origin===location.origin&&(previous.path!==path||previous.index>0||previous.fraction>.1)&&location.hash!==resumeHash){
      const row=document.createElement('div');row.className='cor-resume-place';
      const a=document.createElement('a');a.href=u.pathname+u.search+resumeHash;a.textContent='Продолжить чтение · '+previous.label;row.append(a);
      ($('.reader-controls',app)||$('.book-heading',app))?.after(row);priorLink=row;
      a.addEventListener('click',e=>{if(previous.path===path){e.preventDefault();history.replaceState(null,'',path+resumeHash);restore();row.remove();enabled=true;save();}});
    }
  }
  function ready(){
    addEventListener('hashchange',()=>{if(findHit()&&isBook){enabled=true;priorLink?.remove();save();}});
    const found=findHit();
    if(!isBook)return;
    const resumed=location.hash===resumeHash&&restore();
    if(resumed||found||!previous||(!priorLink&&previous.path===path)){enabled=true;save();}
    // Merely reopening a book must not overwrite a previous place.
    function activate(){enabled=true;priorLink?.remove();save();}
    let timer;
    addEventListener('scroll',()=>{if(!enabled)return;clearTimeout(timer);timer=setTimeout(save,200);},{passive:true});
    for(const event of ['wheel','touchmove'])addEventListener(event,activate,{once:true,passive:true});
    addEventListener('keydown',e=>{if(['ArrowDown','ArrowUp','PageDown','PageUp','End','Home',' '].includes(e.key)&&!e.target.closest('input,textarea,button,select'))activate();});
    document.addEventListener('click',e=>{if(e.target.closest('.paging a')){enabled=true;save();try{sessionStorage.setItem('cor-reader-next',book);}catch{}}});
    try{if(sessionStorage.getItem('cor-reader-next')===book){sessionStorage.removeItem('cor-reader-next');enabled=true;priorLink?.remove();save();}}catch{}
    addEventListener('pagehide',save);document.addEventListener('visibilitychange',()=>{if(document.hidden)save();});
  }
  const start=()=>requestAnimationFrame(()=>requestAnimationFrame(ready));
  if(document.readyState==='complete')start();else addEventListener('load',start,{once:true});
})();
