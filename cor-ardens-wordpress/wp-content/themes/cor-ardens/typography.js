/* Shared interface dates. Reading transcriptions opt out with data-verbatim. */
function formatDisplayDate(value){
 let text=String(value??'');if(text.includes('©'))return text;
 const months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
 text=text.replace(new RegExp('(\\d{1,2}\\s+(?:'+months.join('|')+')),\\s*((?:1[6-9]|20)\\d{2})','gi'),'$1 $2');
 text=text.replace(/(?<!\d)(\d{1,2})\.(\d{1,2})\.((?:1[6-9]|20)\d{2})(?:\s*г\.)?/g,(all,d,m,y)=>Number(m)>=1&&Number(m)<=12&&Number(d)>=1&&Number(d)<=31?`${Number(d)} ${months[Number(m)-1]} ${y} г.`:all);
 text=text.replace(/(?<!\d)((?:1[6-9]|20)\d{2})\s*[-–—]\s*((?:1[6-9]|20)\d{2})\s*(?:год(?:ы|ов|ах|ами|а|у|ом)?|гг?\.)(?![а-яё])/gi,'$1-$2 гг.');
 text=text.replace(/(?<!\d)((?:1[6-9]|20)\d{2})\s+год(?:а|у|ом)?(?![а-яё])/gi,'$1 г.');
 return text.replace(/г\.\s*[-–—]\s*(?=\d)/g,'г. – ').replace(/(гг?\.)\./g,'$1');
}

function noDanglingWords(text){for(let i=0;i<3;i++)text=text.replace(/(^|[\s(«„])((?:а|и|но|да|не|ни|в|во|на|к|ко|с|со|у|о|об|обо|от|ото|до|по|из|изо|за|под|подо|над|надо|при|про|для|без|безо|через|между|или|либо|что|как|чтобы|если|то|же|ли|бы|ведь))[ \t]+(?=\S)/gi,'$1$2\u00a0');return text}
function typeset(root){const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);for(const node of nodes){if(node.parentElement?.closest('script,style,svg,input,textarea,option,[contenteditable],[data-verbatim]'))continue;const text=noDanglingWords(formatDisplayDate(node.nodeValue).replace(/"([^"\n]+)"/g,'«$1»').replace(/\.\.\./g,'…').replace(/ ([–-]) /g,' — '));if(text!==node.nodeValue)node.nodeValue=text}}
new MutationObserver(records=>{for(const record of records){if(record.type==='characterData'){if(record.target.parentElement)typeset(record.target.parentElement)}else for(const node of record.addedNodes){if(node.nodeType===1)typeset(node);else if(node.nodeType===3&&node.parentElement)typeset(node.parentElement)}}}).observe(document.body,{subtree:true,childList:true,characterData:true});typeset(document.body);
