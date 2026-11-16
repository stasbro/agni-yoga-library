/* Stable reading links and contextual quotation navigation. */
function readingLink(item){return libraryURL(item.hash||libraryHash()).href}
function readingTokens(text){return [...text.matchAll(/[А-Яа-яЁёA-Za-z0-9]+(?:\[[А-Яа-яЁёA-Za-z0-9]+\][А-Яа-яЁёA-Za-z0-9]*)*/g)].map(m=>({word:m[0].replace(/[\[\]]/g,'').toLocaleLowerCase('ru').replace(/ё/g,'е'),start:m.index,end:m.index+m[0].length}))}
function quotationRanges(text,quotes){
 const source=readingTokens(text),ranges=[];
 for(const quote of quotes){const q=readingTokens(quote);const size=Math.min(6,q.length);if(size<4)continue;const index=new Map();
  for(let i=0;i<=q.length-size;i++){const key=q.slice(i,i+size).map(t=>t.word).join(' ');if(!index.has(key))index.set(key,[]);index.get(key).push(i)}
  for(let i=0;i<=source.length-size;i++){const starts=index.get(source.slice(i,i+size).map(t=>t.word).join(' '));if(!starts)continue;let longest=size;
   for(const start of starts){let n=size;while(i+n<source.length&&start+n<q.length&&source[i+n].word===q[start+n].word)n++;longest=Math.max(longest,n)}
   ranges.push([source[i].start,source[i+longest-1].end]);i+=longest-1;
  }
 }
 ranges.sort((a,b)=>a[0]-b[0]);const merged=[];for(const range of ranges){const last=merged.at(-1);if(last&&range[0]<=last[1])last[1]=Math.max(last[1],range[1]);else merged.push([...range])}return merged;
}
function highlightQuotation(container,quotes){
 const walker=document.createTreeWalker(container,NodeFilter.SHOW_TEXT),nodes=[];let node,text='';
 while(node=walker.nextNode()){if(node.parentElement.closest('[data-verbatim],script,style'))continue;nodes.push({node,start:text.length,end:text.length+node.textContent.length});text+=node.textContent+'\n'}
 const ranges=quotationRanges(text,quotes);for(const part of nodes){const hits=ranges.map(([a,b])=>[Math.max(a,part.start)-part.start,Math.min(b,part.end)-part.start]).filter(([a,b])=>b>a);if(!hits.length)continue;const fragment=document.createDocumentFragment();let cursor=0;for(const [a,b] of hits){fragment.append(document.createTextNode(part.node.textContent.slice(cursor,a)));const mark=document.createElement('mark');mark.className='source-match';mark.textContent=part.node.textContent.slice(a,b);fragment.append(mark);cursor=b}fragment.append(document.createTextNode(part.node.textContent.slice(cursor)));part.node.replaceWith(fragment)}
 return container.querySelector('.source-match');
}
function focusReadingTarget(element,highlight=false){if(!element)return;element.scrollIntoView({block:'start',behavior:'instant'});if(highlight)element.classList.add('arrival-highlight')}
