"""Build disposable search index from canonical local WordPress posts. Server must be stopped."""
from pathlib import Path
import collections,json,re,sqlite3,sys
from html import unescape
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from morphology import stem,words

def main():
 from migrate_corpus import require_stopped
 require_stopped()
 db=sqlite3.connect(next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite')))
 db.execute('CREATE TABLE IF NOT EXISTS wp_ayl_documents(post_id INTEGER PRIMARY KEY,book_id INTEGER NOT NULL,section TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL)')
 db.execute('CREATE TABLE IF NOT EXISTS wp_ayl_terms(term TEXT NOT NULL,post_id INTEGER NOT NULL,weight INTEGER NOT NULL,PRIMARY KEY(term,post_id)) WITHOUT ROWID')
 db.execute('CREATE INDEX IF NOT EXISTS ayl_terms_post ON wp_ayl_terms(post_id)')
 db.execute('DELETE FROM wp_ayl_terms');db.execute('DELETE FROM wp_ayl_documents')
 sections=dict(db.execute("SELECT post_id,meta_value FROM wp_postmeta WHERE meta_key='_ayl_section'"))
 rows=db.execute("SELECT ID,post_parent,post_title,post_content FROM wp_posts p WHERE post_status='publish' AND ((post_type='ayl_page' AND post_parent>0) OR post_type='post') AND NOT EXISTS(SELECT 1 FROM wp_postmeta m WHERE m.post_id=p.ID AND m.meta_key='_ayl_omit_search')").fetchall();terms=0
 for i,(pid,bid,title,html) in enumerate(rows):
  body=unescape(re.sub('<[^>]*>',' ',re.sub(r'<span class="[^"]*docx-note-ref[^"]*">.*?</span>','',html,flags=re.S)));body=re.sub(r'\s+',' ',body).strip();section=sections.get(bid,'journal' if not bid else 'urusvati')
  db.execute('INSERT INTO wp_ayl_documents VALUES(?,?,?,?,?)',(pid,bid,section,title,body))
  weights={}
  for token in set(words(title+' '+body)):
   token=token.replace('ё','е');weights[token]=30;root=stem(token);weights[root]=max(weights.get(root,0),15)
  db.executemany('INSERT INTO wp_ayl_terms VALUES(?,?,?)',[(term,pid,w) for term,w in weights.items() if term]);terms+=len(weights)
  if i%3000==0:print('Indexed',i,flush=True)
 db.commit();db.execute('ANALYZE wp_ayl_terms');db.commit();db.close()
 report={'documents':len(rows),'term_post_pairs':terms};(ROOT/'runtime/import/stage4-index.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':main()
