import json
from pathlib import Path
import unittest
from notebook_duplicate_pages import annotate_notebook_duplicate_pages, canonical_reader_index, VERIFIED_PAIRS


class DuplicateNotebookPagesTest(unittest.TestCase):
    def rows(self):
        return [dict(text="A"),dict(text="Дневниковый текст.",title="Разворот № 57", navLabel="57", notes=["Примечание"], html="<p>A</p>"),dict(text="Дневниковый текст.",title="Разворот № 57", navLabel="57", notes=["Примечание"], html="<p><em>A</em></p>"),dict(text="B")]

    def book(self, archive_number="98", museum_file="090"):
        return {"kind":"archive-notebook","archive":{"archiveNumber":archive_number,"museumFile":museum_file}}

    def test_keeps_duplicate_row_and_links(self):
        rows=self.rows()
        parts=["intro-56", "intro-57", "intro-57-2", "intro-58"]
        self.assertEqual(annotate_notebook_duplicate_pages(self.book(),rows,parts), {2:1})
        self.assertEqual(parts[2], "intro-57-2")
        self.assertEqual(rows[2]["html"], "<p><em>A</em></p>")
        self.assertEqual(canonical_reader_index(rows[2],2),1)
        self.assertEqual(canonical_reader_index(rows[3],3),3)
        self.assertEqual([parts[i] for i,r in enumerate(rows) if not r.get("omitFromReader") and "readerDuplicateOf" not in r],["intro-56","intro-57","intro-58"])

    def test_rejects_mismatched_identity(self):
        rows=self.rows()
        self.assertEqual(annotate_notebook_duplicate_pages(self.book("98","98"),rows,["intro-56","intro-57","intro-57-2","intro-58"]), {})
        self.assertNotIn("readerDuplicateOf", rows[2])

    def test_changed_text_and_notes_fail_open(self):
        for field,val in [("text","Отдельный текст"),("notes",["Иное прочтение"])]:
            rows=self.rows()
            rows[2][field]=val
            rows[2]["readerDuplicateOf"]=1
            with self.assertWarns(UserWarning):
                self.assertEqual(annotate_notebook_duplicate_pages(self.book(),rows,["intro-56","intro-57","intro-57-2","intro-58"]), {})
            self.assertNotIn("readerDuplicateOf", rows[2])

    @unittest.skipUnless(Path("dist/data/141.json").is_file(),"Notebook data not available")
    def test_public_records(self):
        for bid,num,mid,count in [(141,"98","90",1),(192,"172","80",1),(252,"231а","163",2)]:
            with open(f"dist/data/{bid}.json") as source:
                rows=json.load(source)
            parts=[r.get("pageSlug") or f"intro-{i+1}" for i,r in enumerate(rows)]
            found=annotate_notebook_duplicate_pages(self.book(num,mid),rows,parts)
            self.assertEqual(len(found),count)
            for second,first in found.items():
                self.assertEqual(parts[second],parts[first]+"-2")


if __name__ == "__main__":
    unittest.main()
