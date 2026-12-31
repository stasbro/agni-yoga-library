"""Allow only the markup used by imported reading texts, never executable attributes."""
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

TAGS = {'p', 'br', 'hr', 'strong', 'b', 'em', 'i', 'u', 'blockquote', 'section', 'span', 'a', 'ul', 'ol', 'li', 'h2', 'h3', 'h4', 'div','table','tbody','tr','td','th','img'}
CLASSES = {'verse', 'notebook-rule', 'excerpt-omission', 'favorite-excerpt-part', 'favorite-excerpt-source', 'source-reference','source-editorial-heading','source-editorial-comment','source-note-label','source-original','source-bracket','source-editorial-inline','source-subscript','source-superscript','source-image','docx-note-inline','docx-strike','docx-cyan','docx-navy','docx-gray','docx-deep-blue','docx-ink','docx-red', 'docx-blue', 'docx-indigo', 'source-spread', 'docx-note-ref','docx-note-number','source-table'}
BLOCKED = {'script', 'style', 'iframe', 'object', 'svg', 'math', 'template'}

class ReadingMarkup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.blocked = []

    def handle_starttag(self, tag, attrs):
        if self.blocked:
            if tag in BLOCKED:
                self.blocked.append(tag)
            return
        if tag in BLOCKED:
            self.blocked.append(tag)
            return
        if tag not in TAGS:
            return
        values = dict(attrs)
        safe = ''
        classes = [c for c in (values.get('class') or '').split() if c in CLASSES or re.fullmatch(r"docx-note-\d+|docx-color-[0-9a-f]{6}",c)]
        if classes:
            safe += ' class="' + ' '.join(classes) + '"'
        src = values.get('src') or ''
        if tag == 'img' and re.fullmatch(r'assets/notebooks/images/[0-9а-я.]+/[0-9a-f]{20}\.(?:png|jpe?g|gif|webp)', src):
            safe += ' src="'+escape(src,quote=True)+'" alt="'+escape(values.get('alt') or '',quote=True)+'" loading="lazy"'
        href = values.get('href') or ''
        if tag == 'a' and href and not any(ord(c) <= 32 or ord(c) == 127 for c in href) and '\\' not in href:
            try:
                url = urlsplit(href)
                if url.scheme in ('http', 'https') or not url.scheme and not href.startswith('//'):
                    safe += ' href="' + escape(href, quote=True) + '" rel="noopener noreferrer"'
            except ValueError:
                pass
        self.output.append('<' + tag + safe + '>')

    def handle_endtag(self, tag):
        if self.blocked:
            if tag == self.blocked[-1]:
                self.blocked.pop()
            return
        if tag in TAGS and tag not in {'br', 'hr', 'img'}:
            self.output.append('</' + tag + '>')

    def handle_data(self, text):
        if not self.blocked:
            self.output.append(escape(text, quote=False))


def safe_reading_html(source):
    parser = ReadingMarkup()
    parser.feed(source)
    parser.close()
    return ''.join(parser.output)
