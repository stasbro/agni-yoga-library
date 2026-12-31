(() => {
  const dialog = document.getElementById('sprav-dialog');
  if (!dialog) return;
  const base = dialog.dataset.base, data = dialog.dataset.data;
  const cache = new Map();
  const load = path => {
    if (!cache.has(path)) cache.set(path, fetch(data + path + '?v=' + encodeURIComponent(dialog.dataset.version||'1')).then(r => {
      if (!r.ok) throw Error('HTTP ' + r.status);
      return r.json();
    }).catch(e => {cache.delete(path); throw e;}));
    return cache.get(path);
  };
  const normalize = s => s.toLocaleLowerCase('ru').replace(/ё/g, 'е').replace(/\s+/g, ' ').trim();
  const sortName = s => normalize(s).replace(/^[«"'„“]+/,'');
  const el = (name, cls, text) => {
    const n = document.createElement(name);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };
  const entryUrl = (page, id) => base + page + '/?entry=' + id;
  const entryLink = ([page,id,title], cls='sprav-xref') => {
    const a=el('a',cls,title); a.href=entryUrl(page,id); return a;
  };
  const parseEntry = a => {
    const u=new URL(a.href,location.href);
    const m=u.pathname.match(/\/books\/spravochnik-agni-yogi\/(\d+)\/$/);
    const h=u.hash.match(/^#sprav-entry-(\d+)$/); const id=u.searchParams.get('entry') || (h && h[1]);
    return u.origin===location.origin && m && /^\d+$/.test(id||'') ? [Number(m[1]),Number(id)] : null;
  };
  const title=dialog.querySelector('h2'), body=dialog.querySelector('.sprav-dialog-body');
  const relations=dialog.querySelector('.sprav-dialog-related'), full=dialog.querySelector('.sprav-open-full');
  const backButton=dialog.querySelector('.sprav-dialog-back');
  const popup=window.corNotePopover;
  let stack=[], current=null, token=0, card=null, opener=null;
  function group(container, label, items, source=false, max=8) {
    if (!items?.length) return;
    const block=el('div','sprav-link-group');
    block.append(el('div','sprav-link-label',label));
    const list=el('div','sprav-link-list');
    const add=([a,b,c])=>{
      if (source) { const link=el('a','sprav-source-link',b); link.href=a;list.append(link); }
      else list.append(entryLink([a,b,c]));
    };
    items.slice(0,max).forEach(add); block.append(list);
    if(items.length>max){
      const more=el('button','sprav-link-more','Ещё '+(items.length-max));
      more.type='button'; more.addEventListener('click',()=>{items.slice(max).forEach(add);more.remove();});block.append(more);
    }
    container.append(block);
  }
  async function show(page,id,{remember=true,trigger=null,sense=null}={}) {
    if (!popup)return;
    if(popup.isOpen(card)&&trigger===opener){popup.close(true);return;}
    const continuing=popup.isOpen(card);
    if(!continuing) {
      stack=[];
      if(!trigger)return;
      opener=trigger;
      card=popup.open(trigger,{
        label:'Статья справочника',className:'cor-reference-popover cor-sprav-crossref',
        render(container,footer){
          container.append(backButton,title,body,relations);
          full.classList.add('cor-symphony-source');
          full.textContent='Открыть полную статью';
          footer.append(full);
        },
        onClose(){token++;current=null;stack=[];card=null;opener=null;}
      });
      if(!card)return;
    } else if (remember && current) stack.push(current);
    current={page,id,sense};backButton.hidden=!stack.length;
    const seq=++token;title.textContent='Загрузка…';body.replaceChildren();relations.replaceChildren();full.href=entryUrl(page,id);
    try {
      const [defs,graph]=await Promise.all([load('definitions/'+page+'.json'),load('navigation/'+page+'.json')]);
      if(seq!==token||!popup.isOpen(card))return;
      const d=defs[id]; if(!d)throw Error('Unknown entry');
      title.textContent=d.title;
      const aliases=d.label.split(';').slice(1).join(';').trim();
      if(aliases)body.append(el('p','sprav-dialog-aliases',aliases));
      const meta=graph.entries?.[id]||{};
      let text=d.text;
      if(sense){
        body.append(el('p','sprav-dialog-aliases','Значение '+sense));
        const preview=meta.senses?.[sense];
        if(preview){text=preview.text;full.href=entryUrl(page,id)+'#'+preview.anchor;}
        else text='Авторы отсылают к этому значению. Откройте полную статью, чтобы прочитать его в исходном контексте.';
      }else{
        text=text.split(/\n\s*\n/).filter(p=>!/^\s*\d+[.*]\d|^\s*См\.\s+также/i.test(p)).join('\n\n').replace(/\s*\[\d[^\[\]]*\]/g,'');
        if(text.length>620){const cut=text.lastIndexOf(' ',620);text=text.slice(0,cut>0?cut:620)+'…';}
      }
      text.split(/\n\s*\n/).filter(Boolean).forEach(p=>body.append(el('p','',p)));
      group(relations,'См. также',meta.related,false,6);
      group(relations,'Упоминается в статьях',meta.back,false,5);
      card.querySelector('.cor-symphony-popover-body').scrollTop=0;
      if(continuing)title.focus({preventScroll:true});
      popup.refresh();
    } catch(e){if(seq===token){title.textContent='Статья справочника';body.textContent='Не удалось загрузить карточку. Полная статья доступна по ссылке ниже.';}}
  }
  backButton.addEventListener('click',()=>{const previous=stack.pop();if(previous)show(previous.page,previous.id,{remember:false,sense:previous.sense});});
  document.addEventListener('click',e=>{
    const a=e.target.closest?.('a.sprav-xref');
    if(!a||e.button!==0||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
    const ref=parseEntry(a);if(!ref)return;
    if(!popup)return;
    const qualifier=/\(во?\s+(?:(\d+)(?:-?м|-?ом|-?ем)?|([а-яё]+))\s+значении\)/i;
    const adjacent=(a.nextSibling?.textContent||'').trimStart();
    const specified=a.textContent.match(qualifier)||(adjacent.startsWith('(')?adjacent.match(qualifier):null);
    const ordinals=['первом','втором','третьем','четвертом','пятом','шестом','седьмом','восьмом','девятом','десятом','одиннадцатом','двенадцатом','тринадцатом','четырнадцатом','пятнадцатом','шестнадцатом','семнадцатом','восемнадцатом','девятнадцатом','двадцатом'];
    const sense=specified?(Number(specified[1])||ordinals.indexOf(normalize(specified[2]||''))+1||null):null;
    e.preventDefault();show(...ref,{trigger:a,sense});
  });

  const rememberKey='cor-sprav-last-directory';
  const mode=dialog.dataset.mode;
  // Existing precise page anchors continue working; standalone entry URLs use ?entry=.
  if(mode==='dictionary' && /^#ayl-spravochnik-agni-yogi-1-/.test(location.hash)){
    const u=new URL(location.href);u.searchParams.set('read','1');location.replace(u.href);return;
  }
  if(mode==='original'){
    // The original edition is a separate read-through experience, including its TOC.
    document.addEventListener('click',e=>{
      const a=e.target.closest?.('a');if(!a||!a.closest('#reader-contents'))return;
      const u=new URL(a.href,location.href);
      if(u.origin===location.origin && /^\/books\/spravochnik-agni-yogi\/\d+\/$/.test(u.pathname)){u.searchParams.set('read','1');a.href=u.href;}
    },true);
  }
  const backToDirectory=document.querySelector('.sprav-back-to-directory');
  if(backToDirectory){
    try{const previous=JSON.parse(sessionStorage.getItem(rememberKey)||'null');
      if(previous){const u=new URL(backToDirectory.href);if(previous.q)u.searchParams.set('q',previous.q);if(previous.letter)u.searchParams.set('letter',previous.letter);backToDirectory.href=u.href;}}
    catch(e){}
  }
  const directory=document.querySelector('.sprav-directory');
  if(directory){
    const q=directory.querySelector('#sprav-query'), alphabet=directory.querySelector('.sprav-alphabet');
    const results=directory.querySelector('#sprav-results'), count=directory.querySelector('#sprav-count');
    const clear=directory.querySelector('#sprav-clear'), more=directory.querySelector('#sprav-more');
    const buttonMap=new Map();let rows=[],matches=[],letter='А',limit=0;
    const letters=['Все',...'АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ','A–Z','Другие'];
    function letterOf(s){const c=s.trim().replace(/^[«"']+/,'').charAt(0).toUpperCase().replace('Ё','Е');return /^[A-Z]$/.test(c)?'A–Z':letters.includes(c)?c:'Другие';}
    for(const l of letters){
      const b=el('button','sprav-letter',l);b.type='button';b.setAttribute('aria-pressed',String(l===letter));
      b.addEventListener('click',()=>{letter=l;refresh();});alphabet.append(b);buttonMap.set(l,b);
    }
    function append(){
      const end=Math.min(matches.length,limit+40);
      const f=document.createDocumentFragment();
      for(let i=limit;i<end;i++){
        const r=matches[i], [page,id,title,label,canonical,canonicalPage]=r.raw;
        const href=entryUrl(canonicalPage||page,canonical||id);
        const row=el('a','sprav-result');row.href=href;
        row.append(el('span','sprav-result-title',title));
        const alternatives=label.split(';').slice(1).map(s=>s.trim()).filter(Boolean);
        if(canonical!==id && r.target) row.append(el('div','sprav-result-alias','→ '+r.target));
        if(alternatives.length){
          const sample=alternatives.slice(0,4);
          const query=normalize(q.value);
          if(query){const match=alternatives.find(s=>normalize(s).includes(query));if(match&&!sample.includes(match))sample.unshift(match);}
          row.append(el('div','sprav-result-alias',sample.join(' · ')+(alternatives.length>sample.length?' · …':'')));
        }
        f.append(row);
      }
      results.append(f);limit=end;more.hidden=limit>=matches.length;
    }
    function refresh(){
      const query=normalize(q.value);clear.hidden=!q.value;
      for(const [l,b] of buttonMap)b.setAttribute('aria-pressed',String(l===letter));
      matches=rows.filter(r=>letter==='Все'||r.letter===letter);
      if(query)matches=matches.map(r=>{
        let score=r.name===query?120:r.forms.some(a=>a===query)?110:r.name.startsWith(query)?90:r.forms.some(a=>a.startsWith(query))?70:r.name.includes(query)?50:r.label.includes(query)?30:0;
        return { ...r,score };
      }).filter(r=>r.score).sort((a,b)=>b.score-a.score||a.raw[2].localeCompare(b.raw[2],'ru'));
      results.replaceChildren();limit=0;
      const n=matches.length;count.textContent=n.toLocaleString('ru')+' '+(n%100>=11&&n%100<=14?'статей':n%10===1?'статья':n%10>=2&&n%10<=4?'статьи':'статей');
      if(!matches.length){results.append(el('p','sprav-empty','Ничего не найдено. Попробуйте другое написание.'));more.hidden=true;}else append();
      const u=new URL(location.href);if(q.value)u.searchParams.set('q',q.value);else u.searchParams.delete('q');if(letter!=='Все')u.searchParams.set('letter',letter);else u.searchParams.delete('letter');history.replaceState(null,'',u);try{sessionStorage.setItem(rememberKey,JSON.stringify({q:q.value,letter}));}catch(e){}
    }
    const params=new URLSearchParams(location.search);
    q.value=params.get('q')||'';if(params.get('letter')==='Ё')letter='Е';else if(letters.includes(params.get('letter')))letter=params.get('letter');else if(q.value)letter='Все';
    q.addEventListener('input',()=>{letter='Все';refresh();});
    clear.addEventListener('click',()=>{q.value='';letter='Все';refresh();q.focus();});
    directory.querySelector('form').addEventListener('submit',e=>{e.preventDefault();refresh();});
    more.addEventListener('click',append);
    load('navigation/index.json').then(index=>{
      const titles=new Map(index.map(r=>[r[1],r[2]]));
      rows=index.map(raw=>({raw,name:normalize(raw[2]),label:normalize(raw[3]),forms:raw[3].split(';').map(normalize),letter:letterOf(raw[2]),target:titles.get(raw[4])}));
      rows.sort((a,b)=>sortName(a.raw[2]).localeCompare(sortName(b.raw[2]),'ru'));refresh();
    }).catch(()=>{count.textContent='Не удалось загрузить список понятий. Можно открыть оригинальное издание.';});
  } else {
    const page=Number(dialog.dataset.page);
    const sections=[...document.querySelectorAll('.sprav-entry')];
    for(const section of sections){
      const h=section.querySelector('h3[id^="sprav-entry-"]');
      if(!h)continue;
      const a=el('a','sprav-permalink','↗');a.href=entryUrl(page,Number(h.id.split('-').pop()));a.title='Прямая ссылка на статью';a.setAttribute('aria-label','Ссылка на статью');a.dataset.spravGenerated='1';h.append(a);
    }
    // The isolated entry is a reader view; the full source edition keeps its original citation codes.
    // Remove reference-list duplicates only when an identical verified code is already present in the prose.
    const referenced = new WeakMap();
    if(mode==='entry')for(const section of sections){
      const key=a=>a.getAttribute('href')+'|'+a.textContent.trim().replace(/\*/g,'.');
      const sourceOnly=p=>p.matches('p.sprav-citations')||/^[\d.*;,\s–—:/()\-абвАБВ]+$/u.test(p.textContent.trim());
      const seen=new Set();
      const standalone=[...section.querySelectorAll('p')].filter(sourceOnly);
      for(const a of section.querySelectorAll('a.sprav-source-link')){
        if(!standalone.some(p=>p.contains(a)))seen.add(key(a));
      }
      for(const p of standalone){
        // Retain any unlinked code, range, or paragraph suffix, and never guess missing sources.
        const parts=[];let part=[];
        for(const node of [...p.childNodes]){
          if(node.nodeType===Node.TEXT_NODE&&node.textContent.includes(';')){
            const pieces=node.textContent.split(';');
            pieces.forEach((piece,i)=>{if(i){parts.push(part);part=[];}if(piece)part.push(document.createTextNode(piece));});
          }else part.push(node);
        }
        parts.push(part);
        if(!p.querySelector('a.sprav-source-link'))continue;
        const kept=parts.filter(nodes=>{
          const links=nodes.filter(n=>n.nodeType===1&&n.matches('a.sprav-source-link'));
          const remainder=nodes.filter(n=>!links.includes(n)).map(n=>n.textContent).join('').trim();
          if(links.length!==1||!/^[.\s]*$/.test(remainder))return true;
          const k=key(links[0]);if(seen.has(k))return false;seen.add(k);return true;
        });
        if(kept.length!==parts.length){
          if(!kept.length){p.remove();continue;}
          p.replaceChildren();kept.forEach((nodes,i)=>{if(i)p.append('; ');p.append(...nodes);});
        }
      }
      const paths=new Set();
      for(const a of section.querySelectorAll('a.sprav-source-link')){
        const label=a.title;if(!label)continue;
        const code=a.textContent.trim();
        paths.add(new URL(a.href,location.href).pathname);
        a.textContent=label.replace(/\s*\(переход к письму\)\s*$/,'');
        a.title=label+' · Код в справочнике: '+code;
      }
      referenced.set(section,paths);
    }
    // Printed cross-references are editorial instructions, not arbitrary occurrences in quotations.
    // Resolve only exact, unambiguous headwords; never invent a link from approximate matches.
    const explicit=/^\s*(?:толкование\s+)?см\.\s*(?:также\s+)?/iu;
    const qualifier=/\s*\((?:в|во)\s+[^()]*(?:значении|смысле)\)\s*$/iu;
    async function linkExplicitReferences(){
      const candidates=sections.flatMap(section=>[...section.querySelectorAll('p')].filter(p=>explicit.test(p.textContent)).map(p=>({section,p})));
      if(!candidates.length)return;
      const index=await load('navigation/index.json');
      const names=new Map();
      for(const [p,id,title,label,canonical,canonicalPage] of index){
        const key=normalize(title),ref=[canonicalPage||p,canonical||id];
        const old=names.get(key);
        if(!names.has(key))names.set(key,ref);
        else if(old&&old.join(':')!==ref.join(':'))names.set(key,null);
      }
      for(const {section,p} of candidates){
        const text=p.textContent, marker=text.match(explicit);
        const current=Number(section.querySelector('h3[id^="sprav-entry-"]')?.id.split('-').pop());
        const walker=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
        const spans=[];let n,offset=0;
        while(n=walker.nextNode()){spans.push({n,start:offset,end:offset+n.length});offset+=n.length;}
        let start=marker[0].length, changes=[];
        for(const part of text.slice(start).split(';')){
          const trimmed=part.trim(), leading=part.length-part.trimStart().length;
          const clean=trimmed.replace(/[.]$/u,'').trimEnd().replace(qualifier,'').trimEnd();
          // Keep punctuation and the printed sense qualifier outside the link.
          const term=names.get(normalize(trimmed))?trimmed:clean;
          const ref=names.get(normalize(term)),from=start+leading,to=from+term.length;
          const span=spans.find(x=>from>=x.start&&to<=x.end);
          if(ref&&ref[1]!==current&&term&&span&&!span.n.parentElement.closest('a')){
            changes.push({span,from:from-span.start,to:to-span.start,ref,term});
          }
          start+=part.length+1;
        }
        // Process right-to-left so offsets into a shared text node stay valid.
        for(const {span,from,to,ref,term} of changes.reverse()){
          const node=span.n;node.splitText(to);const match=node.splitText(from);
          const a=entryLink([...ref,term]);match.replaceWith(a);
        }
      }
    }
    if(sections.length)Promise.all([load('navigation/'+page+'.json'),linkExplicitReferences().catch(()=>{})]).then(([graph])=>{
      for(const section of sections){
        const h=section.querySelector('h3[id^="sprav-entry-"]'), id=h?.id.split('-').pop();
        const meta=graph.entries?.[id];if(!meta)continue;
        const sources=(mode==='entry'?meta.sources.filter(([href])=>!referenced.get(section)?.has(new URL(href,location.href).pathname)):meta.sources);
        const linked=new Set();
        if(mode==='entry')for(const a of section.querySelectorAll('a.sprav-xref')){
          const ref=parseEntry(a);if(ref)linked.add(ref.join(':'));
        }
        const novel=items=>items.filter(([p,i])=>{const k=p+':'+i;if(linked.has(k))return false;linked.add(k);return true;});
        const related=mode==='entry'?novel(meta.related):meta.related;
        const back=mode==='entry'?novel(meta.back):meta.back;
        const n=related.length+back.length+sources.length;
        if(!n)continue;
        const details=el('details','sprav-relations');details.dataset.spravGenerated='1';
        details.append(el('summary','',''+(sources.length?'Связи и первоисточники':'Связанные статьи')+' · '+n));
        details.addEventListener('toggle',()=>{if(!details.open||details.dataset.ready)return;details.dataset.ready='1';
          group(details,'См. также',related);group(details,'Первоисточники',sources,true);group(details,'Упоминается в статьях',back);
        });section.append(details);if(mode==='entry')details.open=true;
      }
    }).catch(()=>{});
  }
})();

(() => {
  const catalog=document.querySelector('.sprav-classifier-catalog');
  const topic=document.querySelector('.sprav-classifier-topic');
  if(catalog && location.hash.startsWith('#ayl-spravochnik-agni-yogi-335-')){
    const u=new URL(location.href);u.searchParams.set('source','1');location.replace(u);return;
  }
  const key='cor-sprav-last-topics';
  if(catalog){
    const q=catalog.querySelector('#sprav-topics-query'),clear=catalog.querySelector('#sprav-topics-clear'),status=catalog.querySelector('.sprav-topics-status');
    const groups=[...catalog.querySelectorAll('.sprav-topic-group')];
    const norm=s=>s.toLocaleLowerCase('ru').replace(/ё/g,'е').trim();
    function refresh(){
      const query=norm(q.value);let count=0;
      for(const group of groups){
        const inGroup=norm(group.dataset.groupName).includes(query);let visible=0;
        for(const a of group.querySelectorAll('.sprav-topic-link')){
          const match=!query||inGroup||norm(a.dataset.topicTitle).includes(query);
          a.hidden=!match;if(match)visible++;
        }
        group.hidden=!visible;count+=visible;group.querySelector('summary small').textContent=visible;
        if(query)group.open=visible>0;
      }
      clear.hidden=!q.value;status.textContent=count+' '+(count%100>=11&&count%100<=14?'тем':count%10===1?'тема':count%10>=2&&count%10<=4?'темы':'тем');catalog.querySelector('#sprav-topics-empty').hidden=!!count;
      const u=new URL(location.href);if(q.value)u.searchParams.set('topics_q',q.value);else u.searchParams.delete('topics_q');history.replaceState(null,'',u);
      try{sessionStorage.setItem(key,JSON.stringify({q:q.value,open:groups.map(g=>g.open)}));}catch(e){}
    }
    try{const saved=JSON.parse(sessionStorage.getItem(key)||'null');if(saved&&!q.value)groups.forEach((g,i)=>g.open=!!saved.open?.[i]);}catch(e){}
    q.addEventListener('input',refresh);clear.addEventListener('click',()=>{q.value='';refresh();q.focus();});
    catalog.querySelector('form').addEventListener('submit',e=>{e.preventDefault();refresh();});
    groups.forEach(g=>g.addEventListener('toggle',()=>{try{sessionStorage.setItem(key,JSON.stringify({q:q.value,open:groups.map(x=>x.open)}));}catch(e){}}));
    refresh();
  }
  if(topic){
    const back=topic.querySelector('.sprav-topic-back');
    try{const saved=JSON.parse(sessionStorage.getItem(key)||'null');if(saved?.q){const u=new URL(back.href);u.searchParams.set('topics_q',saved.q);back.href=u.href;}}catch(e){}
    const list=topic.querySelector('.sprav-material-list');
    topic.addEventListener('click',async e=>{
      const link=e.target.closest('.sprav-material-next');
      if(!link||e.button!==0||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
      e.preventDefault();if(link.dataset.loading)return;link.dataset.loading='1';const old=link.textContent;link.textContent='Загрузка…';
      try{
        const r=await fetch(link.href);if(!r.ok)throw Error('HTTP '+r.status);
        const doc=new DOMParser().parseFromString(await r.text(),'text/html');
        const next=doc.querySelector('.sprav-material-list'),paging=doc.querySelector('.sprav-material-paging');
        if(!next||!paging)throw Error('Missing material list');
        list.append(...next.children);topic.querySelector('.sprav-material-paging').replaceWith(paging);document.dispatchEvent(new Event('cor-sprav-materials-added'));
      }catch(err){delete link.dataset.loading;link.textContent=old;location.href=link.href;}
    });
  }
})();

(() => {
  const form=document.querySelector('.sprav-index-search'), dialog=document.querySelector('#sprav-dialog');
  if(!form||!dialog)return;
  const input=form.querySelector('input'),clear=document.querySelector('#sprav-index-clear'), panel=document.querySelector('.sprav-index-results'), count=document.querySelector('#sprav-index-count'),list=document.querySelector('#sprav-index-matches'),more=document.querySelector('#sprav-index-more');
  const section=form.closest('.sprav-research-section');
  const original=[...section.querySelectorAll('.sprav-index-tabs,.sprav-section-toc,.sprav-section-paging,#content')];
  const tabs=[...section.querySelectorAll('.sprav-index-tabs a')];
  const syncIndexTab=()=>{
    if(!tabs.length)return;
    const page=Number(dialog.dataset.page),block=Number(location.hash.match(/-b(\d+)$/)?.[1]||0);
    let current=tabs[0];
    for(const tab of tabs){
      const startPage=Number(tab.dataset.indexPage),startBlock=Number(tab.dataset.indexAnchor.match(/-b(\d+)$/)?.[1]||0);
      if(startPage<page || (startPage===page && block>=startBlock))current=tab;
      tab.removeAttribute('aria-current');
    }
    current.setAttribute('aria-current','page');
  };
  syncIndexTab();window.addEventListener('hashchange',syncIndexTab);
  const norm=s=>s.toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/\s+/g,' ').trim();
  let all=null,pending=null,matches=[],offset=0,version=0;
  function append(){
    const fragment=document.createDocumentFragment(),end=Math.min(matches.length,offset+50);
    for(const row of matches.slice(offset,end)){
      const [page,anchor,title,group]=row;
      const a=document.createElement('a');a.className='sprav-index-match';a.href=dialog.dataset.base+page+'/#'+anchor;
      const t=document.createElement('span');t.textContent=title;const g=document.createElement('small');g.textContent=group;
      a.append(t,g);fragment.append(a);
    }
    list.append(fragment);offset=end;more.hidden=offset>=matches.length;
  }
  async function refresh(){
    const query=norm(input.value),seq=++version;clear.hidden=!input.value;
    const u=new URL(location.href);if(query){u.searchParams.set('index_q',input.value);u.hash='';}else u.searchParams.delete('index_q');history.replaceState(null,'',u);
    panel.hidden=!query;original.forEach(x=>x.hidden=!!query);list.replaceChildren();more.hidden=true;
    if(!query)return;
    count.textContent='Поиск…';
    try{
      if(!all){pending??=fetch(dialog.dataset.data+'navigation/indices-search.json?v='+encodeURIComponent(dialog.dataset.version||'1')).then(r=>{if(!r.ok)throw Error();return r.json();}).catch(e=>{pending=null;throw e;});all=await pending;}
      if(seq!==version)return;
      matches=all.filter(r=>norm(r[2]).includes(query)).sort((a,b)=>Number(norm(b[2]).startsWith(query))-Number(norm(a[2]).startsWith(query)));
      count.textContent=matches.length?'Найдено: '+matches.length.toLocaleString('ru'):'Ничего не найдено. Попробуйте другое написание.';
      offset=0;append();
    }catch(e){if(seq===version)count.textContent='Не удалось выполнить поиск. Попробуйте снова.';}
  }
  input.addEventListener('input',refresh);
  form.addEventListener('submit',e=>{e.preventDefault();refresh();});
  clear.addEventListener('click',()=>{input.value='';refresh();input.focus();});more.addEventListener('click',append);
  if(input.value)refresh();
})();
