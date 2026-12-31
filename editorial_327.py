"""A conservative display edition of spread 3; imported DOCX data stays immutable."""
import copy
import re
from html.parser import HTMLParser

HANDBOOK = 'https://editors.tsu.ru/e-lib/Справочник%20издателя%20и%20автора..pdf'

def editorial_327(row):
    after = {'html': row['html'], 'notes': copy.deepcopy(row['notes'])}
    source = after['html']
    # Keep brackets, dates, restored letter groups, quote marks and note anchors.
    for prefix in ('[06.03.1934. Беседы с Учителем].', '[Надземное, 876].'):
        assert prefix in source
        source = source.replace(prefix, '<span class="source-reference">'+prefix+'</span>', 1)
    heading = '<p><span class="docx-indigo">[Выписки'
    assert heading in source
    source = source.replace(heading, '<p class="source-editorial-heading"><span class="docx-indigo">[Выписки', 1)
    comment = re.search(r' //Из книги: (.*?)//</p>', source)
    assert comment, 'Expected editorial insertion from DOCX'
    source = source[:comment.start()] + '</p><p class="source-editorial-comment">' + comment.group(0)[1:] + source[comment.end():]
    after['html'] = source.replace(' – ', ' — ').replace(' − ', ' — ')
    # A note about a whole sentence precedes its full stop; IDs and order stay stable.
    after['html'] = re.sub(r'\.(<span class="docx-note-ref docx-note-number docx-note-(?:2|3|6)">\d+</span>)', r'\1.', after['html'])
    for note in after['notes']:
        if note['id'] == 'docx-1':
            for field in ('text', 'html'):
                note[field] = note[field].replace('Е.И.Рерих', 'Е.\u00a0И.\u00a0Рерих').replace('А.И.Клизовскому', 'А.\u00a0И.\u00a0Клизовскому').replace(' – ', ' — ')
        if note['id'] in ('docx-2', 'docx-3', 'docx-4', 'docx-6'):
            note['caption'] = 'Английский текст в автографе'
            marker = 'Англ. в рукописи: '
            assert marker in note['html']
            note['html'] = note['html'].replace(marker, '<span class="source-note-label">Англ. в рукописи:</span><span class="source-original">', 1).replace('</p>', '</span></p>', 1)
    return {
        'after': after,
        'changes': [
            {'before': 'Номера сносок в прямоугольных кнопках на строке', 'after': 'Надстрочные номера сносок; знаки 2, 3 и 6 перед точкой', 'reason': 'Номера оформлены на верхней линии (§ 12.6.2). Клик, клавиатура, номера и прежние привязки сохранены; знаки к законченным предложениям перенесены перед точкой.'},
            {'before': 'Е.И.Рерих; А.И.Клизовскому', 'after': 'Е. И. Рерих; А. И. Клизовскому', 'reason': 'Пробелы между инициалами и фамилией сделаны неразрывными.'},
            {'before': 'Сформированный и мёртвый − синонимы.', 'after': 'Сформированный и мёртвый — синонимы.', 'reason': 'Математический минус заменён типографским тире; слова сохранены.'},
            {'before': 'Слово – Женщина и народ! – Св[ами] В[ивекананда].]', 'after': 'Слово — Женщина и народ! — Св[ами] В[ивекананда].]', 'reason': 'Унифицировано начертание тире. Все скобки источника сохранены, включая спорную закрывающую скобку.'},
            {'before': 'Афоризм и //Из книги…// в одном абзаце', 'after': 'Афоризм и отдельный блок редакторской вставки', 'reason': 'Служебный текст отделён размером и отступами, без приписывания авторского курсива (§§ 12.3.4, 12.6.3). Текст и знаки // сохранены.'},
            {'before': 'Ссылки [06.03.1934…] и [Надземное, 876] внутри абзацев', 'after': 'Те же ссылки отдельными строками перед своими фрагментами', 'reason': 'Дата, название и номер не изменены; уточнения и восстановленные части слов оставлены в скобках (§§ 12.2.5, 12.5.1).'},
            {'before': 'Помета и английский оригинал в одной строке примечания', 'after': 'Помета и английский оригинал различаются оформлением', 'reason': 'Сохранены все шесть примечаний, их номера, привязки и английский текст (§§ 12.2.3, 12.6.2–12.6.3).'},
        ],
        'preserved': 'Слова, порядок фрагментов, числовые даты, прописные буквы, английские цитаты, восстановленные части слов и все скобки сохранены. Незаконченное предложение продолжено на следующем развороте; многоточие не добавлено.',
        'handbook': HANDBOOK,
    }

class PlainMarkup(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []; self.note_depth = 0
    def handle_starttag(self, tag, attrs):
        if self.note_depth and tag not in ('br','hr','img'): self.note_depth += 1
        elif 'docx-note-number' in dict(attrs).get('class','').split(): self.note_depth = 1
    def handle_endtag(self, tag):
        if self.note_depth: self.note_depth -= 1
        if tag in ('p','td','div'): self.parts.append('\n')
    def handle_data(self, text):
        if not self.note_depth: self.parts.append(text)

def canonical_markup(source):
    source = re.sub(r'<span class="docx-note-ref[^\"]*">\d+</span>', '', source)
    parser = PlainMarkup(); parser.feed(source)
    plain=re.sub(r'(?<!\S)-(?=\s)','—',''.join(parser.parts))
    return re.sub(r'\s+', '', plain).replace('–', '—').replace('−', '—').translate(str.maketrans({c:'"' for c in '«»„“”'}))

