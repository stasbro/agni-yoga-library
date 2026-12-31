"""Build a reviewable pilot bundle from prepared public data, never from accounts."""
from html.parser import HTMLParser
from html import escape
from pathlib import Path
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if self.skipping:
            self.skipping += tag not in ('br', 'img')
        elif 'docx-note-ref' in dict(attrs).get('class', '').split():
            self.skipping = 1
        elif tag == 'br':
            self.parts.append(' ')

    def handle_endtag(self, tag):
        if self.skipping:
            self.skipping -= 1

    def handle_data(self, data):
        if not self.skipping:
            self.parts.append(data)


def visible_text(markup):
    parser = VisibleText()
    parser.feed(markup)
    return re.sub(r'\s+', ' ', ''.join(parser.parts)).strip()


class ImageAttributes(HTMLParser):
    def handle_starttag(self, tag, attrs):
        self.markup = '<' + tag + ''.join(' ' + key + '="' + escape(value or '', quote=True) + '"'
                                         for key, value in sorted(attrs)) + '>'


def canonical_image(match):
    parser = ImageAttributes()
    parser.feed(match[0])
    return parser.markup


def add_block_ids(markup, page_key):
    blocks = []
    parts = list(re.finditer(r'<p(?:\s[^>]*)?>.*?</p>', markup, re.S))
    residue = re.sub(r'<p(?:\s[^>]*)?>.*?</p>', '', markup, flags=re.S).strip()
    if residue:
        raise ValueError('Unexpected top-level markup in ' + page_key)
    safe_key = re.sub(r'[^a-zA-Z0-9-]', '-', page_key)
    result = []
    for index, match in enumerate(parts):
        block_id = f'ayl-{safe_key}-b{index+1}'
        html = re.sub(r'^<p', '<p id="' + block_id + '"', match[0], count=1)
        blocks.append({'id': block_id, 'html': html})
        result.append(html)
    return ''.join(result), blocks


def find_block(quote, blocks):
    target = re.sub(r'\s+', ' ', quote).strip()
    matches = [b['id'] for b in blocks if visible_text(b['html']) == target]
    return matches[0] if len(matches) == 1 else None


def prepare():
    dist = SOURCE / 'dist'
    catalog = json.loads((dist / 'catalog.json').read_text())
    book = next(b for b in catalog if b['id'] == 209)
    rows = json.loads((dist / 'data/209.json').read_text())
    routes = json.loads((dist / 'routes-manifest.json').read_text())['books']['209']
    topic = json.loads((dist / 'data/collections/569.json').read_text())
    pages = []
    blocks_by_row = {}
    for index, row in enumerate(rows):
        key = '209:' + routes['parts'][index]
        display = row.get('display', {})
        raw_html = display.get('html', row['html'])
        for asset in re.findall(r'<img[^>]+src="([^"]+)"', raw_html):
            if not re.fullmatch(r'assets/notebooks/images/188/[a-f0-9]+\.(?:jpeg|jpg|png)', asset):
                raise ValueError('Review image path: ' + asset)
            target = ROOT / 'wp-content/plugins/agni-library/assets' / Path(asset).name
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(dist / asset, target)
            raw_html = raw_html.replace('src="'+asset+'"', 'src="/wp-content/plugins/agni-library/assets/'+target.name+'"')
        # WordPress sorts image attributes. Do the same without changing their values.
        raw_html = re.sub(r'<img\b[^>]*>', canonical_image, raw_html)
        markup, blocks = add_block_ids(raw_html, key)
        blocks_by_row[index] = blocks
        pages.append({'key': key, 'title': row.get('displayTitle', row['title']),
                      'label': row.get('navLabel', ''), 'order': index,
                      'path': f"books/{routes['slug']}/{routes['parts'][index]}/",
                      'html': markup, 'notes': display.get('notes', row.get('notes', [])),
                      'source_hash': hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True).encode()).hexdigest()})
    refs = []
    for post in topic['posts']:
        for excerpt in post['excerpts']:
            if excerpt.get('bookId') != 209:
                raise ValueError('Pilot collection requires a different book')
            block_id = find_block(excerpt.get('plainText', excerpt['text']), blocks_by_row[excerpt['row']])
            if not block_id:
                raise ValueError('Quote is not a unique complete paragraph; needs editorial review')
            refs.append({'page_key': pages[excerpt['row']]['key'], 'block_id': block_id,
                         'source_path': excerpt['path'], 'legacy_post': post['id']})
    article = next(a for a in json.loads((SOURCE / 'journal_articles.json').read_text())
                   if a['slug'] == 'blavatskaya-ob-uchenichestve')
    article_html = ''.join('<!-- wp:paragraph --><p>' + escape(p) + '</p><!-- /wp:paragraph -->'
                           for p in article['paragraphs'])
    for text in [article.get('source', ''), article.get('date', '')]:
        if text:
            article_html += '<!-- wp:paragraph --><p>' + escape(text) + '</p><!-- /wp:paragraph -->'
    bundle = {'version': 1, 'book': {'key': '209', 'slug': routes['slug'],
              'title': book['title'], 'description': book['archive']['description'],
              'archive': book['archive']}, 'pages': pages,
              'collection': {'key': topic['id'], 'title': topic['name'], 'refs': refs},
              'article': {'key': article['slug'], 'title': article['title'],
                          'author': article['author'], 'html': article_html}}
    out = ROOT / 'runtime/import'
    out.mkdir(exist_ok=True)
    (out / 'pilot.json').write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + '\n')
    assets = ROOT / 'wp-content/plugins/agni-library/assets'
    assets.mkdir(exist_ok=True)
    for name in ('agipo_regular.otf', 'pt-serif-regular.ttf', 'PT-Serif-OFL.txt'):
        shutil.copy2(dist / 'assets/fonts' / name, assets / name)
    shutil.copy2(dist / 'notebook-colors.css', assets / 'notebook-colors.css')
    print(json.dumps({'pages': len(pages), 'notes': sum(len(p['notes']) for p in pages),
                      'references': len(refs), 'article_paragraphs': len(article['paragraphs'])}, ensure_ascii=False))
    return bundle


if __name__ == '__main__':
    prepare()
