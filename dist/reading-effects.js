/* Small scroll-linked reading cues, without adding a framework to the reader. */
let readingEffectsController=null,readingInView=null,readingResizeObserver=null,readingFrame=0;
function stopReadingEffects(){readingEffectsController?.abort();readingInView?.disconnect();readingResizeObserver?.disconnect();cancelAnimationFrame(readingFrame);document.querySelector('.reading-progress')?.remove();app.classList.remove('reader-mahatma','reader-crypto')}
function readingProgress(rect,headerBottom,viewportHeight){
 const distance=rect.height-(viewportHeight-headerBottom);
 return distance>1?Math.max(0,Math.min(1,(headerBottom-rect.top)/distance)):null;
}
function setupReadingEffects(content,book){
 app.classList.toggle('reader-crypto',book.id===65);if(book.kind!=='mahatma')return;
 app.classList.add('reader-mahatma');readingEffectsController=new AbortController();
 const signal=readingEffectsController.signal,bar=document.createElement('div');
 bar.className='reading-progress';bar.setAttribute('role','progressbar');bar.setAttribute('aria-label','Прогресс чтения письма');bar.setAttribute('aria-valuemin','0');bar.setAttribute('aria-valuemax','100');bar.innerHTML='<span></span>';document.body.append(bar);
 let pending=false;
 const header=document.querySelector('.site-header');
 const update=()=>{
  pending=false;if(!bar.isConnected)return;
  const bottom=header?.getBoundingClientRect().bottom||0;
  const progress=readingProgress(content.getBoundingClientRect(),bottom,innerHeight);
  bar.hidden=progress===null;
  bar.style.top=bottom+'px';bar.firstElementChild.style.transform='scaleX('+(progress??0)+')';
  bar.setAttribute('aria-valuenow',Math.round((progress??0)*100));
 };
 const schedule=()=>{if(!pending){pending=true;readingFrame=requestAnimationFrame(update)}};
 window.addEventListener('scroll',schedule,{signal,passive:true});window.addEventListener('resize',schedule,{signal});
 readingResizeObserver=new ResizeObserver(schedule);readingResizeObserver.observe(content);if(header)readingResizeObserver.observe(header);update();
}
