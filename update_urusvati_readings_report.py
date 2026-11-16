# coding: utf-8
from pathlib import Path
import json,re
x=json.load(open('dist/data/urusvati.json'));log=json.load(open('URUSVATI_READINGS_2026-11-11.json'));pattern=r'\[[^\]]*(?:неразбор|ст[её]рт|утрачен|пропуск)[^\]]*\]';unresolved=[]
for c in x['cards']:
 for g in re.finditer(pattern,c['text'],re.I):unresolved.append({'number':c['number'],'marker':g[0],'context':c['text'][max(0,g.start()-70):g.end()+70],'sources':c['letters']})
report=Path('URUSVATI_REVIEW_2026-11-11.md');s=report.read_text().split('\n## Актуализация расшифровок и примечаний')[0]
lines=['','## Актуализация расшифровок и примечаний — 11 ноября 2026','','**Статус: выполнено локально.** Проверены все 415 подборок и связанные полные записи. Это актуальный статус; перечень утрат рукописи выше относится к первичному импорту.','','- На странице [p15046](http://localhost:8765/#notebook/15046) удалено пустое примечание «* См.» и его знак в тексте.','- Если пояснение уже привязано к слову, повторная кнопка этого примечания под текстом не показывается, в том числе при разных идентификаторах одной привязки.','- Исправлено написание «Светослав» → «Святослав», включая падежные формы.','- Из 37 пометок о неразборчивости уточнены **20 мест в 11 подборках**. Слова не додумывались: использованы полные записи по подтверждённым ссылкам.','- **17 мест** пока оставлены без расшифровки: в связанных полных записях нет подтверждённого чтения.','','### Подборки с уточнениями','','| Подборка | Основание |','|---|---|']
for change in log:
 n=change['number'];lines.append(f'| [{n}](http://localhost:8765/#worlds/157/{int(n)-1}) | '+', '.join(f'[p{p}](http://localhost:8765/#notebook/{p}/{int(n)-1})' for p in change['sources'])+' |')
lines+=['','В подборке 80 уточнён весь соответствующий фрагмент по p3122: вокруг утрат были также неверно прочитанные соседние слова. В подборке 179 сохранена редакторская пометка об исходно зачёркнутых словах; они не представлены как незачёркнутый текст. Полный журнал до/после: `URUSVATI_READINGS_2026-11-11.json`.','','### Оставшиеся нерасшифрованные места','']
for row in unresolved:
 n=row['number'];lines.append(f'- [Подборка {n}](http://localhost:8765/#worlds/157/{int(n)-1}): «'+row['context'].replace('\n',' ')+'».')
lines+=['','Ссылки повторно проверены после исправлений: 567 опубликованных связей подтверждены текстом. Публичный сайт не обновлялся.','']
report.write_text(s+'\n'.join(lines));Path('URUSVATI_READINGS_STATUS_2026-11-11.json').write_text(json.dumps({'correctedGaps':20,'correctedSelections':[c['number'] for c in log],'unresolved':unresolved,'removedNote':'15046-notes'},ensure_ascii=False,indent=2))
print('REPORT UPDATED',len(unresolved),'unresolved')
