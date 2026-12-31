import json
import unittest
from pathlib import Path
from journal_content import ARTICLES, ARTICLE, ARTICLE_PATH, journal_article, journal_page, journal_preview
from information_pages import about_page

ROOT=Path(__file__).resolve().parents[1]


class DesignPagesTests(unittest.TestCase):
    def test_article_keeps_all_design_text_and_three_captioned_images(self):
        markup=journal_article()
        self.assertEqual(markup.count('<figure>'),3)
        self.assertEqual(markup.count('<figcaption>'),3)
        for text in ARTICLE['paragraphs']:
            self.assertIn(text,markup)
        self.assertIn('data-newsletter-open',markup)
        self.assertIn(journal_article(),(ROOT/'dist'/ARTICLE_PATH/'index.html').read_text())

    def test_home_and_journal_reuse_cards_and_popup_entry(self):
        preview=journal_preview()
        for title in ['Махатмы о России и Западе','Блаватская об ученичестве',ARTICLE['title']]:
            self.assertIn(title,preview)
            self.assertIn(title,journal_page())
        self.assertNotIn('newsletter-collage',preview)
        self.assertNotIn('home-newsletter-form',preview)
        self.assertIn('data-newsletter-open',journal_page())

    def test_new_articles_preserve_the_supplied_text_and_sources(self):
        for slug in ['blavatskaya-ob-uchenichestve','zhivoy-usopshiy-o-voyne-i-lyubvi']:
            article=ARTICLES[slug];markup=journal_article(slug)
            self.assertIn('data-verbatim',markup)
            for paragraph in article['paragraphs']:
                self.assertIn(paragraph,markup)
            self.assertIn(markup,(ROOT/'dist/journal'/slug/'index.html').read_text())
            self.assertIn('journal/'+slug+'/',journal_page())

    def test_information_copy_and_independent_books(self):
        from information_pages import cooperation_page
        about=about_page(json.loads((ROOT/'faq_content.json').read_text()))
        self.assertIn('Библиотека работает круглосуточно без выходных.',about)
        self.assertEqual(about.split('<section class="information-faq">')[0].count('<p>'),3)
        cooperation=cooperation_page()
        self.assertIn('<h2>Помощь с архивом</h2>',cooperation)
        self.assertIn('<h2>Помогите рассказать о библиотеке</h2>',cooperation)
        self.assertIn('href="mailto:box@corardens.ru"',cooperation)
        shell=(ROOT/'templates/app.html').read_text()
        for name in ['Криптограммы Востока','Основы Буддизма','Напутствие вождю']:
            self.assertIn(name,shell)
        self.assertIn('© 2026 Библиотека Cor Ardens',shell)

    def test_removed_question_and_shelf_page_do_not_leak_into_navigation(self):
        items=json.loads((ROOT/'faq_content.json').read_text())
        self.assertNotIn('Книги без интернета',about_page(items))
        shell=(ROOT/'templates/app.html').read_text()
        self.assertNotIn('href="#section/shelf"',shell)
        self.assertIn('class="site-journal-link site-header-button" href="#journal"',shell)
        self.assertIn('design-pages.css',shell)


if __name__=='__main__':unittest.main()
