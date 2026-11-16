# -*- coding: utf-8 -*-
"""Validate the complete import and write a human-readable exception review."""
from pathlib import Path
from collections import Counter
import json,re
ROOT=Path(__file__).resolve().parent;DIST=ROOT/'dist';CACHE=Path('/tmp/ay-urusvati-all')
data=json.loads((CACHE/'candidate.json').read_text());issues=json.loads((CACHE/'issues.json').read_text());failures=json.loads((CACHE/'asset-failures.json').read_text())
assert len(data['cards'])==415 and len(data['letters'])==554 and not failures
assert len({r['id'] for r in data['cards']})==415
for i,r in enumerate(data['cards']):
 assert r['number']==str(i+1) and r['text']
 assert all(pid in data['letters'] for pid in r['letters'])
 assert re.sub(r'\s+','',''.join(s['text'] for s in r['segments']))==re.sub(r'\s+','',r['text'])
for r in data['letters'].values():
 assert r['text'] and r['images']
 for img in r['images']:assert (DIST/img['src']).stat().st_size>1000
(DIST/'data/urusvati.json').write_text(json.dumps(data,ensure_ascii=False))
counts=Counter(i['type'] for i in issues)
names={'ambiguous_split':'Подборки с неоднозначными границами отрывков','no_source':'Отрывки без ссылки на полную запись','duplicate_text':'Полные дубли текста','near_duplicate':'Вероятные повторы и пересекающиеся отрывки','repeated_source':'Повторное использование одной исходной записи','note_anchor':'Примечания без уверенной привязки к слову','unresolved_footnote':'Знаки сносок, которые требуют проверки','note_format':'Нестандартное оформление примечаний','manuscript_gap':'Утраченные и неразборчивые места в рукописи'}
rows_by_local={'#worlds/157/'+str(i):('§'+r['number'],r) for i,r in enumerate(data['cards'])}
rows_by_local.update({'#notebook/'+pid:(r['title'],r) for pid,r in data['letters'].items()})
lines=['# Международная политика — сводка проверки','', 'Дата: 11 ноября 2026 года.','', 'Импортирован весь раздел: **42 страницы форума, 415 отрывков, 554 полные записи, 556 сканов**. Страница `start=50` включена.','', 'Все материалы сохранены локально. Ничего не удалялось как дубль автоматически. Полные ссылки источника и локальные страницы указаны ниже. Публичный сайт пока не обновлялся.','', '## Как читать сводку','', '- Неоднозначная граница: текст оставлен единым блоком со всеми исходными ссылками; предположительное разделение не выполнялось.','- Примечание без привязки: содержание сохранено в отдельной кнопке «Примечание».','- Вероятный повтор: это может быть расширенная цитата или другой вариант записи; требуется редакторское решение перед удалением.','- Неразборчивость рукописи: обозначения источника сохранены; пропущенный текст не сочинялся.','', '## Количество случаев','', '| Категория | Случаев |','|---|---:|']
for key,title in names.items():lines.append(f'| {title} | {counts[key]} |')
for key,title in names.items():
 entries=[i for i in issues if i['type']==key]
 if not entries:continue
 lines+=['', '## '+title,'','| Локальная страница | Источник | Что проверить |','|---|---|---|']
 for item in entries:
  label,row=rows_by_local[item['local']];message=item['message']
  if item.get('note'):message+=' Примечание: '+item['note']+'.'
  if item.get('fragments'):message+=' '+ '; '.join(item['fragments'])
  related=item.get('related',[])
  if related:message+=' Связанные страницы: '+', '.join('['+rows_by_local[r['local']][0]+'](http://localhost:8765/'+r['local']+')' for r in related)+'.'
  if item.get('reference'):message+=' Исходная запись: [p'+item['reference']+'](https://urusvati.group/viewtopic.php?p='+item['reference']+'#p'+item['reference']+').'
  message=message.replace('|','\\|').replace('\n',' ')
  lines.append(f'| [{label}](http://localhost:8765/{item["local"]}) | [p{item["postId"]}]({item["source"]}) | {message} |')
lines+=['','## Безопасные изменения, применённые автоматически','','- Каждому уверенно определённому отрывку соответствует собственная ссылка на полную запись.','- В конце отображаемого отрывка добавляется `[...]`. В полные записи этот знак не добавляется.','- Ссылка «Подробнее» убрана из контекстных примечаний.','- Номера первых десяти карточек и адреса существующих полных записей сохранены.','- Скан каждой исходной записи скачан; внешняя загрузка изображения для чтения не требуется.','- Все новые тексты участвуют в общем поиске по содержимому без названий книг и заголовков.','']
report=ROOT/'URUSVATI_REVIEW_2026-11-11.md';report.write_text('\n'.join(lines));(ROOT/'URUSVATI_REVIEW_2026-11-11.json').write_text(json.dumps({'counts':dict(counts),'issues':issues},ensure_ascii=False,indent=2))
print('VALIDATED',len(data['cards']),'cards',len(data['letters']),'records');print(report);print(dict(counts))

# Publishing a source requires quotation evidence, even after a fresh import.
from audit_urusvati_sources import apply_audit
apply_audit()
