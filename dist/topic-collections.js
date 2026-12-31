/* Supplied thematic register. Text and source status remain separate. */
let collectionManifest={groups:[],stats:{topics:0}};let collectionIndexPromise;const collectionCache=new Map();
function collectionIndex(){if(!collectionIndexPromise)collectionIndexPromise=fetch('collection-index.json?v=20261213-1').then(r=>{if(!r.ok)throw Error('collections');return r.json()}).then(data=>{collectionManifest=data;return data}).catch(e=>{collectionIndexPromise=null;throw e});return collectionIndexPromise}
function collectionData(id){if(!/^\d+$/.test(String(id)))return Promise.reject(Error('topic'));if(!collectionCache.has(id)){const pending=fetch('data/collections/'+id+'.json?v=20261213-1').then(r=>{if(!r.ok)throw Error('topic');return r.json()});collectionCache.set(id,pending);pending.catch(()=>collectionCache.delete(id))}return collectionCache.get(id)}
function collectionCount(n,one,few,many){return n+' '+pluralForm(n,one,few,many)}
function collectionParams(value={}){const p=new URLSearchParams();if(value.pageExplicit ?? (Number(value.page)>=1))p.set('page',Math.max(1,Math.floor(Number(value.page)||1)));if(value.q)p.set('q',String(value.q).slice(0,150));if(/^\d+$/.test(String(value.post||'')))p.set('post',value.post);return p}
function collectionRoute(id,state={}){const p=collectionParams(state).toString();return '#collection/'+id+(p?'/'+encodeURIComponent(p):'')}
function collectionState(encoded=''){let p;try{p=new URLSearchParams(decodeURIComponent(encoded))}catch{p=new URLSearchParams()}return {page:Math.max(1,Math.min(100000,Number(p.get('page'))||1)),pageExplicit:p.has('page'),q:(p.get('q')||'').slice(0,150),post:/^\d+$/.test(p.get('post')||'')?p.get('post'):''}}
function collectionTopicMatches(topic,query){const words=notebookNormalize(query).split(' ');return words.every(w=>notebookNormalize(topic.groupName+' '+topic.name).includes(w))}
function collectionPostMatches(post,query){const words=notebookNormalize(query).split(' ');return words.every(w=>notebookNormalize(post.date+' '+post.excerpts.map(e=>collectionExcerptText(e)+' '+e.notebook+' '+e.page).join(' ')).includes(w))}
function collectionSourceRoute(excerpt,topic,state,post){const p=new URLSearchParams({'from-collection':topic.id,'collection-page':String(state.page),'collection-post':post.id});const excerptIndex=post.excerpts?.indexOf(excerpt);if(excerptIndex>=0)p.set('collection-excerpt',String(excerptIndex));if(state.q)p.set('collection-q',state.q);return '#read/'+excerpt.bookId+'/'+excerpt.row+'/'+encodeURIComponent(p.toString())}
function collectionExcerptText(excerpt){return excerpt.plainText??excerpt.text}
function collectionNoteHTML(note){
 return '<sup class="collection-note-marker"><button type="button" class="note-trigger note-number" data-annotation="'+esc(JSON.stringify(note))+'" aria-label="'+esc('Открыть примечание '+note.number)+'" aria-haspopup="dialog" aria-expanded="false">'+esc(note.number)+'</button></sup>';
}
function collectionPlainHTML(text,query='',notes=[]){
 let result='',depth=0,plain='';
 const flush=()=>{result+=query?highlightSearch(plain,query):esc(plain);plain=''};
 const chars=Array.from(String(text)), byStart=new Map(notes.map(n=>[n.start,n]));
 for(let i=0;i<chars.length;i++){
  const note=byStart.get(i);
  if(note&&Number.isInteger(note.end)&&note.end>i&&note.end<=chars.length&&/^\d+$/.test(note.number)&&chars.slice(i,note.end).join('')===note.number){
   flush();result+=collectionNoteHTML(note);i=note.end-1;continue;
  }
  const c=chars[i];
  if(c==='['){flush();if(!depth)result+='<span class="source-bracket">';depth++;result+='['}
  else if(c===']'&&depth){flush();result+=']';if(!--depth)result+='</span>'}
  else plain+=c;
 }
 flush();if(depth)result+='</span>';return result.replace(/\n\n/g,'</p><p>').replace(/\n/g,'<br>');
}

function collectionTopicLink(topic,query=''){const current=libraryHash().startsWith('#collection/'+topic.id+'/')||libraryHash()==='#collection/'+topic.id;return `<a class="collection-topic-link"${current?' aria-current="page"':''} href="${libraryURL(collectionRoute(topic.id))}"><span>${query?highlightSearch(topic.name,query):esc(topic.name)}</span><small>${topic.posts}</small></a>`}
function wireCollectionDetails(root){for(const details of root.querySelectorAll('.collection-group')){let animation;const summary=details.querySelector('summary');summary.onclick=event=>{event.preventDefault();const from=details.getBoundingClientRect().height;animation?.cancel();const opening=!details.open||details.dataset.closing==='true';details.dataset.closing=String(!opening);details.open=true;const to=opening?details.scrollHeight:summary.getBoundingClientRect().height;if(reducedMotion()){details.open=opening;details.dataset.closing='false';return}details.style.overflow='hidden';animation=details.animate([{height:from+'px'},{height:to+'px'}],{duration:220,easing:'ease-out'});animation.finished.then(()=>{details.open=opening;details.style.overflow='';details.dataset.closing='false'}).catch(()=>{})}}}
function collectionGroupsHTML(groups,query='',active=''){return groups.map(group=>{const topics=group.topics.filter(t=>!query||collectionTopicMatches(t,query));return topics.length?`<details class="collection-group" data-collection-group="${group.id}"${query||active===group.id?' open':''}><summary><span>${esc(group.name)}</span><small>${topics.length}</small><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary><div>${topics.map(topic=>collectionTopicLink(topic,query)).join('')}</div></details>`:''}).join('')}
const COLLECTION_PAGE_SIZE=1;
function collectionSelection(topic,state){
 const posts=topic.posts.filter(post=>collectionPostMatches(post,state.q));
 const target=state.post?posts.findIndex(post=>post.id===state.post):-1;
 const firstWithText=!state.post&&!state.pageExplicit&&!state.q&&state.page===1?posts.findIndex(post=>post.excerpts.length):-1;
 const index=target>=0?target:firstWithText>=0?firstWithText:Math.min(Math.max(0,Math.floor(state.page)-1),Math.max(0,posts.length-1));
 return {posts,index,post:posts[index]};
}
function collectionItem(post,topic){
 const hash=collectionRoute(topic.id,{post:post.id});
 return {kind:'collection',book:topic.name,title:'Материал '+post.id,number:post.id,text:post.excerpts.map(collectionExcerptText).join('\n\n'),html:post.excerpts.map(e=>'<p>'+collectionPlainHTML(collectionExcerptText(e))+'</p>').join(''),hash,url:libraryURL(hash).href};
}
function collectionSourceDate(source,post){
 const value=String(source.date||post.date||'').trim();if(!value)return '';
 return formatDisplayDate(value).replace(/(\d{1,2} [а-яё]+) (\d{4})\s*г\.?$/i,'$1, $2г');
}
function collectionSourceHTML(source,topic,state,post){
 const marker='<span class="excerpt-icon" aria-hidden="true"><img src="assets/urusvati/excerpt-line.svg" alt=""><img src="assets/urusvati/excerpt-line.svg" alt=""><img src="assets/urusvati/excerpt-short-line.svg" alt=""></span>';
 return source.path?`<a class="excerpt-source" data-verbatim href="${libraryURL(collectionSourceRoute(source,topic,state,post))}">${marker}Из Тетради № ${esc(source.notebook)}, ${esc(source.page)} стр.${collectionSourceDate(source,post)?', '+esc(collectionSourceDate(source,post)):''}</a>`:source.forum?`<a class="excerpt-source" data-verbatim href="${esc(source.forum)}" target="_blank" rel="noopener noreferrer">Источник на форуме ↗</a>`:'';
}
function collectionPostHTML(post,topic,state){
 const item=collectionItem(post,topic);
 const excerpts=post.excerpts.map(excerpt=>`<div class="collection-excerpt"><div class="text editorial-text" data-verbatim><p>${collectionPlainHTML(excerpt.text,state.q,excerpt.footnotes)}</p></div>${collectionSourceHTML(excerpt,topic,state,post)}</div>`).join('');
 const unmatched=topic.posts.some(p=>p.excerpts.length)?'Текст выписки не удалось надёжно сопоставить с опубликованной редакцией.':'В этой подборке пока нет выписок из каталога.';
 const sources=post.sources.filter(source=>!post.excerpts.some(e=>e.path&&e.path===source.path&&e.forum===source.forum));
 return `<section class="collection-post" id="collection-post-${post.id}" data-collection-post="${post.id}"><div class="paragraph-meta"><h2 class="paragraph-meta-label">${esc(post.date||'Материал '+post.id)}</h2>${actions(item)}</div>${excerpts||'<p class="collection-unmatched">'+unmatched+'</p>'}${sources.length?`<div class="collection-other-sources">${sources.map(source=>collectionSourceHTML(source,topic,state,post)).join('')}</div>`:''}<a class="collection-post-origin" href="${esc(post.forum)}" target="_blank" rel="noopener noreferrer">Исходное сообщение ↗</a></section>`;
}
function collectionPager(topic,state,count){
 return `<div class="paging" aria-label="Материалы подборки">${state.page>1?`<button id="prev" aria-label="Предыдущий материал">${state.page-1}</button>`:''}<button id="page-toc" aria-label="Открыть содержание подборки">${state.page}</button>${state.page<count?`<button id="next" aria-label="Следующий материал">${state.page+1}</button>`:''}</div>`;
}
function wireCollectionPicker(){
 const trigger=document.querySelector('#book-trigger');trigger.querySelector('svg')?.remove();trigger.insertAdjacentHTML('beforeend',icon('menu'));trigger.setAttribute('aria-label','Выбрать подборку');trigger.setAttribute('aria-haspopup','dialog');trigger.onclick=()=>openNotebookPanel(trigger,{view:'topics',group:currentBook.topic.groupId});
}
function renderCollectionMenu(q=''){
 const topic=currentBook.topic;drawer.classList.remove('section-contents');
 const entries=topic.posts.map((post,index)=>({post,index})).filter(({post})=>collectionPostMatches(post,q));
 drawer.innerHTML=`${contentsHeader(topic.name,collectionCount(topic.posts.length,'материал','материала','материалов'))}${search()}<div class="toc-scroll"><ol class="toc-items">${entries.map(({post,index})=>`<li><a href="${libraryURL(collectionRoute(topic.id,{post:post.id}))}"${post.id===active?.postId?' aria-current="page"':''}><span class="toc-number">§${index+1}</span><span>${esc(menuTitle((post.excerpts[0]?collectionExcerptText(post.excerpts[0]):'').replace(/\s+/g,' ').slice(0,140)||'Материал '+post.id))}</span></a></li>`).join('')||'<li class="toc-empty">Совпадений нет</li>'}</ol></div>`;
 drawer.querySelector('#toc-close').onclick=()=>setMenu(false);const input=drawer.querySelector('input');input.value=q;input.oninput=()=>{const query=input.value;renderCollectionMenu(query);drawer.querySelector('input').focus()};drawer.querySelectorAll('a').forEach(a=>a.onclick=()=>setMenu(false));
}
function wireCollectionReaderSearch(controls,close){
 const topic=currentBook.topic,form=controls.querySelector('form'),input=form.querySelector('input'),results=controls.querySelector('#reader-search-results');
 input.placeholder='Поиск по подборке';input.setAttribute('aria-label','Поиск по подборке');
 const render=(all=false)=>{const query=input.value.trim();results.hidden=query.length<2;input.setAttribute('aria-expanded',String(!results.hidden));if(results.hidden)return;const posts=topic.posts.filter(post=>collectionPostMatches(post,query));results.innerHTML=`<p class="collection-search-count">${collectionCount(posts.length,'материал','материала','материалов')}</p>${posts.slice(0,all?posts.length:5).map(post=>`<a class="collection-search-hit" href="${libraryURL(collectionRoute(topic.id,{q:query,post:post.id}))}"><small>${esc(post.date||'Материал '+post.id)}</small><span>${highlightSearch(bookSearchExcerpt(post.excerpts.map(collectionExcerptText).join(' '),query),query)}</span></a>`).join('')||'<p>Совпадений нет</p>'}${!all&&posts.length>5?'<button type="button" class="collection-search-all">Все результаты →</button>':''}`;results.querySelectorAll('a').forEach(a=>a.onclick=closeReaderSearch);const allButton=results.querySelector('.collection-search-all');if(allButton)allButton.onclick=()=>navigateLibrary(collectionRoute(topic.id,{q:query}))};
 input.oninput=()=>render();form.onsubmit=e=>{e.preventDefault();if(input.value.trim().length>=2)navigateLibrary(collectionRoute(topic.id,{q:input.value.trim()}))};controls.onkeydown=e=>{if(e.key==='Escape'){e.stopPropagation();close()}};if(currentBook.searchQuery){input.value=currentBook.searchQuery;controls.querySelector('#reader-search-toggle').click();render(true)}
}
async function renderTopicCollection(id,encoded,token){
 app.className='reader collection-reader';app.innerHTML=loader();let topic;
 try{[topic]=await Promise.all([collectionData(id),collectionIndex()])}catch{if(token===request)app.innerHTML='<h1>Подборка не загрузилась</h1><p>Проверьте подключение.</p><button onclick="location.reload()">Повторить</button>';return}
 if(token!==request)return;const state=collectionState(encoded),{posts,index,post}=collectionSelection(topic,state);state.page=index+1;
 currentBook={id:'collection-'+id,kind:'collection',title:topic.name,topic,searchQuery:state.post?'':state.q};currentRows=[];currentIndex=index;
 renderReaderShell(currentBook);app.classList.add('collection-reader');
 const counts=document.createElement('p');counts.className='collection-result-count';const missing=topic.posts.filter(p=>!p.excerpts.length).length;counts.textContent=collectionCount(topic.posts.length,'материал','материала','материалов')+(missing?' · '+collectionCount(missing,'материал доступен только по ссылке на источник','материала доступны только по ссылкам на источники','материалов доступны только по ссылкам на источники'):'');app.querySelector('.reader-controls').after(counts);
 const content=app.querySelector('#content');content.innerHTML=post?collectionPostHTML(post,topic,state)+collectionPager(topic,state,posts.length):'<p>Совпадений нет. Откройте поиск и измените запрос.</p>';
 if(post){active={...collectionItem(post,topic),postId:post.id};wireActions(content,active);content.querySelector('#prev')?.addEventListener('click',()=>navigateLibrary(collectionRoute(id,{q:state.q,post:posts[index-1].id})));content.querySelector('#next')?.addEventListener('click',()=>navigateLibrary(collectionRoute(id,{q:state.q,post:posts[index+1].id})));content.querySelector('#page-toc').onclick=()=>setMenu(true)}
 document.title=topic.name+(post?' — Материал '+post.id:'')+' — Тетради Урусвати';
}
async function wireCollectionReturn(token){
 document.querySelector('.collection-reading-context')?.remove();
 const params=new URLSearchParams(location.search),id=params.get('from-collection');if(!/^\d+$/.test(id||'')||currentBook?.kind!=='archive-notebook')return;
 let topic;try{topic=await collectionData(id)}catch{return}if(token!==request)return;
 const state={page:Number(params.get('collection-page'))||1,q:params.get('collection-q')||'',post:params.get('collection-post')||''};
 const post=topic.posts.find(p=>p.id===state.post);if(!post)return;
 const context=document.createElement('nav');context.className='collection-reading-context';context.setAttribute('aria-label','Возврат к тематической подборке');context.innerHTML=`<span>${esc(topic.groupName)} / ${esc(topic.name)}</span><a href="${libraryURL(collectionRoute(id,state))}">← Вернуться к материалу ${esc(post.id)}</a>`;document.querySelector('#content').before(context);
 const selected=params.get('collection-excerpt'),chosen=/^\d+$/.test(selected||'')?post.excerpts[Number(selected)]:null;
 const excerpts=(chosen?[chosen]:post.excerpts).filter(e=>e.bookId===currentBook.id&&e.row===currentIndex);
 const paragraphs=[...document.querySelectorAll('#content .text p')];let first;
 for(const paragraph of paragraphs){
  const matched=markCollectionExcerpt(paragraph,excerpts.map(collectionExcerptText));if(matched&&!first)first=paragraph;
 }
 if(first)requestAnimationFrame(()=>first.scrollIntoView({block:'center'}));
}

/* Mark matching text nodes without replacing inline notes, links or source formatting. */
function markCollectionExcerpt(paragraph,excerpts){
 const walker=document.createTreeWalker(paragraph,NodeFilter.SHOW_TEXT),nodes=[];let node;
 while(node=walker.nextNode())if(!node.parentElement.closest('.note-number,button,mark.collection-source-marker'))nodes.push(node);
 const map=[];let text='';
 for(const node of nodes)for(let i=0;i<node.length;i++){
  const char=node.data[i].toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/\s/,' ');
  if(char===' '&&text.endsWith(' ')){map[map.length-1].end={node,offset:i+1};continue}
  text+=char;map.push({start:{node,offset:i},end:{node,offset:i+1}});
 }
 const normalized=text.trim(),leading=text.length-text.trimStart().length,ranges=[];
 for(const excerpt of excerpts)for(const block of excerpt.split(/\n\s*\n/)){
  const quote=notebookNormalize(block).replace(/\s*\[\.\.\.\]$/,'');if(quote.length<12)continue;
  const index=text.indexOf(quote);
  if(index>=0)ranges.push([index,index+quote.length]);
  else if(normalized.length>=12&&quote.includes(normalized))ranges.push([leading,leading+normalized.length]);
 }
 if(!ranges.length)return false;
 for(const node of nodes){const spans=[];
  for(let i=0;i<map.length;i++)if(ranges.some(([start,end])=>i>=start&&i<end)&&map[i].start.node===node){
   const last=spans[spans.length-1],start=map[i].start.offset,end=map[i].end.node===node?map[i].end.offset:start+1;
   if(last&&start<=last[1])last[1]=end;else spans.push([start,end]);
  }
  for(const [start,end] of spans.reverse()){const range=document.createRange();range.setStart(node,start);range.setEnd(node,end);const mark=document.createElement('mark');mark.className='collection-source-marker';range.surroundContents(mark)}
 }
 return true;
}
