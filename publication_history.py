"""Render the supplied publication history, preserving its wording and sources."""
import html
import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / 'content/notebook-publication-history.md'
INLINE = re.compile(r'\[([^\]]+)\]\((https?://[^\s)]+)\)|\*\*([^*]+)\*\*|\*([^*\n]+)\*')


def inline(text):
    parts = []
    offset = 0
    for match in INLINE.finditer(text):
        parts.append(html.escape(text[offset:match.start()]))
        label, url, strong, emphasis = match.groups()
        if url:
            parts.append(f'<a class="editorial-link" href="{html.escape(url, quote=True)}">{inline(label)}</a>')
        else:
            tag = 'strong' if strong is not None else 'em'
            parts.append(f'<{tag}>{html.escape(strong if strong is not None else emphasis)}</{tag}>')
        offset = match.end()
    parts.append(html.escape(text[offset:]))
    return ''.join(parts)


def publication_history_page():
    parts = []
    for block in re.split(r'\n\s*\n', SOURCE.read_text().strip()):
        heading = re.fullmatch(r'(#{1,3}) (.+)', block)
        lines = block.splitlines()
        if heading:
            level = len(heading[1])
            parts.append(f'<h{level}>{inline(heading[2])}</h{level}>')
        elif all(re.match(r'\d+\. ', line) for line in lines):
            start = int(lines[0].split('.')[0])
            parts.append(f'<ol start="{start}">'+''.join('<li>'+inline(re.sub(r'^\d+\. ', '', line))+'</li>' for line in lines)+'</ol>')
        elif all(line.startswith('- ') for line in lines):
            parts.append('<ul>'+''.join('<li>'+inline(line[2:])+'</li>' for line in lines)+'</ul>')
        else:
            parts.append('<p>'+inline(' '.join(lines))+'</p>')
    return '<article class="publication-history-copy" data-verbatim>'+''.join(parts)+'</article>'
