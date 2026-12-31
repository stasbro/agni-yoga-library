"""Public notebook catalogue: source dates stay distinct from uncertain dating."""
import html
import json
import re
from pathlib import Path
from display_dates import display_date

ROOT = Path(__file__).resolve().parent
SECTION_ASSIGNMENTS = json.loads((ROOT/'notebook_sections.json').read_text())['sections']
SECTIONS = [
    ('conversations', 'Беседы с Учителем', '1920–1944', 'Ранние записи, диалоги, вопросы Елены Рерих и ответы Учителя. Материалы, часть которых вошла в книги Живой Этики.'),
    ('additional', 'Дополнительные записи', 'Преимущественно до 1949', 'Материалы, ранее не публиковавшиеся и не вошедшие в основной корпус бесед или сокровенных записей.'),
    ('urusvati', 'Записи Урусвати', 'Преимущественно 1949–1955', 'Поздние записи, материалы новой ступени Учения, а также сокровенные тексты разных лет, в том числе «Огненный опыт» и космогонические материалы.'),
    ('working', 'Рабочие и дополнительные материалы', 'Разные годы', ''),
]


def notebook_entries(catalog, routes):
    entries = []
    for book in catalog:
        if book.get('kind') != 'archive-notebook':
            continue
        archive = book['archive']
        number = archive['archiveNumber']
        date = archive['date']
        if number == '2': date = '1924; 1937; 1942 · по имени исходного файла'
        years, uncertain = notebook_years(date)
        uncertain = uncertain or bool(archive.get('dateUncertain'))
        section = SECTION_ASSIGNMENTS.get(number, 'working')
        if number == '327':
            date, years, section, uncertain = '1929–1930; 1934 · по имени исходного файла', [1929, 1930, 1934], 'additional', False
        elif number == '325.2':
            date, years, section, uncertain = '1950-е · точные годы не установлены', [], 'working', True
        route = routes[str(book['id'])]
        # Earliest known date, with year-only dates sorted before precisely dated entries of that year.
        dates = re.findall(r'(\d{2})\.(\d{2})\.(19\d{2})', archive['date'])
        order = (years[0], 1, 1) if years else (1950, 1, 1)
        if dates:
            day, month, year = dates[0]
            if int(year) == order[0] and not re.match(r'^19\d{2}\s*[—–-]', archive['date']):
                order = (int(year), int(month), int(day))
        if number == '325.1':
            order = (1955, 6, 8)
        entries.append({'id': book['id'], 'number': number, 'title': 'Тетрадь № ' + number,
                        'date': date, 'years': years, 'section': section, 'uncertain': uncertain,
                        'description': archive['description'], 'subtitle': book['title'].partition(' · ')[2] or archive['description'], 'displayDate': display_date(date), 'order': order,
                        'pages': len(route['parts']) - int('intro-source' in route['parts']),
                        'url': 'books/' + route['slug'] + '/' + route['parts'][route['first']] + '/'})
    return sorted(entries, key=lambda entry: (entry['order'], natural_number(entry['number'])))


def notebook_link(entry):
    e = html.escape
    return f'<div class="notebook-table-row"><a class="notebook-catalog-link" href="{e(entry["url"], quote=True)}" data-catalog-book="{entry["id"]}"><span class="notebook-identity"><strong>Тетрадь № {e(entry["number"])}</strong><span class="notebook-row-subtitle">{e(entry["subtitle"][:160])}</span></span><span class="notebook-catalog-date">{e(display_date(entry["date"]))}</span><span class="notebook-page-count">{entry["pages"]}</span></a><button class="notebook-description-button" type="button" data-book-info="{entry["id"]}" aria-haspopup="dialog" aria-label="О тетради № {e(entry["number"])}">···</button></div>'


def notebook_table(entries):
    if not entries:
        return '<p class="notebook-catalog-empty">Тетради пока не опубликованы.</p>'
    return '<div class="notebook-table"><div class="notebook-table-head"><span>Тетрадь</span><span>Дата</span><span title="Количество электронных страниц">Страниц</span><span></span></div>' + ''.join(notebook_link(entry) for entry in entries) + '</div>'


def natural_number(value):
    return tuple((0,int(t)) if t.isdigit() else (1,t) for t in re.split(r'(\d+)',value) if t)


def notebook_years(date):
    # Decades and upper/lower bounds are not assertions about individual years.
    matches=list(re.finditer(r'(?<!\d)19\d{2}(?!\d)',date))
    exact=[m for m in matches if not re.match(r'[-–—]е',date[m.end():])]
    uncertain=len(exact)!=len(matches) or not exact or bool(re.search(r'до\s*19|после\s*19|ранее|позднее|без даты',date,re.I))
    if re.search(r'до\s*19|после\s*19|ранее|позднее',date,re.I):return [], True
    years={int(m[0]) for m in exact}
    for left,right in zip(exact,exact[1:]):
        between=date[left.end():right.start()]
        if re.fullmatch(r'\s*[-–—]\s*(?:\d{1,2}[.]\d{1,2}[.]\s*)?',between):
            years.update(range(int(left[0]),int(right[0])+1))
    return sorted(years),uncertain


def render_notebook_catalog(catalog, routes):
    entries = notebook_entries(catalog, routes)
    sections = []
    for key, title, period, description in SECTIONS:
        members = [entry for entry in entries if entry['section'] == key]
        content = notebook_table(members)
        if not content:
            content = '<p class="notebook-catalog-empty">Тетради этого раздела пока не опубликованы.</p>'
        sections.append(f'<details class="notebook-section"><summary><span class="notebook-section-count" aria-label="Тетрадей: {len(members)}">{len(members)}</span><h3>{title}</h3><p class="notebook-catalog-date">{display_date(period)}</p>'+ (f'<p>{description}</p>' if description else '') +f'</summary><div class="notebook-section-books">{content}</div></details>')
    periods = []
    for year in range(1920, 1956):
        members = [entry for entry in entries if year in entry['years']]
        periods.append(f'<details class="notebook-year"><summary>{year}<span>{len(members)}</span></summary>{notebook_table(members)}</details>')
    uncertain = notebook_table([entry for entry in entries if entry['uncertain']])
    data = json.dumps(entries, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    values = {'sections': ''.join(sections), 'years': ''.join(periods), 'uncertain': uncertain, 'entries': data, 'total': str(len(entries)), 'all': notebook_table(sorted(entries,key=lambda e:natural_number(e['number'])))}
    markup = (ROOT / 'templates/notebook-catalog.html').read_text()
    for key, value in values.items():
        markup = markup.replace('{{' + key + '}}', value)
    return markup
