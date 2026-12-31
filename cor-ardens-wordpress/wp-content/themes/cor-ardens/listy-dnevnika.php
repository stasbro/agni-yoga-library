<?php
defined('ABSPATH') || exit;
$volumes = [
    1 => ['Том I · 1931–1935', '/n-k-rerikh/n-k-roerich-1', '/images/books/nkr/listy-dnevnika/t1/NKR-t1.epub'],
    2 => ['Том II · 1936–1941', '/n-k-rerikh/n-k-rerikh-2', '/images/books/nkr/listy-dnevnika/t2/NKR-t2.epub'],
    3 => ['Том III · 1942–1947', '/n-k-rerikh/n-k-roerich-3', '/images/books/nkr/listy-dnevnika/t3/nkr-t3.epub'],
];
$volume = (int) cor_book_catalog_arg('volume');
if (!isset($volumes[$volume])) $volume = 1;
[$label, $path, $epub] = $volumes[$volume];
$diary_book = cor_roerich_diary_book($volume);
get_header();
?>
<main id="app" class="cor-book-catalog cor-diary-catalog">
    <nav class="cor-bc-breadcrumb" aria-label="Хлебные крошки"><a href="<?= esc_url(cor_book_catalog_url(['catalog_section' => 'nikolai'])) ?>">Книги Николая Рериха</a></nav>
    <div class="cor-bc-intro">
        <div class="cor-bc-kicker">Николай Рерих</div>
        <h1>Листы дневника</h1>
    </div>
    <form action="<?= esc_url(home_url('/books/listy-dnevnika/')) ?>" method="get" class="cor-bc-tools cor-diary-select">
        <label><span>Выберите том</span>
            <select name="volume">
            <?php foreach ($volumes as $number => [$name]): ?>
                <option value="<?= (int) $number ?>" <?php selected($number, $volume); ?>><?= esc_html($name) ?></option>
            <?php endforeach; ?>
            </select>
        </label>
        <button type="submit">Показать том</button>
    </form>
    <section class="cor-bc-shelf" aria-labelledby="cor-diary-volume">
        <div class="cor-bc-heading"><div>
            <h2 id="cor-diary-volume"><?= esc_html($label) ?></h2>
            <?php if ($diary_book): ?><p>Электронное издание «Рериховской библиотеки».</p>
            <?php else: ?><p>Оглавление и тексты очерков доступны на сайте «Рериховская библиотека».</p><?php endif; ?>
        </div></div>
        <div class="cor-diary-links">
            <?php if ($diary_book): ?>
                <a class="cor-bc-more" href="<?= esc_url(cor_first_url($diary_book)) ?>">Читать том <?= cor_icon('arrow') ?></a>
                <a class="cor-bc-more" href="<?= esc_url(get_permalink($diary_book)) ?>">Оглавление</a>
            <?php else: ?>
                <a class="cor-bc-more" href="<?= esc_url('https://roerich-lib.ru'.$path) ?>">Читать у источника <?= cor_icon('arrow') ?></a>
            <?php endif; ?>
            <a class="cor-bc-more" href="<?= esc_url('https://roerich-lib.ru'.$epub) ?>">Скачать EPUB у источника</a>
        </div>
    </section>
</main>
<?php get_footer(); ?>
