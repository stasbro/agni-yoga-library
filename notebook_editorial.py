"""Display typography only. Imported words, note IDs and source order remain intact."""
import copy
import html
import re
from html.parser import HTMLParser
from editorial_327 import editorial_327
from notebook_annotations import extract_inline_notes

EDITORIAL_NOTES=[
 'Вставки в тексте курсивом, в том числе взятые в круглые скобки, являются комментариями или дополнением Е.\u00a0И.\u00a0Рерих; некоторые из таких дополнений или пометок Е.\u00a0И.\u00a0Рерих в оригинале выполнены чернилами красного цвета.',
 'Примечания и дополнения, выражающие нашу точку зрения, отмечены – А.В. Дополнения или вставки, с очевидностью и бесспорностью следующие из контекста, взяты в квадратные скобки, а выражающие наше мнение, взяты в наклонные скобки.'
]


def typography(text):
    text = re.sub(r'\b([А-ЯЁ])\.\s*([А-ЯЁ])\.\s*(?=[А-ЯЁ][а-яё])', lambda m: m[1]+'.\u00a0'+m[2]+'.\u00a0', text)
    text = re.sub(r'(?<!\w)(№|с\.|стр\.|т\.|ч\.)[ \t]+(?=\d)', lambda m: m[1]+'\u00a0', text)
    text = re.sub(r'(?<!\w)([ВвКкСсУуОоАаИи]|[Нн]а|[Пп]о|[Ии]з|[Оо]т|[Дд]о|[Зз]а|[Нн]е|[Нн]о|[Сс]о|[Оо]б)[ \t]+(?=\S)',lambda m:m[1]+'\u00a0',text)
    text = re.sub(r'(?<=[\w»”])[ \t]+—[ \t]+','\u00a0— ',text)
    return text


class DisplayMarkup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens = []
        self.plain = ''

    def handle_starttag(self, tag, attrs):
        self.tokens.append(('tag', '<'+tag+''.join(' '+k+'="'+html.escape(v or '', quote=True)+'"' for k,v in attrs)+'>'))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.tokens.append(('tag', '</'+tag+'>'))
        if tag in ('p','td','h2','h3','div'):
            self.tokens.append(('boundary','\n')); self.plain += '\n'

    def handle_data(self, value):
        value = typography(value)
        self.tokens.append(('data', value)); self.plain += value

    def render(self):
        # Pair quotes across Word runs, changing only quotations containing Russian text.
        replacements={}
        for match in re.finditer(r'(?<=\s)[—–−-](?=\s)',self.plain):
            before=re.sub(r'[^\S\n]+$','',self.plain[:match.start()])
            after=self.plain[match.end():].lstrip()
            # Keep numeric date ranges exactly as transcribed.
            if before.rstrip()[-1:].isdigit() and after[:1].isdigit():continue
            replacements[match.start()]='—'
            if before and not before.endswith('\n'):
                start=len(before)
                replacements[start]='\u00a0'
                for offset in range(start+1,match.start()):replacements[offset]=''
        # Word often separates a preposition or its following space into another run.
        for match in re.finditer(r'(?<!\w)(?:[ВвКкСсУуОоАаИи]|[Нн]а|[Пп]о|[Ии]з|[Оо]т|[Дд]о|[Зз]а|[Нн]е|[Нн]о|[Сс]о|[Оо]б)([ \t]+)(?=\S)',self.plain):
            replacements[match.start(1)]='\u00a0'
            for offset in range(match.start(1)+1,match.end(1)):replacements[offset]=''
        for match in re.finditer(r'"([^"\n]+)"',self.plain):
            if re.search('[А-Яа-яЁё]',match[1]):
                prefix=self.plain[:match.start()]
                nested=prefix.count('«')>prefix.count('»')
                replacements[match.start()]='„' if nested else '«'
                replacements[match.end()-1]='“' if nested else '»'
        ranges=[]; stack=[]
        for i,char in enumerate(self.plain):
            if char=='[': stack.append(i)
            elif char==']':
                start=stack.pop() if stack else i
                ranges.append((start,i+1,'source-bracket'))
        # Unclosed source brackets never tint the rest of a book or invent a closing sign.
        for start in stack:
            end=self.plain.find('\n',start)
            ranges.append((start,len(self.plain) if end<0 else end,'source-bracket'))
        ranges += [(m.start(),m.end(),'source-editorial-inline') for m in re.finditer(r'(?<![:/])//[^\n]*?//',self.plain)]
        events={}
        for start,end,cls in ranges:
            events.setdefault(start,[]).append((cls,1));events.setdefault(end,[]).append((cls,-1))
        active={}; offset=0; output=[]
        for kind,value in self.tokens:
            if kind=='tag': output.append(value);continue
            chunks=[]; last=None
            for char in value:
                for cls,delta in events.get(offset,[]):active[cls]=active.get(cls,0)+delta
                classes=' '.join(sorted(k for k,v in active.items() if v>0))
                if kind=='data':
                    if classes!=last:
                        if last:chunks.append('</span>')
                        if classes:chunks.append('<span class="'+classes+'">')
                        last=classes
                    chunks.append(html.escape(replacements.get(offset,char),quote=False))
                offset+=1
            if last:chunks.append('</span>')
            output.extend(chunks)
        return ''.join(output)


def format_notebook_markup(source):
    parser=DisplayMarkup();parser.feed(source);parser.close();return parser.render()


def notebook_display(row, book_id=None, index=None):
    source=editorial_327(row)['after'] if book_id==85 and index==2 else row
    body,inline=extract_inline_notes(source.get('html',''),index or 0)
    notes=copy.deepcopy(source.get('notes',[]))+inline
    for note in notes:
        markup=note.get('html') or '<p>'+html.escape(note.get('text',''))+'</p>'
        if re.match(r'^<p>\s*Англ\. в рукописи: ',markup) and 'source-note-label' not in markup:
            markup=markup.replace('Англ. в рукописи: ', '<span class="source-note-label">Англ. в рукописи:</span><span class="source-original">',1).replace('</p>','</span></p>',1)
            note['caption']='Английский текст источника'
        note['html']=format_notebook_markup(markup)
        note['verbatim']=True
    return {'html':format_notebook_markup(body), 'notes':notes,'inlineMoved':len(inline)}
