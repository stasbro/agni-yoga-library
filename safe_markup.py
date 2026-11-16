"""Allow only the markup used by imported reading texts, never executable attributes."""
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

TAGS = {'p', 'br', 'hr', 'strong', 'b', 'em', 'i', 'u', 'blockquote', 'section', 'span', 'a', 'ul', 'ol', 'li', 'h2', 'h3', 'h4', 'div','table','tbody','tr','td','th'}
CLASSES = {'verse', 'notebook-rule', 'excerpt-omission', 'favorite-excerpt-part', 'favorite-excerpt-source', 'docx-red', 'docx-blue', 'docx-indigo', 'source-spread', 'docx-note-ref','docx-note-number','source-table'}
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
        classes = [c for c in (values.get('class') or '').split() if c in CLASSES or re.fullmatch(r"docx-note-\d+",c)]
        if classes:
            safe += ' class="' + ' '.join(classes) + '"'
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
        if tag in TAGS and tag not in {'br', 'hr'}:
            self.output.append('</' + tag + '>')

    def handle_data(self, text):
        if not self.blocked:
            self.output.append(escape(text, quote=False))


def safe_reading_html(source):
    parser = ReadingMarkup()
    parser.feed(source)
    parser.close()
    return ''.join(parser.output)
