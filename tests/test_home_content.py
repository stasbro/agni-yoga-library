import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

from home_content import render_home

ROOT = Path(__file__).resolve().parents[1]


class HomeLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.books = []
        self.images = []
        self.h1 = 0
        self.spines = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and 'data-home-book' in attrs:
            self.books.append((int(attrs['data-home-book']), attrs['href']))
        if tag == 'img':
            self.images.append(attrs)
        if tag == 'h1':
            self.h1 += 1
        if tag == 'details' and attrs.get('class') == 'home-year-range':
            self.spines += 1


class HomeContentTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / 'dist/catalog.json').read_text())
        self.routes = json.loads((ROOT / 'dist/routes-manifest.json').read_text())['books']

    def test_every_public_catalog_link_survives_the_new_layout(self):
        markup = render_home(self.catalog, self.routes)
        parsed = HomeLinks()
        parsed.feed(markup)
        expected = {book['id'] for book in self.catalog if book.get('kind') != 'archive-notebook'}
        self.assertEqual({bid for bid, href in parsed.books}, expected)
        self.assertEqual(len(parsed.books), len(expected) + 2)
        self.assertEqual(parsed.spines, 3)
        self.assertEqual(parsed.h1, 1)
        self.assertNotIn('{{', markup)
        self.assertNotIn('более 300', markup)
        self.assertIn('href="urusvati/"', markup)
        self.assertIn('Архив Тетрадей', markup)
        self.assertNotIn('Читать тетради', markup)
        self.assertIn('Община, <span class="home-book-edition">1926 г.</span>', markup)
        self.assertIn('>Криптограммы Востока</h2>', markup)
        self.assertIn('Мир Огненный III', markup)
        self.assertIn('Надземное III', markup)
        for bid, href in parsed.books:
            with self.subTest(book=bid):
                route = self.routes[str(bid)]
                self.assertEqual(href, f'books/{route["slug"]}/{route["parts"][route["first"]]}/')
                self.assertTrue((ROOT / 'dist' / href / 'index.html').is_file())
        self.assertEqual(len(parsed.images), 19)
        self.assertNotIn('home-hero-art', markup)
        for image in parsed.images:
            self.assertIn('alt', image)
            self.assertGreater((ROOT / 'dist' / image['src']).stat().st_size, 0)

    def test_live_home_and_server_render_share_one_fragment(self):
        markup = render_home(self.catalog, self.routes)
        self.assertEqual((ROOT / 'dist/home-content.html').read_text(), markup)
        self.assertIn(markup, (ROOT / 'dist/index.html').read_text())

    def test_complete_cards_are_real_links_without_nested_anchors(self):
        class CardLinks(HTMLParser):
            def __init__(self):
                super().__init__();self.depth=0;self.nested=False;self.cards=0
            def handle_starttag(self,tag,attrs):
                if tag!='a':return
                self.nested=self.nested or self.depth>0;self.depth+=1
                if dict(attrs).get('class') in ('home-card-link','journal-card-link'):self.cards+=1
            def handle_endtag(self,tag):
                if tag=='a':self.depth-=1
        markup=render_home(self.catalog,self.routes);parsed=CardLinks();parsed.feed(markup)
        self.assertFalse(parsed.nested)
        self.assertEqual(parsed.cards,11)
        self.assertNotIn('home-intro-links',markup)
        books=sum(b.get('kind')!='archive-notebook' for b in self.catalog)
        self.assertIn(str(books)+' книги',markup)
        self.assertIn('276 Тетрадей',markup)
        self.assertIn('214 тематических подборок Урусвати',markup)

    def test_catalog_titles_are_escaped(self):
        book = next(b for b in self.catalog if b['id'] == 70)
        book['title'] = '<img src=x onerror=bad()>. 1929'
        markup = render_home(self.catalog, self.routes)
        self.assertNotIn('<img src=x', markup)
        self.assertIn('&lt;img src=x onerror=bad()&gt;', markup)


if __name__ == '__main__':
    unittest.main()
