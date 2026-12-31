"""Server-rendered counterpart of the shared notebook description card."""
from html import escape
from display_dates import display_date
from notebook_editorial import EDITORIAL_NOTES


def notebook_card(book,read_url=None):
    a=book['archive'];e=lambda value:escape(str(value),quote=True)
    number=e(a['archiveNumber']);title='Тетрадь № '+number
    if read_url:title='<a href="'+e(read_url)+'">'+title+'</a>'
    date='1929–1930; 1934 · датировка по имени исходного файла' if a['archiveNumber']=='327' else a['date']
    variable='<div class="archive-variable"><p class="archive-date">'+e(display_date(date))+'</p><p class="archive-description">'+e(a['description'])+'</p>'
    if a.get('sourceNotice'):variable+='<p class="archive-source-notice">'+e(a['sourceNotice'])+'</p>'
    variable+='</div>'
    tags='<div class="archive-tags"><span>Московский корпус</span><span>'+e(a.get('sourceType') or 'Автограф')+'</span><span>'+e(a.get('extent') or str(a['spreads'])+' разворотов')+'</span></div>'
    external='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg>'
    download='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-4-4 4 4 4-4M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/></svg>'
    links='<div class="archive-links"><a href="'+e(a['pdf'])+'" target="_blank" rel="noopener noreferrer">Скан-копия в музее Востока'+external+'</a><a href="'+e(a['docx'])+'" download>Скачать документ .docx'+download+'</a><a href="'+e(a.get('forum') or 'urusvati/')+'" target="_blank" rel="noopener noreferrer">'+('На форуме' if a.get('forum') else 'Каталог тетрадей')+external+'</a></div>'
    editorial='<div class="archive-editorial">'+''.join('<p>'+e(text).replace('– А.В.','<em>– А.В.</em>')+'</p>' for text in EDITORIAL_NOTES)+'</div>'
    credit='<p class="archive-credit">'+e(a['transcription'])+'. Редакция: '+e(a['editor'])+', '+e(display_date(a['edition']).rstrip('.'))+'.</p>'
    return '<article class="archive-notebook-card archive-spread-card" data-notebook="'+number+'"><div class="archive-card-content"><h3>'+title+'</h3>'+variable+tags+links+editorial+credit+'</div></article>'


def notebook_details(book,card):
    return '<details class="archive-reader-info archive-reader-info-327" data-expanded="false"><summary><span class="archive-info-toggle" aria-hidden="true"><span class="archive-info-dots"><i></i><i></i><i></i></span><svg class="archive-info-cross" viewBox="0 0 24 24"><path d="m5 5 14 14M5 19 19 5"/></svg></span><span>О тетради</span></summary>'+card+'</details>'
