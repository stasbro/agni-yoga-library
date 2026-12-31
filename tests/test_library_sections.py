import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from library_sections import LIBRARY_SECTIONS, render_library_section
from notebook_catalog import notebook_entries, render_notebook_catalog
from notebook_cards import notebook_card, notebook_details

ROOT=Path(__file__).resolve().parents[1]

class SectionContent(HTMLParser):
    def __init__(self,source):
        super().__init__();self.headings=0;self.books=[];self.images=[];self.feed(source)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='h1':self.headings+=1
        if tag=='a' and 'data-home-book' in attrs:self.books.append(attrs['href'])
        if tag=='img':self.images.append(attrs['src'])

class LibrarySectionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=json.loads((ROOT/'dist/catalog.json').read_text())
        cls.routes=json.loads((ROOT/'dist/routes-manifest.json').read_text())['books']

    def test_standalone_sections_keep_existing_books_images_and_shared_shell(self):
        home=(ROOT/'dist/home-content.html').read_text()
        for key,(title,_) in LIBRARY_SECTIONS.items():
            with self.subTest(section=key):
                fragment=render_library_section(self.catalog,self.routes,key)
                parsed=SectionContent(fragment)
                self.assertEqual(parsed.headings,1)
                self.assertGreater(len(parsed.books),0)
                for url in parsed.books+parsed.images:self.assertIn(url,home)
                page=(ROOT/'dist'/key/'index.html').read_text()
                self.assertIn(fragment,page)
                self.assertIn('id="site-menu"',page)
                self.assertIn('© 2026 Библиотека Cor Ardens',page)
                self.assertEqual(fragment,(ROOT/'dist/sections'/f'{key}.html').read_text())

    def test_working_section_excludes_worlds_and_section_counts_cover_all_notebooks(self):
        markup=render_notebook_catalog(self.catalog,self.routes)
        section=markup.split('Рабочие и дополнительные материалы',1)[1].split('id="notebook-years"',1)[0]
        self.assertNotIn('worlds/international-politics',section)
        entries=notebook_entries(self.catalog,self.routes)
        for key in {e['section'] for e in entries}:
            total=sum(e['section']==key for e in entries)
            self.assertIn(f'aria-label="Тетрадей: {total}">{total}</span>',markup)

    def test_server_reader_card_keeps_variable_description_above_static_legend(self):
        book=next(b for b in self.catalog if b['id']==85)
        markup=notebook_card(book)
        self.assertLess(markup.index('archive-description'),markup.index('archive-tags'))
        self.assertLess(markup.index('archive-links'),markup.index('archive-editorial'))
        details=notebook_details(book,markup)
        self.assertTrue(details.startswith('<details'))
        self.assertNotIn('data-book-info',details)
