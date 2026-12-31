"""Move explicitly marked editorial end notes into anchored display notes.

Source rows are immutable. Ambiguous anchors stay visible at the end of the page.
"""
import html
import re
from html.parser import HTMLParser


class Tokens(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.parts.append(['tag','<'+tag+''.join(' '+k+'="'+html.escape(v or '',quote=True)+'"' for k,v in attrs)+'>'])

    def handle_endtag(self, tag):
        self.parts.append(['tag','</'+tag+'>'])

    def handle_data(self, text):
        self.parts.append(['text',text])

    def text(self):
        return ''.join(value if kind=='text' else '\n' if value=='</p>' else '' for kind,value in self.parts)

    def render(self):
        return ''.join(html.escape(value,quote=False) if kind=='text' else value for kind,value in self.parts)


def plain(source):
    return Tokens(source).text().strip()


def anchor(body, marker, term, note_id):
    tokens=Tokens(body)
    candidates=[]
    for i,(kind,value) in enumerate(tokens.parts):
        if kind!='text':continue
        pattern=r'(?<!\*)'+re.escape(marker)+r'(?!\*)' if marker else r'(?<!\w)'+re.escape(term)+r'(?!\w)'
        for match in re.finditer(pattern,value):candidates.append((i,match.start(),match.end()))
    if len(candidates)!=1:return None,None
    i,start,end=candidates[0]
    # A definition belongs on its word if that word has a single, exact occurrence.
    word_candidates=[]
    if term:
        for j,(kind,value) in enumerate(tokens.parts):
            if kind=='text':
                word_candidates.extend((j,m.start(),m.end()) for m in re.finditer(r'(?<!\w)'+re.escape(term)+r'(?!\w)',value))
    label=term if term and len(word_candidates)==1 else 'Примечание '+(marker or 'к тексту')
    if marker and len(word_candidates)==1:
        value=tokens.parts[i][1];tokens.parts[i][1]=value[:start]+value[end:]
        j,start,end=word_candidates[0]
        if j==i:
            if start>=candidates[0][2]:start-=len(marker);end-=len(marker)
        i=j
    value=tokens.parts[i][1]
    replacement='<span class="docx-note-ref docx-note-inline docx-note-'+str(note_id)+'">'+html.escape(value[start:end],quote=False)+'</span>'
    tokens.parts[i:i+1]=[['text',value[:start]],['tag',replacement],['text',value[end:]]]
    return tokens.render(),label


def extract_inline_notes(source, row_index=0):
    paragraphs=list(re.finditer(r'<p\b[^>]*>.*?</p>',source,re.S))
    headings=[i for i,p in enumerate(paragraphs) if re.fullmatch(r'Примечани[ея](?: редактора)?[.:]?',plain(p[0]),re.I)]
    if not headings:return source,[]
    position=headings[-1];heading=paragraphs[position]
    tail=paragraphs[position+1:]
    if not tail:return source,[]
    # A mixed table or another structural block requires manual boundary review.
    previous=heading.end()
    for paragraph in tail:
        if source[previous:paragraph.start()].strip():return source,[]
        previous=paragraph.end()
    groups=[]
    for p in tail:
        value=plain(p[0]);match=re.match(r'^\s*(\*+)\s*',value)
        if match or not groups:groups.append({'marker':match[1] if match else '', 'parts':[]})
        groups[-1]['parts'].append(p[0])
    body=source[:heading.start()];notes=[];remaining=[]
    for ordinal,group in enumerate(groups):
        content=''.join(group['parts']);marker=group['marker'];value=plain(content)
        definition=re.match(r'^\s*\**\s*([А-ЯЁA-Z][^\n—–−:.]{0,64}?)\s+[—–−-]\s',value)
        term=definition[1].strip() if definition and len(definition[1].split())<=4 else ''
        if not marker and not term:
            remaining.append(content);continue
        note_id=1000000+row_index*1000+ordinal
        moved,label=anchor(body,marker,term,note_id)
        if moved is None:
            remaining.append(content);continue
        body=moved
        # Strip only the first editorial star, never stars or text inside its explanation.
        tokens=Tokens(content)
        if marker:
            for item in tokens.parts:
                if item[0]=='text' and item[1].strip():
                    item[1]=re.sub(r'^\s*'+re.escape(marker)+r'\s*','',item[1],count=1);break
        content=tokens.render()
        notes.append({'id':'docx-'+str(note_id),'label':label,'text':plain(content),'html':content,'numbered':False,'inline':True,'sourceMarker':marker,'verbatim':True})
    if not notes:return source,[]
    if remaining:body+=heading[0]+''.join(remaining)
    # Preserve anything after the final paragraph (for example a source table).
    body+=source[tail[-1].end():]
    return body,notes
