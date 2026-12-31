"""Standalone library sections reuse the exact home content and book links."""
import re
from html.parser import HTMLParser
from home_content import render_home

LIBRARY_SECTIONS={
    'grani': ('Грани Агни Йоги','home-grani'),
    'agni-yoga': ('Агни Йога','home-teaching'),
    'mahatma': ('Письма Махатм','home-mahatma'),
}


class SectionFinder(HTMLParser):
    def __init__(self,source,css_class):
        super().__init__();self.source=source;self.css_class=css_class;self.start=None;self.end=None;self.depth=0
        self.lines=source.splitlines(keepends=True);self.feed(source)

    def source_offset(self):
        line,column=self.getpos();return sum(len(line) for line in self.lines[:line-1])+column

    def handle_starttag(self,tag,attrs):
        if tag!='section':return
        if self.depth:self.depth+=1
        elif self.css_class in dict(attrs).get('class','').split():self.start=self.source_offset();self.depth=1

    def handle_endtag(self,tag):
        if tag=='section' and self.depth:
            self.depth-=1
            if not self.depth:self.end=self.source_offset()+len('</section>')


def render_library_section(catalog,routes,key):
    title,css_class=LIBRARY_SECTIONS[key]
    source=render_home(catalog,routes);parser=SectionFinder(source,css_class)
    if parser.start is None or parser.end is None:raise ValueError('Missing home section '+css_class)
    content=source[parser.start:parser.end]
    content=content.replace('<section ',f'<section data-library-section="{key}" ',1)
    content=re.sub(r'<h2\b([^>]*)>(.*?)</h2>',r'<h1\1>\2</h1>',content,count=1,flags=re.S)
    heading=re.search(r'<h1\b[^>]*>.*?</h1>',content,re.S).group(0)
    intro=block(content,'home-section-intro')
    copy=block(content,'home-copy')
    if key=='mahatma':
        intro=intro.replace('</p>', ' '+re.sub('<[^>]*>','',copy)+'</p>')
        body=intro+block(content,'home-book-list')
    elif key=='grani':
        body=intro+copy+block(content,'home-year-ranges')
    else:
        intro='<p class="home-section-intro">Агни Йога, или Живая Этика, — учение, переданное Еленой и Николаем Рерихами от духовного Учителя Махатмы Мории в период с 1924 по 1938 год.</p>'
        copy='<div class="home-copy"><p>Книги составляют единое Учение, посвящённое духовному развитию человека, нравственному совершенствованию и его месту в жизни Вселенной.</p>'+re.search(r'<p>.*?</p>',copy,re.S).group(0)+'<p>В библиотеке собраны книги основного корпуса Учения, подготовленные в удобном для чтения и исследовательской работы формате.</p></div>'
        body=intro+block(content,'home-book-list')+block(content,'home-figure')+copy
    return '<section data-library-section="'+key+'" class="library-section '+css_class+'">'+heading+body+'</section>'


def block(source,css_class):
    match=re.search(r'<(\w+)\b[^>]*class="[^"\n]*\b'+re.escape(css_class)+r'\b[^"\n]*"[^>]*>',source)
    if not match:raise ValueError('Missing shared block '+css_class)
    tag=match[1];depth=1
    for token in re.finditer(r'</?'+tag+r'\b[^>]*>',source[match.end():]):
        depth+=-1 if token[0].startswith('</') else 1
        if depth==0:return source[match.start():match.end()+token.end()]
    raise ValueError('Unclosed shared block '+css_class)
