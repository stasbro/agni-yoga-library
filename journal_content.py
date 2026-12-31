"""Journal pages and the shared home preview, based on the supplied Figma copy."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLE = json.loads((ROOT / 'journal_article.json').read_text())
ARTICLE_PATH = 'journal/' + ARTICLE['slug'] + '/'
ARTICLES = {row['slug']:row for row in [ARTICLE]+json.loads((ROOT/'journal_articles.json').read_text())}
CARDS = [
    ('Махатмы о России и Западе', 'Подборка Владимирова, в которой Махатмы говорят о России, Западе и будущем мира.', '76', 'russia', 'worlds/international-politics/page/1/'),
    ('«Живой Усопший» о войне и любви', 'О войне и любви, внутренней борьбе и вере в будущее мира. Отрывок из «Живого Усопшего», май 1915 года.', '72', 'living', 'journal/zhivoy-usopshiy-o-voyne-i-lyubvi/'),
    (ARTICLE['title'], 'Елена Блаватская описывает путь к Багхским пещерам, древние храмы и впечатления от путешествия по Индии.', '77', 'meeting', ARTICLE_PATH),
    ('Блаватская об ученичестве', 'Вступление на путь ученичества становится испытанием нравственной стойкости. Отрывок из статьи «Чела и светские ученики».', '74', 'discipleship', 'journal/blavatskaya-ob-uchenichestve/'),
]


def journal_actions():
    return '<nav class="journal-actions" aria-label="Журнал и новости"><a class="information-button" href="journal/">Все статьи</a><div><a class="information-button" href="https://t.me/agniyogaplace" target="_blank" rel="noopener">@телеграм</a><button class="information-button" type="button" data-newsletter-open>Рассылка</button></div></nav>'


def journal_cards():
    cards = []
    for title, description, image, theme, url in CARDS:
        visual = f'<figure class="journal-visual journal-{theme}"><img src="assets/figma-20261213/home-imgImage{image}.png" alt="{escape(title,quote=True)}" loading="lazy"></figure>'
        heading = f'<h3>{escape(title)}</h3>'
        body=visual+heading+f'<p>{escape(description)}</p>'
        if url:body=f'<a class="journal-card-link" href="{url}">'+body+'</a>'
        cards.append('<article>'+body+'</article>')
    return '<div class="home-journal-grid">' + ''.join(cards) + '</div>'


def journal_preview():
    return '<section class="home-section home-journal" id="home-journal"><h2><a href="journal/">Журнал</a></h2><p class="home-section-intro">Книги и статьи, помогающие глубже познакомиться с Учением и его культурно-философским контекстом.</p>' + journal_cards() + journal_actions() + '</section>'


def journal_page():
    return '<header class="journal-heading"><h1>Журнал</h1><p>Книги и статьи, помогающие глубже познакомиться с Учением и его культурно-философским контекстом.</p></header>' + journal_cards() + journal_actions()


def journal_article(slug=None):
    article=ARTICLES[slug or ARTICLE['slug']]
    if article is not ARTICLE:
        content='<article data-journal-article><header class="journal-article-heading"><h1>'+escape(article['title'])+'</h1><p><span>'+escape(article['author'])+'</span></p></header>'
        if article.get('subtitle'):content+='<h2 class="journal-article-subtitle">'+escape(article['subtitle'])+'</h2>'
        content+='<div data-verbatim>'+''.join('<p class="journal-article-text">'+escape(p)+'</p>' for p in article['paragraphs'])+'</div>'
        for key in ['source','date']:
            if article.get(key):content+='<p class="journal-article-source">'+escape(article[key])+'</p>'
        return content+journal_actions()+'</article>'
    content = '<article data-journal-article><header class="journal-article-heading"><h1>' + escape(ARTICLE['title']) + '</h1><p><span>' + escape(ARTICLE['author']) + '</span><time datetime="2026-12-12">' + escape(ARTICLE['date']) + '</time></p></header>'
    for index, (text, caption) in enumerate(zip(ARTICLE['paragraphs'], ARTICLE['captions'])):
        image = 82 + index
        content += f'<figure><img src="assets/figma-20261213/article-imgImage{image}.png" alt="{escape(caption,quote=True)}"'+ (' loading="lazy"' if index else '') + f'><figcaption>{escape(caption)}</figcaption></figure><p class="journal-article-text">{escape(text)}</p>'
    return content + journal_actions() + '</article>'
