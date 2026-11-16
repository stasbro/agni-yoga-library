/* Local Urusvati excerpts and the notebook pages referenced by them. */
let urusvatiDataPromise;
function urusvatiData(){return urusvatiDataPromise||(urusvatiDataPromise=fetch('data/urusvati.json?v=20261112-1').then(r=>{if(!r.ok)throw Error('urusvati');return r.json()}).catch(e=>{urusvatiDataPromise=null;throw e}))}
let urusvatiState=null;
const URUSVATI_PAGE_SIZE=5;
function urusvatiPageUrl(page){return '#worlds-page/157/'+page}
function urusvatiParagraphs(html){return html.replace(/([.!?…](?:[»”"'\])]|&quot;)*\s*)<br\s*\/?>\s*/gi,'$1</p><p>')}
function urusvatiPagination(current,total){
 const pages=new Set([1,total]);for(let i=Math.max(1,current-1);i<=Math.min(total,current+1);i++)pages.add(i);
 let previous=0;return `<nav class="urusvati-pagination" aria-label="Страницы подборок">${[...pages].sort((a,b)=>a-b).map(n=>{const gap=n-previous>1?'<span class="pagination-gap">…</span>':'';previous=n;return gap+(n===current?`<span class="page-current" aria-current="page">${n}</span>`:`<a href="${urusvatiPageUrl(n)}" aria-label="Страница ${n}">${n}</a>`)}).join('')}</nav>`
}
function urusvatiNotes(row,seen){const notes=(row.notes||[]).filter(note=>!seen.has(note.id));return notes.length?`<div class="unplaced-notes">${notes.map((note,i)=>`<button type="button" class="note-trigger" data-annotation="${esc(JSON.stringify(note))}" aria-haspopup="dialog" aria-expanded="false">Примечание${notes.length>1?' '+(i+1):''}</button>`).join('')}</div>`:''}
function urusvatiSelection(row,index,data){
 const item=urusvatiItem(row),seen=new Set();
 const excerptIcon='<span class="excerpt-icon" aria-hidden="true"><img src="assets/urusvati/excerpt-line.svg" alt=""><img src="assets/urusvati/excerpt-line.svg" alt=""><img src="assets/urusvati/excerpt-short-line.svg" alt=""></span>';
 const body=(row.segments||[{letterId:row.letters[0],html:row.html}]).map((segment,segmentIndex)=>{const refs=(segment.references||[segment.letterId].filter(Boolean)).filter(pid=>segment.sourceProof?.[pid]);return `<section class="excerpt-part"><div class="text rich-text notebook-text">${annotatedHTML(excerptHTML(urusvatiParagraphs(segment.html)),row.notes,seen)}</div>${refs.filter(pid=>data.letters[pid]).map(pid=>`<a class="excerpt-source" href="#notebook/${pid}/${index}/${segmentIndex}">${excerptIcon}<span>Полный текст письма. ${esc(notebookReferenceLabel(data.letters[pid]))}</span></a>`).join('')}${refs.length?'':'<p class="source-unavailable">Источник этого отрывка пока не подтверждён.</p>'}</section>`}).join('');
 return `<section class="urusvati-selection" id="selection-${row.id}" data-selection-index="${index}" aria-label="Подборка #${row.number}"><div class="paragraph-meta"><div class="paragraph-meta-label">${row.date?`<strong class="section-title">${esc(row.date)}</strong>`:`<span class="selection-number">Подборка #${row.number}</span>`}</div>${actions(item)}</div><div class="excerpt-collection">${body}</div>${urusvatiNotes(row,seen)}</section>`
}

function urusvatiLeadingOmission(html){
 const box=document.createElement('div');box.innerHTML=html;
 const walker=document.createTreeWalker(box,NodeFilter.SHOW_TEXT);let node;
 while(node=walker.nextNode()){
  const value=node.nodeValue.trim();if(!value||/^(?:Тетрадь|Тетради|Страница|Страницы|Разворот|\[?19\d{2}|[-_─〰]+$)/i.test(value))continue;
  if(/^\[\.\.\.\]/.test(value))break;
  const first=value.match(/[А-Яа-яЁёA-Za-z]/);if(first&&first[0]===first[0].toLocaleLowerCase('ru')){
   const mark=document.createElement('span');mark.className='excerpt-omission';mark.setAttribute('data-verbatim','');mark.textContent='[...]';node.before(mark,document.createTextNode(' '));
  }break;
 }return box.innerHTML;
}
function excerptHTML(html){const cleaned=urusvatiLeadingOmission(html).replace(/(?:\s|<hr[^>]*>)+$/gi,'');return /<\/p>\s*$/.test(cleaned)?cleaned.replace(/(?:\s|<br\s*\/?>)*(?:\[\.\.\.\]|\[…\])?(<\/p>)\s*$/i,' <span class="excerpt-omission" data-verbatim>[...]</span>$1'):cleaned+'<p><span class="excerpt-omission" data-verbatim>[...]</span></p>'}
function notebookReferenceLabel(record){return /страниц/i.test(record.title)?record.title.replace(/^Страниц[аы]\s+/i,'').replace(/\s+страниц[аы]$/i,'')+' стр':record.title}

function urusvatiFavoriteHTML(row,data,full=false){if(full)return annotatedHTML(urusvatiLeadingOmission(urusvatiParagraphs(row.html||'')),row.notes);const seen=new Set();return (row.segments||[{letterId:row.letters?.[0],html:row.html}]).map((segment,segmentIndex)=>{const refs=(segment.references||[segment.letterId].filter(Boolean)).filter(pid=>segment.sourceProof?.[pid]&&data?.letters?.[pid]);return `<section class="favorite-excerpt-part">${annotatedHTML(excerptHTML(urusvatiParagraphs(segment.html||'')),row.notes,seen)}${refs.map(pid=>`<p class="favorite-excerpt-source"><a href="#notebook/${pid}/${Number(row.number)-1}/${segmentIndex}">Полный текст письма. ${esc(notebookReferenceLabel(data.letters[pid]))}</a></p>`).join('')}</section>`}).join('')}
async function refreshUrusvatiFavorite(item){if(!item.url?.startsWith('/urusvati/')||item.formattedHTML)return item;try{const data=await urusvatiData(),full=item.url.startsWith('/urusvati/notebook/'),id=item.url.split('/').at(-1),row=full?data.letters[id]:data.cards.find(card=>String(card.id)===id);return row?{...item,contentFormat:'urusvati',formattedHTML:urusvatiFavoriteHTML(row,data,full)}:item}catch{return item}}
function urusvatiItem(row,full=false){const heading=full?row.title:(row.date||'Международная политика');return {...row,contentFormat:'urusvati',formattedHTML:urusvatiFavoriteHTML(row,urusvatiState?.data,full),section:true,title:full?row.title:'Международная политика · Подборка #'+row.number,displayTitle:heading,number:undefined,book:'Тетради Урусвати. Миры земные и Тонкие',url:full?`/urusvati/notebook/${row.id}`:`/urusvati/politics/${row.id}`,hash:full?`#notebook/${row.id}`:`#worlds/157/${Number(row.number)-1}`}}
function urusvatiTopics(q=''){
 const data=urusvatiState?.data;if(!data)return;
 drawer.classList.add('section-contents');const query=q.toLocaleLowerCase('ru').replace(/\s+/g,' ').trim();const topics=data.topics.filter(t=>t.title.toLocaleLowerCase('ru').replace(/\s+/g,' ').includes(query));
 drawer.innerHTML=`<div class="drawer-top"><button id="toc-close" aria-label="Закрыть содержание">${icon('close')}</button></div><div class="toc-heading"><h2>${esc(data.title)}</h2><span>${data.topics.length} тем</span></div>${search()}<div class="toc-scroll"><ol class="toc-items urusvati-topics">${topics.map(t=>`<li><a href="${t.local?urusvatiPageUrl(1):esc(t.source)}" ${t.local?'aria-current="page"':'target="_blank" rel="noopener noreferrer"'}><span>${esc(t.title)}</span>${t.local?'':'<span class="external-topic" aria-label="Открыть на форуме">↗</span>'}</a></li>`).join('')||'<li class="toc-empty">Ничего не найдено</li>'}</ol></div>`;
 drawer.querySelector('#toc-close').onclick=()=>setMenu(false);const input=drawer.querySelector('input');input.placeholder='Поиск по темам';input.setAttribute('aria-label','Поиск по темам');input.value=q;input.oninput=e=>{const value=e.target.value;urusvatiTopics(value);drawer.querySelector('input').focus({preventScroll:true})};drawer.querySelectorAll('a').forEach(a=>a.onclick=()=>setMenu(false));
}
function wireUrusvatiSearch(){
 const controls=document.querySelector('.reader-controls'),form=controls.querySelector('form'),input=form.querySelector('input'),toggle=controls.querySelector('#reader-search-toggle'),results=controls.querySelector('#reader-search-results');
 const close=()=>{closeReaderSearch();toggle.focus()};toggle.onclick=()=>{closeBookPicker();controls.classList.add('search-open');form.inert=false;controls.querySelector('.tools').inert=true;toggle.setAttribute('aria-expanded','true');input.focus()};form.querySelector('#reader-search-close').onclick=close;
 const render=()=>{const q=input.value.trim(),normalized=q.toLocaleLowerCase('ru').replace(/\s+/g,' ');results.hidden=!q;if(!q)return;const matches=urusvatiState.data.cards.filter(c=>c.text.toLocaleLowerCase('ru').replace(/\s+/g,' ').includes(normalized));results.innerHTML=matches.length?matches.map(c=>`<a href="#worlds/157/${Number(c.number)-1}"><span class="section-sign">${c.number}</span> ${highlightSearch(c.text.slice(0,180),q)}</a>`).join(''):'<p>Ничего не найдено</p>';results.querySelectorAll('a').forEach(a=>a.onclick=closeReaderSearch)};
 input.oninput=render;form.onsubmit=e=>{e.preventDefault();render();results.querySelector('a')?.focus()};controls.onkeydown=e=>{if(e.key==='Escape'){e.stopPropagation();close()}};
}
async function renderUrusvati(page,id,index,token){
 const prior=urusvatiState;const sameShell=app.classList.contains('urusvati-reader')&&Boolean(app.querySelector('#content'));
 if(!sameShell)app.innerHTML=loader();
 try{
  const data=await urusvatiData();if(token!==request)return;
  const full=page==='notebook',legacy=page==='worlds';const n=Number(index??(legacy?0:1));
  const totalPages=Math.ceil(data.cards.length/URUSVATI_PAGE_SIZE),pageIndex=full?null:legacy?Math.floor(n/URUSVATI_PAGE_SIZE)+1:n;
  const start=full?0:(pageIndex-1)*URUSVATI_PAGE_SIZE;
  const row=full?data.letters[id]:data.cards[legacy?n:start];
  if(!row||(!full&&(String(id)!=='157'||!Number.isInteger(n)||n<(legacy?0:1)||pageIndex>totalPages))){urusvatiState=null;renderError(404);return}
  const hasOrigin=full&&index!==undefined;const from=full?(data.cards[n]||data.cards.find(c=>c.letters.includes(String(id)))||data.cards[0]):row;
  urusvatiState={data,page,id,index:n,pageIndex};currentBook={id:'urusvati',kind:'urusvati',title:'Миры земные и Тонкие'};currentRows=[];
  if(!sameShell){
   app.className='reader urusvati-reader';app.innerHTML=`<div class="book-heading"><h1>Тетради Урусвати</h1></div><div class="reader-controls"><div class="tools"><div class="book-picker"><button class="pill" id="book-trigger" aria-haspopup="listbox" aria-expanded="false">Миры земные и Тонкие <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button><div id="book-options" role="listbox" aria-label="Выбрать раздел" hidden><button role="option" aria-selected="true" id="urusvati-section">Миры земные и Тонкие</button></div></div><button class="pill" id="toc-button">Содержание ${icon('menu')}</button><button id="reader-search-toggle" aria-label="Открыть поиск" aria-expanded="false">${icon('search')}</button></div><form class="reader-search-form" role="search" inert>${search()}<button type="button" aria-label="Закрыть поиск" id="reader-search-close">${icon('close')}</button></form><div id="reader-search-results" hidden></div></div><article id="content">${loader()}</article>`;
   wirePicker();document.querySelector('#urusvati-section').onclick=()=>{closeBookPicker();location.hash=urusvatiPageUrl(1)};wireUrusvatiSearch();document.querySelector('#toc-button').onclick=()=>{closeReaderSearch();closeBookPicker();setMenu(true)};
  }
  const content=app.querySelector('#content');if(sameShell&&!reducedMotion()){try{await content.animate([{opacity:1},{opacity:0}],{duration:100,easing:'ease-out'}).finished}catch{}if(token!==request)return}
  active=urusvatiItem(row,full);
  if(full){
   const seen=new Set();const body=annotatedHTML(urusvatiLeadingOmission(urusvatiParagraphs(row.html)),row.notes,seen);
   const scans=row.images.map((img,i)=>`<a class="notebook-scan" href="${esc(img.src)}" target="_blank" rel="noopener" aria-label="Открыть скан: ${esc(row.title)}"><img src="${row.id==='884'&&i===0?'assets/urusvati/template-scan.png':esc(img.src)}" alt="${esc(img.alt)}" width="3509" height="2480" loading="lazy"></a>`).join('');
   content.innerHTML=`<div class="paragraph-meta"><div class="paragraph-meta-label"><strong class="section-title">${esc(row.title)}</strong></div>${actions(active)}</div><div class="text rich-text notebook-text">${body}</div>${urusvatiNotes(row,seen)}${scans}<a class="back-to-excerpt" href="#worlds/157/${Number(from.number)-1}">← К отрывку</a>`;
   wireActions(content,active);if(hasOrigin){const segmentIndex=Number(libraryHash().split('/')[3]);const segments=Number.isInteger(segmentIndex)?[from.segments[segmentIndex]].filter(Boolean):from.segments;const quotes=segments.filter(s=>(s.references||[s.letterId]).includes(String(id))).map(s=>s.text);const match=highlightQuotation(content.querySelector('.notebook-text'),quotes);focusReadingTarget(match);}
  }else{
   const rows=data.cards.slice(start,start+URUSVATI_PAGE_SIZE);
   content.innerHTML=`<h2 class="sr-only">Международная политика — страница ${pageIndex}</h2>${rows.map((r,i)=>urusvatiSelection(r,start+i,data)).join('')}${urusvatiPagination(pageIndex,totalPages)}`;
   content.querySelectorAll('.urusvati-selection').forEach((el,i)=>wireActions(el,urusvatiItem(rows[i])));
   if(legacy)focusReadingTarget(content.querySelector(`[data-selection-index="${n}"]`),true);
  }
  content.querySelectorAll('.notebook-scan').forEach(link=>{const img=link.querySelector('img');if(!img.complete)link.classList.add('scan-loading');const done=()=>link.classList.remove('scan-loading');img.addEventListener('load',done,{once:true});img.addEventListener('error',done,{once:true})});
  if(sameShell&&!reducedMotion())content.animate([{opacity:0},{opacity:1}],{duration:220,easing:'ease-out'});
  document.title=`Тетради Урусвати — ${full?row.title:'Международная политика · страница '+pageIndex}`;
 }catch(e){if(token===request){urusvatiState=prior;app.innerHTML='<h1>Не удалось загрузить раздел</h1><p>Попробуйте обновить страницу.</p><button onclick="location.reload()">Повторить</button>'}}
}
