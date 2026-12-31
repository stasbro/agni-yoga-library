"""Build one home fragment for both crawlable HTML and client navigation."""
import html
import re
import json
from pathlib import Path
from journal_content import journal_preview

ROOT = Path(__file__).resolve().parent


def render_home(catalog, routes):
    def url(book):
        route = routes[str(book['id'])]
        return 'books/' + route['slug'] + '/' + route['parts'][route['first']] + '/'

    def link(book, label):
        return f'<a href="{html.escape(url(book), quote=True)}" data-home-book="{book["id"]}"><span class="home-link-label">{label}</span></a>'

    def teaching_label(book):
        title = book['title']
        match = re.fullmatch(r'(.+)\. (\d{4})', title)
        if not match:
            return html.escape(title)
        name, year = match.groups()
        if book['id'] == 69:
            year = '1926'
        if book['id'] in (67, 68):
            volume = 'I' if book['id'] == 67 else 'II'
            return f'Листы сада Мория {volume}, <span class="home-book-edition">{html.escape(name)}, {year} г.</span>'
        return html.escape(name) + f', <span class="home-book-edition">{year} г.</span>'

    teaching = [b for b in catalog if not b['title'].startswith('Грани') and b.get('group') not in ('additional', 'mahatma', 'archive')]
    years = sorted((b for b in catalog if b['title'].startswith('Грани')), key=lambda b: b['title'][-4:])
    mahatma = [b for b in catalog if b.get('group') == 'mahatma']
    by_id = {b['id']: b for b in catalog}
    covers = {68: 29, 69: 30, 70: 32, 71: 33, 73: 34, 74: 35, 75: 36, 78: 37, 80: 38}
    cover_grid = ''.join(
        f'<div class="home-cover">'
        f'<img class="{"home-cover-white" if image in (36, 37, 38) else "home-cover-color"}" src="assets/figma-20261213/home-imgImage{image}.png" width="246" height="324" loading="lazy" decoding="async" alt="{html.escape(by_id[bid]["title"], quote=True)}">'
        + '</div>'
        for bid, image in covers.items()
    )
    grani_links = []
    for start, end in ((1951, 1958), (1958, 1965), (1965, 1972)):
        # Shared boundary years remain available in both adjacent ranges.
        links = ''.join(link(book, html.escape(book['title'][-4:]) + ' г.')
                        for book in years if start <= int(book['title'][-4:]) <= end)
        grani_links.append(
            f'<details class="home-year-range"><summary>{start} – {end} гг.'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary>'
            f'<div class="years">{links}</div></details>'
        )
    statistics=json.loads((ROOT/'dist/collection-index.json').read_text())['stats']
    books_count=sum(b.get('kind')!='archive-notebook' for b in catalog)
    notebooks_count=sum(b.get('kind')=='archive-notebook' for b in catalog)
    def counted(n,one,few,many):
        return str(n)+' '+(many if 11<=n%100<=14 else one if n%10==1 else few if 2<=n%10<=4 else many)
    values = {
        'library_statistics': counted(books_count,'книга','книги','книг')+', '+counted(notebooks_count,'Тетрадь','Тетради','Тетрадей')+' и '+counted(statistics['topics'],'тематическая подборка','тематические подборки','тематических подборок')+' Урусвати',
        'journal_preview': journal_preview(),
        'teaching_links': ''.join(link(b, teaching_label(b)) for b in teaching),
        'teaching_covers': cover_grid,
        'grani_links': ''.join(grani_links),
        'mahatma_links': ''.join(link(b, '«Чаша Востока», Том I, <span class="home-book-edition">1880–1884 гг.</span>' if b['id'] == 83 else html.escape(b.get('homeLabel') or b['title'])) for b in mahatma),
        'cryptograms_url': html.escape(url(by_id[65]), quote=True),
        'buddhism_url': html.escape(url(by_id[64]), quote=True),
        'leader_url': html.escape(url(by_id[41]), quote=True),
    }
    markup = (ROOT / 'templates/home.html').read_text()
    for key, value in values.items():
        markup = markup.replace('{{' + key + '}}', value)
    if re.search(r'{{[^}]+}}', markup):
        raise ValueError('Unresolved home template placeholder')
    def clickable_card(match):
        opening,content=match.groups()
        if 'home-journal' in opening:return match[0]
        title=re.search(r'<h2([^>]*)><a ([^>]*)>(.*?)</a></h2>',content,re.S)
        if not title:return match[0]
        content=content.replace(title[0],'<h2'+title[1]+'>'+title[3]+'</h2>',1)
        cut=min([content.find(marker) for marker in ['<div class="home-book-list','<div class="home-year-ranges','<a class="home-notebook-catalog-link'] if marker in content] or [len(content)])
        return opening+'<a class="home-card-link" '+title[2]+'>'+content[:cut]+'</a>'+content[cut:]+'</section>'
    return re.sub(r'(<section class="home-section[^"]*"[^>]*>)(.*?)</section>',clickable_card,markup,flags=re.S)
