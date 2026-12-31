<section data-library-section="mahatma" class="library-section home-mahatma"><h1 id="home-mahatma-title">Письма Махатм</h1><p class="home-section-intro">Сборник избранных писем Махатм Мории и Кут Хуми, написанных преимущественно в 1880–1885 годах и адресованных двум англичанам: журналисту Альфреду Перси Синнетту и государственному деятелю Аллану Хьюму. В письмах затрагиваются вопросы законов кармы, доктрины перевоплощения, духовной эволюции человека, устройства мира и законов природы.</p>
<?php
cor_mahatma_book_card();
$aforizmy_book = get_page_by_path('filosofskie-aforizmy-mahatm', OBJECT, 'ayl_book');
if ($aforizmy_book) {
    cor_related_book_card($aforizmy_book, trim(wp_strip_all_tags($aforizmy_book->post_content)));
}
?>
</section>
