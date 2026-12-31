<?php
defined('ABSPATH') || exit;
$sections = cor_book_catalog_sections();
$all = cor_book_catalog_records();
$section = cor_book_catalog_arg('catalog_section');
if ($section !== 'all' && !isset($sections[$section])) $section = '';
$q = cor_book_catalog_arg('book_q');
$author = cor_book_catalog_arg('book_author');
$sorts = ['new' => 'Сначала новые', 'title' => 'По алфавиту'];
$sort = cor_book_catalog_arg('book_sort');
if (!isset($sorts[$sort])) $sort = 'new';
$authors = array_values(array_unique(array_filter(array_column($all, 'author'))));
usort($authors, static fn($a, $b) => strcmp(cor_book_catalog_normalize($a), cor_book_catalog_normalize($b)));
if (!in_array($author, $authors, true)) $author = '';
$params = ['catalog_section' => $section, 'book_q' => $q, 'book_author' => $author, 'book_sort' => $sort === 'new' ? '' : $sort];
$show_shelves = !$section && !$q && !$author && $sort === 'new';
$terms = preg_split('/[\s\p{P}]+/u', cor_book_catalog_normalize($q), -1, PREG_SPLIT_NO_EMPTY) ?: [];
$per_page = 24;
$results = [];
if (!$show_shelves) {
    $results = array_values(array_filter($all, static function ($book) use ($section, $author, $terms) {
        return (!$section || $section === 'all' || $book['section'] === $section)
            && (!$author || $author === $book['author'])
            && cor_book_catalog_match($book, $terms);
    }));
    if ($sort === 'title') {
        usort($results, static fn($a, $b) => strnatcmp($a['sort_title'], $b['sort_title']) ?: ($a['id'] <=> $b['id']));
    } else {
        usort($results, static fn($a, $b) => [$b['date'], $b['id']] <=> [$a['date'], $a['id']]);
    }
}
$pages = max(1, (int) ceil(count($results) / $per_page));
$page = min($pages, max(1, absint(cor_book_catalog_arg('book_page'))));

foreach (['book-catalog-carousel', 'book-catalog-search'] as $script) {
    $file = $script . '.js';
    wp_enqueue_script('cor-' . $script, get_theme_file_uri($file), [], filemtime(get_theme_file_path($file)), true);
}

get_header();
?>
<main id="app" class="figma-pages journal-page cor-book-catalog cor-book-index">
    <header class="journal-heading cor-catalog-heading">
        <h1 id="cor-catalog-title">Книги</h1>
    </header>
    <form action="<?= esc_url(cor_book_catalog_url()) ?>" method="get" class="cor-catalog-search" role="search" aria-label="Поиск по каталогу книг">
        <?php if ($section): ?><input type="hidden" name="catalog_section" value="<?= esc_attr($section) ?>"><?php endif; ?>
        <?php if ($author): ?><input type="hidden" name="book_author" value="<?= esc_attr($author) ?>"><?php endif; ?>
        <?php if ($sort !== 'new'): ?><input type="hidden" name="book_sort" value="<?= esc_attr($sort) ?>"><?php endif; ?>
        <div class="search cor-search-field">
            <button type="submit" class="cor-catalog-search-submit" aria-label="Найти книгу"><?= cor_icon('search') ?></button>
            <input type="search" name="book_q" value="<?= esc_attr($q) ?>" maxlength="100" placeholder="Название или автор" aria-label="Поиск по названию или автору">
            <a class="cor-catalog-search-clear" href="<?= esc_url(cor_book_catalog_url(['catalog_section' => $section])) ?>" aria-label="Очистить поиск" <?= $q || $author || $sort !== 'new' ? '' : 'hidden' ?>>Очистить</a>
        </div>
    </form>

    <nav class="cor-bc-chips" aria-label="Разделы каталога">
        <?php foreach (['' => 'Обзор', 'all' => 'Все книги'] + array_map(static fn($s) => $s[0], $sections) as $key => $label): ?>
            <a class="information-button" href="<?= esc_url($key === '' ? cor_book_catalog_url() : cor_book_catalog_url(array_replace($params, ['catalog_section' => $key]))) ?>" <?= $key === $section && ($key !== '' || $show_shelves) ? 'aria-current="page"' : '' ?>><?= esc_html($label) ?></a>
        <?php endforeach; ?>
    </nav>

    <div class="cor-catalog-status sr-only" role="status" aria-atomic="true"></div>
    <div class="cor-catalog-content">
    <?php if ($show_shelves): ?>
        <?php foreach ($sections as $key => [$label]):
            $books = cor_book_catalog_shelf($all, $key);
            if (!$books) continue;
        ?>
            <section class="cor-bc-shelf cor-bc-carousel" aria-labelledby="cor-shelf-<?= esc_attr($key) ?>">
                <div class="cor-bc-heading">
                    <h2 id="cor-shelf-<?= esc_attr($key) ?>"><a href="<?= esc_url(cor_book_catalog_heading_url($key)) ?>"><?= esc_html($label) ?></a></h2>
                    <?php get_template_part('parts/catalog-section-link', null, ['key' => $key, 'label' => $label]); ?>
                    <div class="cor-bc-carousel-controls" hidden>
                        <button type="button" class="cor-bc-carousel-arrow" data-direction="-1" aria-label="Предыдущие книги: <?= esc_attr($label) ?>" aria-controls="cor-bc-strip-<?= esc_attr($key) ?>" aria-disabled="true">
                            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m14 6-6 6 6 6"/></svg>
                        </button>
                        <button type="button" class="cor-bc-carousel-arrow" data-direction="1" aria-label="Следующие книги: <?= esc_attr($label) ?>" aria-controls="cor-bc-strip-<?= esc_attr($key) ?>" aria-disabled="true">
                            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m10 6 6 6-6 6"/></svg>
                        </button>
                    </div>
                </div>
                <ul id="cor-bc-strip-<?= esc_attr($key) ?>" class="home-journal-grid cor-bc-grid cor-bc-strip" role="list" aria-label="<?= esc_attr($label) ?>">
                    <?php foreach (array_slice($books, 0, $per_page) as $book) get_template_part('parts/catalog-book-card', null, ['book' => $book]); ?>
                </ul>
            </section>
        <?php endforeach; ?>
    <?php else: ?>
        <section class="cor-bc-shelf" aria-labelledby="cor-bc-results">
            <div class="cor-bc-heading">
                <div>
                    <h2 id="cor-bc-results"><?= esc_html($sections[$section][0] ?? ($q ? 'Результаты поиска' : 'Все книги')) ?></h2>
                    <p class="cor-catalog-result-count"><?= esc_html(cor_count(count($results), 'издание', 'издания', 'изданий')) ?><?= $q ? ' по запросу «' . esc_html($q) . '»' : '' ?></p>
                </div>
            </div>
            <?php if (!$results): ?>
                <p class="cor-bc-empty">Ничего не нашлось. Проверьте написание, попробуйте фамилию автора или выберите другой раздел.</p>
            <?php else: ?>
                <ul class="home-journal-grid cor-bc-grid">
                    <?php foreach (array_slice($results, ($page - 1) * $per_page, $per_page) as $book) get_template_part('parts/catalog-book-card', null, ['book' => $book]); ?>
                </ul>
            <?php endif; ?>
            <?php if ($page < $pages): ?>
                <div class="cor-bc-load-more">
                    <a class="information-button" rel="next" href="<?= esc_url(cor_book_catalog_url($params + ['book_page' => $page + 1])) ?>">Загрузить ещё</a>
                    <p class="cor-bc-load-error" role="alert" hidden></p>
                </div>
            <?php endif; ?>
        </section>
    <?php endif; ?>
    </div>
</main>
<?php get_footer(); ?>
