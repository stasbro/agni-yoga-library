"""Check the imported editions against their immutable DOCX sources."""
import collections,html,json,re,sys,unittest,zipfile
from pathlib import Path
from xml.etree import ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from safe_markup import safe_reading_html
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
class ArchiveImportTests(unittest.TestCase):
 def test_both_sources_are_complete_and_notes_keep_their_anchors(self):
  for number,bid in [('278',84),('327',85),('325.1',86)]:
   with self.subTest(notebook=number):
    source=next((ROOT/'sources/notebooks').glob('Тетр. '+number+' *.docx'))
    doc=E.fromstring(zipfile.ZipFile(source).read('word/document.xml'));body=doc.find(W+'body')
    original=[];reading_blocks=[];started=False
    for block in body:
     value=''.join(t.text or '' for t in block.iter(W+'t'))
     if value.startswith('Разворот '):started=True
     if started:reading_blocks.append(block)
     if started and block.tag in [W+'p',W+'tbl'] and not re.fullmatch(r'[-–—_\s]*',value):original.append(value)
    rows=json.loads((ROOT/'dist/data'/f'{bid}.json').read_text())
    compact=lambda s:re.sub(r'\s+','',s)
    self.assertEqual(compact(''.join(original)),compact(''.join(row['text'] for row in sorted(rows,key=lambda row:row.get('sourceOrder',rows.index(row))))))
    source_refs=collections.Counter(x.get(W+'id') for x in body.iter(W+'footnoteReference'))
    rendered_refs=collections.Counter()
    for row in rows:
     markers=re.findall(r'docx-note-(\d+)"',row['html']);rendered_refs.update(markers)
     self.assertEqual(set(markers),{n['id'].split('-')[-1] for n in row['notes']})
     self.assertEqual(html.unescape(safe_reading_html(row['html'])),html.unescape(row['html']))
     for content in re.findall(r'<span class="docx-note-ref docx-note-\d+">([^<]*)</span>',row['html']):self.assertRegex(html.unescape(content),r'\w')
    self.assertEqual(source_refs,rendered_refs)
    markup=''.join(row['html'] for row in rows)
    for color,css in [('FF0000','docx-red'),('4472C4','docx-blue'),('333399','docx-indigo')]:
     count=sum(run.find(W+'rPr/'+W+'color') is not None and run.find(W+'rPr/'+W+'color').get(W+'val') in ([color,'0070C0'] if color=='4472C4' else [color]) and bool(''.join(t.text or '' for t in run.findall(W+'t'))) for block in reading_blocks for run in block.iter(W+'r'))
     self.assertEqual(count,markup.count('class="'+css+'"'))
    self.assertEqual(len(list(body.iter(W+'tbl'))),markup.count('<table'))
 def test_notebook_327_uses_native_numbered_note_positions(self):
  source=next((ROOT/'sources/notebooks').glob('Тетр. 327 *.docx'))
  body=E.fromstring(zipfile.ZipFile(source).read('word/document.xml')).find(W+'body')
  rows=json.loads((ROOT/'dist/data/85.json').read_text())
  actual=''.join(row['html'] for row in rows)
  actual=re.sub(r'<span class="docx-note-ref docx-note-number docx-note-(\d+)">\d+</span>',lambda m:'⟦'+m[1]+'⟧',actual)
  compact=lambda s:re.sub(r'\s+','',html.unescape(re.sub('<[^>]+>','',s)))
  for paragraph in body.iter(W+'p'):
   if not list(paragraph.iter(W+'footnoteReference')):continue
   expected=''.join((node.text or '') if node.tag==W+'t' else '⟦'+node.get(W+'id')+'⟧' if node.tag==W+'footnoteReference' else '' for node in paragraph.iter())
   self.assertIn(compact(expected),compact(actual))
  self.assertTrue(all(note['numbered'] for row in rows for note in row['notes']))

 def test_notebook_327_reader_starts_at_three_without_duplicate_headings_or_rules(self):
  rows=json.loads((ROOT/'dist/data/85.json').read_text())
  visible=[row for row in rows if not row.get('omitFromReader')]
  self.assertEqual(visible[0]['navLabel'],'3')
  self.assertEqual(visible[0]['title'],'Разворот № 3')
  self.assertEqual(rows[7]['title'],'Разворот № 8')
  self.assertEqual(len(rows),70)
  for i,row in enumerate(rows):
   self.assertEqual(row['title'],f'Разворот № {i+1}')
   self.assertEqual(row['navLabel'],str(i+1))
   self.assertNotIn('source-spread',row['html'])
   self.assertNotEqual(row['tocTitle'],row['title'])
  self.assertNotIn('source-spread',rows[7]['html'])
  self.assertTrue(all('<hr' not in row['html'] for row in rows))

 def test_notebook_325_1_keeps_source_spread_ranges_and_numbered_notes(self):
  rows=json.loads((ROOT/'dist/data/86.json').read_text())
  self.assertEqual(len(rows),64)
  self.assertEqual([row['navLabel'] for row in rows],['1–3']+[str(i) for i in range(4,67)])
  self.assertEqual(rows[0]['title'],'Разворот № 1–3')
  self.assertTrue(all(not row['omitFromReader'] for row in rows))
  self.assertTrue(all(row['tocTitle']!=row['title'] for row in rows))
  self.assertTrue(all('source-spread' not in row['html'] and '<hr' not in row['html'] for row in rows))
  self.assertEqual(sum(len(row['notes']) for row in rows),46)
  self.assertTrue(all(note['numbered'] for row in rows for note in row['notes']))
  source=next((ROOT/'sources/notebooks').glob('Тетр. 325.1 *.docx'))
  body=E.fromstring(zipfile.ZipFile(source).read('word/document.xml')).find(W+'body')
  actual=''.join(row['html'] for row in rows)
  actual=re.sub(r'<span class="docx-note-ref docx-note-number docx-note-(\d+)">\d+</span>',lambda m:'⟦'+m[1]+'⟧',actual)
  compact=lambda s:re.sub(r'\s+','',html.unescape(re.sub('<[^>]+>','',s)))
  for paragraph in body.iter(W+'p'):
   if not list(paragraph.iter(W+'footnoteReference')):continue
   expected=''.join((node.text or '') if node.tag==W+'t' else '⟦'+node.get(W+'id')+'⟧' if node.tag==W+'footnoteReference' else '' for node in paragraph.iter())
   self.assertIn(compact(expected),compact(actual))

 def test_colours_are_allowlisted_and_active_attributes_are_removed(self):
  self.assertEqual(safe_reading_html('<span class="docx-red evil" style="background:url(x)" onclick="bad()">Текст</span>'),'<span class="docx-red">Текст</span>')
if __name__=='__main__':unittest.main()
