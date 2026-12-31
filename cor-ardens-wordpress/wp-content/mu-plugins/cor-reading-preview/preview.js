(() => {
  const app=document.querySelector('main#app'), p=new URLSearchParams(location.search), key='cor-stage3-demo-v1';
  if(!app||p.get('reading-preview')!=='1')return;
  const $=(s,r=app)=>r.querySelector(s), $$=(s,r=app)=>[...r.querySelectorAll(s)];
  const seed=[{title:'Грани Агни Йоги · 1959 г.',label:'§ 12',path:'/books/grani-1959/12/',y:0,example:true},{title:'Иерархия · 1931 г.',label:'§ 5',path:'/books/ierarkhiya/5/',y:0,example:true}];
  const read=()=>{try{const r=JSON.parse(sessionStorage.getItem(key));return r?.length?r:seed;}catch{return seed;}};
  const write=r=>{try{sessionStorage.setItem(key,JSON.stringify(r.slice(0,12)));}catch{}};
  function url(s,extra={}){const u=new URL(s,location.origin);if(u.origin!==location.origin)return s;u.searchParams.set('reading-preview','1');for(const [k,v] of Object.entries(extra))u.searchParams.set(k,v);return u.pathname+u.search+u.hash;}
  function clean(s){const u=new URL(s,location.origin);for(const k of ['reading-preview','reading-match','reading-resume'])u.searchParams.delete(k);return u.pathname+u.search;}
  function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  function a(text,href,cls){const e=el('a',cls,text);e.href=href;return e;}
  function demoNav(message){const n=el('div','ca-demo-reader');n.append(a('← К истории чтения',url('/')),el('span','',message));return n;}
  for(const link of $$('a[href]',document)){const u=new URL(link.href,location.href);if(u.origin===location.origin && /^(\/|\/(?:books|collections|search|urusvati|agni-yoga|grani)(?:\/.*)?)$/.test(u.pathname)&&!link.getAttribute('href').startsWith('#'))link.href=url(u.href);}
  for(const f of $$('form[role=search]',document)){if(new URL(f.action,location.href).pathname==='/search/'){const h=el('input');h.type='hidden';h.name='reading-preview';h.value='1';f.append(h);}}
  if(app.matches('.home:not(.section-page)')){
    const rows=read(),last=rows[0],wrap=el('section','ca-reading-demo'),top=el('div','ca-demo-top');
    top.append(el('span','','Демонстрация этапа 3 · история только в этой вкладке'),a('Закрыть демо',clean(location.href)));
    const card=el('div','ca-continue'),col=el('div');col.append(el('h2','','Продолжить чтение'),el('p','ca-continue-title',last.title),el('p','ca-continue-loc',last.label+(last.example?' · пример последней позиции':'')));
    card.append(col,a('Вернуться к чтению →',url(last.path,{'reading-resume':'1'}),'ca-demo-action'));
    const d=el('details','ca-demo-history'),summary=el('summary','','История чтения'),ul=el('ul');
    summary.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>');
    for(const row of rows){const li=el('li'),l=a(row.title,url(row.path,{'reading-resume':'1'}));l.append(el('small','',row.label));li.append(l);ul.append(li);}
    d.append(summary,ul);const note=el('p','ca-demo-note');note.append(el('span','','Второй сценарий:'),a('найти «сроков» и открыть совпадение',url('/search/?q=сроков&scope=grani')));
    wrap.append(top,card,d,note);$('.home-search')?.after(wrap);return;
  }
  if(app.matches('.search-page')){
    $('.results-search')?.after(demoNav('Демонстрация: при открытии результата выделится найденное слово.'));
    for(const row of $$('.search-result')){const m=$('p mark',row),l=$('.search-result-card',row);if(m&&l)l.href=url(l.href,{'reading-match':m.textContent.trim()});}
    return;
  }
  if(!app.matches('.reader')||!$('#content'))return;
  const content=$('#content'),nav=demoNav('Демонстрация · история только в этой вкладке');content.before(nav);
  const path=clean(location.href),prior=read().find(r=>r.path===path),entry={title:app.dataset.readerTitle||$('h1')?.innerText||document.title,label:$('#content .paragraph-meta-label')?.innerText||$('.paging #page-toc')?.innerText||'Текст',path,y:0};
  if (/^\d+$/.test(entry.label)&&['grani','agni-yoga'].includes(app.dataset.readerKind)) entry.label='§ '+entry.label;
  if(app.dataset.readerKind==='grani') entry.title=entry.title.replace(/\s+(\d{4})$/,' · $1 г.');
  function save(){entry.y=Math.round(scrollY);write([entry,...read().filter(r=>r.path!==path)]);}
  function highlight(word){
    const needle=word.toLocaleLowerCase('ru').replace(/ё/g,'е');
    const roots=$$('.reading-copy,.collection-excerpt .text',content);
    for(const root of roots.length?roots:[content]){
      const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
      for(let n;(n=walker.nextNode());){
        if(n.parentElement.closest('.actions,button,script,style,mark'))continue;
        const text=n.data.toLocaleLowerCase('ru').replace(/ё/g,'е');
        let i=text.indexOf(needle);
        while(i>=0){if(!/\p{L}/u.test(text[i-1]||'')&&!/\p{L}/u.test(text[i+needle.length]||'')){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+word.length);const m=el('mark','ca-demo-match');r.surroundContents(m);return m;}i=text.indexOf(needle,i+1);}
      }
    }return null;
  }
  function ready(){
    const word=(p.get('reading-match')||(p.get('reading-resume')==='1'?prior?.match:''))?.slice(0,100).trim();
    if(word){entry.match=word;const m=highlight(word);if(m){nav.append(el('span','','Совпадение: '+word));if(p.get('reading-resume')==='1'&&prior?.y)scrollTo({top:prior.y,behavior:'instant'});else m.scrollIntoView({block:'center',behavior:'instant'});}else nav.append(el('span','','Точное слово не найдено на странице.'));}
    else if(p.get('reading-resume')==='1'&&prior?.y)scrollTo({top:prior.y,behavior:'instant'});
    save();let timer;addEventListener('scroll',()=>{clearTimeout(timer);timer=setTimeout(save,180);},{passive:true});addEventListener('pagehide',save);
  }
  if(document.readyState==='complete')requestAnimationFrame(ready);else addEventListener('load',()=>requestAnimationFrame(ready),{once:true});
})();
