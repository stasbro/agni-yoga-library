/* Shared interface dates. Reading transcriptions opt out with data-verbatim. */
function formatDisplayDate(value){
 let text=String(value??'');if(text.includes('©'))return text;
 const months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
 text=text.replace(new RegExp('(\\d{1,2}\\s+(?:'+months.join('|')+')),\\s*((?:1[6-9]|20)\\d{2})','gi'),'$1 $2');
 text=text.replace(/(?<!\d)(\d{1,2})\.(\d{1,2})\.((?:1[6-9]|20)\d{2})(?:\s*г\.)?/g,(all,d,m,y)=>Number(m)>=1&&Number(m)<=12&&Number(d)>=1&&Number(d)<=31?`${Number(d)} ${months[Number(m)-1]} ${y} г.`:all);
 text=text.replace(/(?<!\d)((?:1[6-9]|20)\d{2})\s*[-–—]\s*((?:1[6-9]|20)\d{2})(?:\s*(?:год(?:ы|ов|ах|ами|а|у|ом)?|гг?\.?)(?![а-яё]))?/gi,'$1-$2 гг.');
 text=text.replace(/(?<!\d)((?:1[6-9]|20)\d{2})\s+год(?:а|у|ом)?(?![а-яё])/gi,'$1 г.');
 text=text.replace(/(?<!\d)(?:1[6-9]|20)\d{2}(?!\d)/g,(year,offset)=>{
  const before=text.slice(0,offset),after=text.slice(offset+year.length);
  return /^[-–]е(?![а-яё])/iu.test(after)||/^\s*(?:гг?\.|год)/u.test(after)||/^[-–—]\d{4}/.test(after)||/\d{4}[-–—]$/.test(before)||/№\s*$/.test(before)?year:year+' г.';
 });
 return text.replace(/г\.\s*[-–—]\s*(?=\d)/g,'г. – ').replace(/(гг?\.)\./g,'$1');
}
