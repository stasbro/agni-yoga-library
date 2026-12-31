<?php
defined('ABSPATH') || exit;

// Match only the catalog root. Individual /books/{title}/{part}/ routes are owned by the library plugin.
add_action('parse_request', static function (WP $wp) {
    if (in_array($wp->request, ['books', 'books/listy-dnevnika'], true)) $wp->query_vars = ['post_type' => 'ayl_book'];
}, 2);
function cor_is_diary_catalog(): bool {
    global $wp;
    return ($wp->request ?? '') === 'books/listy-dnevnika';
}

add_filter('template_include', static function ($template) {
    return cor_is_diary_catalog() ? get_theme_file_path('listy-dnevnika.php') : $template;
});
add_filter('redirect_canonical', static function ($url) {
    return cor_is_diary_catalog() ? false : $url;
});

add_action('pre_get_posts', static function (WP_Query $query) {
    if (!$query->is_main_query() || !$query->is_post_type_archive('ayl_book')) return;
    // The catalog builds its own sections from all available book records.
    $query->set('posts_per_page', 1);
    $query->set('no_found_rows', true);
});
add_filter('post_type_archive_link', static function ($url, $type) {
    return $type === 'ayl_book' ? home_url('/books/') : $url;
}, 10, 2);
add_filter('document_title_parts', static function ($parts) {
    if (is_post_type_archive('ayl_book')) $parts['title'] = cor_is_diary_catalog() ? 'Листы дневника' : 'Книги';
    return $parts;
});
add_action('wp_enqueue_scripts', static function () {
    if (!is_post_type_archive('ayl_book')) return;
    wp_enqueue_style('cor-book-catalog', get_theme_file_uri('book-catalog.css'), ['cor-visual-refresh'], filemtime(get_theme_file_path('book-catalog.css')));
});

function cor_roerich_diary_book(int $volume): ?WP_Post {
    if ($volume < 1 || $volume > 3) return null;
    $book = get_page_by_path('listy-dnevnika-nkr-' . $volume, OBJECT, 'ayl_book');
    return $book instanceof WP_Post && $book->post_status === 'publish'
        && (get_post_meta($book->ID, '_ayl_published_edition', true) || (wp_get_environment_type() === 'local' && get_post_meta($book->ID, '_ayl_local_edition', true))) ? $book : null;
}

function cor_book_catalog_sections(): array {
    return [
        'shelf' => ['Худлит', 'Посвящение и Две жизни.'],
        'agni-yoga' => ['Агни Йога', 'Книги Живой Этики.'],
        'mahatma' => ['Письма Махатм', 'Письма и тематические издания.'],
        'grani' => ['Грани Агни Йоги', 'Записи Бориса Абрамова по годам.'],
        'urusvati' => ['Тетради Урусвати', 'Тетради записей Елены Рерих.'],
        'nikolai' => ['Николай Рерих', 'Очерк, дневник, путешествие: книги и собрания текстов.'],
        'yuri' => ['Юрий Рерих', 'Письма, научные труды и путевые записи.'],
        'svetoslav' => ['Святослав Рерих', 'Беседы, статьи и выступления об искусстве.'],
        'contemporaries' => ['Современники Рерихов', 'Книги шести авторов из «Рериховской библиотеки».'],
        'vivekananda' => ['Философия йоги', ''],
        'doctrine' => ['Тайная доктрина', ''],
        'letters' => ['Письма Е. И. Рерих', ''],
        'symphony' => ['Симфония Агни Йоги', ''],
        'spravochnik-agni-yogi' => ['Справочник Агни Йоги', 'Толковый словарь и указатели.'],
        'kriptogrammy-vostoka' => ['Криптограммы Востока', ''],
        'osnovy-buddizma' => ['Основы буддизма', ''],
        'naputstvie-vozhdyu' => ['Напутствие Вождю', ''],
        'temple' => ['Учение Храма', ''],
        'pisma-zhivogo-usopshego' => ['Письма живого усопшего', ''],

    ];
}

// The catalog and the global menu use the same section titles and routes.
function cor_book_catalog_menu_links(): string {
    $html = '';
    $pages = [
        'agni-yoga' => '/agni-yoga/', 'grani' => '/grani/', 'vivekananda' => '/books/filosofiya-yogi/1/',
        'kriptogrammy-vostoka' => '/books/kriptogrammy-vostoka/intro-1/', 'osnovy-buddizma' => '/books/osnovy-buddizma/intro-1/',
        'spravochnik-agni-yogi' => '/books/spravochnik-agni-yogi/1/',
        'naputstvie-vozhdyu' => '/books/naputstvie-vozhdyu/1/', 'pisma-zhivogo-usopshego' => '/books/pisma-zhivogo-usopshego/1/',
    ];
    foreach (cor_book_catalog_sections() as $key => [$label]) {
        $url = isset($pages[$key]) ? home_url($pages[$key]) : cor_book_catalog_heading_url($key);
        $html .= '<a href="' . esc_url($url) . '">' . esc_html($label) . '</a>';
    }
    return $html;
}

function cor_book_catalog_heading_url(string $key): string {
    $pages = ['urusvati' => '/urusvati/', 'mahatma' => '/mahatma/'];
    return isset($pages[$key]) ? home_url($pages[$key]) : cor_book_catalog_url(['catalog_section' => $key]);
}

// Catalog-only grouping: reader routes and source taxonomy remain untouched.
function cor_book_catalog_shelf_section(string $slug, string $series): string {
    if (in_array($series, ['lives', 'haich'], true)) return 'shelf';
    if (in_array($series, ['vivekananda', 'doctrine', 'letters', 'symphony'], true)) return $series;
    if ($slug === 'spravochnik-agni-yogi') return $slug;
    if (str_starts_with($slug, 'uchenie-hrama-')) return 'temple';
    if (in_array($slug, ['kriptogrammy-vostoka', 'osnovy-buddizma', 'naputstvie-vozhdyu', 'pisma-zhivogo-usopshego'], true)) return $slug;
    return 'shelf';
}

function cor_book_catalog_normalize(string $text): string {
    return str_replace('ё', 'е', mb_strtolower($text, 'UTF-8'));
}

function cor_book_catalog_arg(string $key): string {
    $value = $_GET[$key] ?? '';
    return is_string($value) ? mb_substr(sanitize_text_field(wp_unslash($value)), 0, 100) : '';
}

function cor_book_catalog_url(array $params = []): string {
    $params = array_filter($params, static fn($value) => $value !== '' && $value !== null);
    return home_url('/books/') . ($params ? '?' . http_build_query($params, '', '&', PHP_QUERY_RFC3986) : '');
}

function cor_book_catalog_records(): array {
    $section_labels = cor_book_catalog_sections();
    $series_covers = [];
    foreach (['catalog-series-covers', 'catalog-agni-extra-covers', 'catalog-roerich-covers', 'catalog-contemporaries-covers', 'catalog-notebook-covers'] as $manifest) {
        $file = get_theme_file_path($manifest . '.json');
        $covers = is_readable($file) ? json_decode(file_get_contents($file), true) : null;
        if (is_array($covers)) $series_covers += $covers;
    }

    $authors = [
        'grani' => 'Борис Абрамов', 'urusvati' => 'Елена Рерих',
        'mahatma' => 'Мория, Кут Хуми',
        'vivekananda' => 'Свами Вивекананда', 'doctrine' => 'Елена Блаватская',
        'letters' => 'Елена Рерих', 'lives' => 'Конкордия Антарова', 'haich' => 'Элизабет Хейч',
        'kriptogrammy-vostoka' => 'Елена Рерих', 'osnovy-buddizma' => 'Елена Рерих',
        'pisma-zhivogo-usopshego' => 'Эльза Баркер',
    ];
    $images = [
        'pisma-makhatm' => 'home-imgM1.png', 'kriptogrammy-vostoka' => 'home-imgImage81.png',
        'osnovy-buddizma' => 'home-imgImage82.png', 'naputstvie-vozhdyu' => 'home-imgImage49.png',
        'uchenie-hrama-1' => 'temple-cover.png', 'uchenie-hrama-2' => 'temple-cover.png',
        'pisma-zhivogo-usopshego' => 'barker-cover.png',
        'spravochnik-agni-yogi' => 'spravochnik-cover.jpg',
    ];
    $arrivals = cor_arrivals();
    $series_by_slug = [];
    foreach ($arrivals as $group => $series) {
        foreach ($series['parts'] as $slug => $part) $series_by_slug[$slug] = $group;
    }
    $records = [];
    $native = [];
    $native_sources = [];
    foreach (cor_books() as $book) {
        if ($book->post_password !== '' || get_post_meta($book->ID, '_ayl_hidden_catalog', true)) continue;
        $slug = $book->post_name;
        $native[$slug] = true;
        $imported = get_post_meta($book->ID, '_ayl_local_edition', true);
        if ($imported && wp_get_environment_type() !== 'local') continue;
        $catalog = ($imported || get_post_meta($book->ID, '_ayl_published_edition', true)) ? (get_post_meta($book->ID, '_ayl_catalog', true) ?: []) : [];
        $source = $catalog['url'] ?? '';
        $source_path = $source ? (string) wp_parse_url($source, PHP_URL_PATH) : '';
        if ($source_path !== '') $native_sources[$source_path] = true;
        $section = cor_section($book->ID);
        if (!isset($section_labels[$section])) $section = 'shelf';
        $series = $series_by_slug[$slug] ?? '';
        if ($section === 'shelf') $section = cor_book_catalog_shelf_section($slug, $series);
        $archive = get_post_meta($book->ID, '_ayl_archive', true) ?: [];
        $author = trim((string) ($archive['author'] ?? $authors[$slug] ?? $authors[$series] ?? $authors[$section] ?? ''));
        $asset = $images[$slug] ?? ($series ? 'arrivals/' . $arrivals[$series]['cover'] : '');
        $small_asset = $asset ? 'assets/catalog-covers/' . pathinfo($asset, PATHINFO_FILENAME) . '.jpg' : '';
        if ($small_asset && !is_file(get_theme_file_path($small_asset))) $small_asset = 'assets/' . $asset;
        $small_asset = $series_covers[$slug] ?? $series_covers[$source_path] ?? $small_asset;
        $title = get_the_title($book);
        $year = '';
        if ($section === 'agni-yoga' || $section === 'grani') {
            $title = preg_replace('/[.\s]+((?:19|20)\d{2})$/u', '', $title, 1, $count);
            if ($count) $year = substr($book->post_title, -4);
        }
        $title = [
            'zov' => 'Листы сада Мории. Зов',
            'ozarenie' => 'Листы сада Мории II. Озарение',
        ][$slug] ?? $title;
        $cover_title = $title;
        if ($section === 'urusvati' && preg_match('/^Тетрадь №\s*([\d.]+)/u', $title, $number)) $cover_title = '№ ' . $number[1];
        if ($section === 'grani' && $year) $cover_title = $year;
        $search = cor_book_catalog_normalize(implode(' ', [$title, $book->post_title, $author, $section_labels[$section][0]]));
        $records[] = [
            'id' => $book->ID, 'slug' => $slug, 'title' => $title, 'cover_title' => $cover_title,
            'section' => $section, 'series' => $series, 'author' => $author,
            'cover' => $small_asset, 'year' => $year, 'date' => $book->post_date_gmt,
            'search' => $search, 'sort_title' => cor_book_catalog_normalize($book->post_title),
        ];
    }
    foreach (file(get_theme_file_path('roerich-sources.tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) ?: [] as $line) {
        [$section, $author, $title, $path, $native_slug] = array_pad(explode('|', $line), 5, '');
        if (($native_slug && isset($native[$native_slug])) || isset($native_sources[$path])) continue;
        $diary = $path === '/n-k-rerikh/n-k-roerich-1';
        $records[] = [
            'id' => 0, 'slug' => basename($path), 'title' => $title, 'cover_title' => $title,
            'section' => $section, 'series' => '', 'author' => $author, 'cover' => $series_covers[$path] ?? '', 'year' => '', 'date' => '',
            'href' => $diary ? home_url('/books/listy-dnevnika/') : 'https://roerich-lib.ru'.$path,
            'source_label' => $diary ? (cor_roerich_diary_book(1) && cor_roerich_diary_book(2) && cor_roerich_diary_book(3) ? '3 тома' : '3 тома · читать у источника') : 'У источника',
            'search' => cor_book_catalog_normalize("$title $author"), 'sort_title' => cor_book_catalog_normalize($title),
        ];
    }
    return $records;
}

function cor_book_catalog_match(array $book, array $terms): bool {
    foreach ($terms as $term) {
        if (!str_contains($book['search'], $term)) return false;
    }
    return true;
}

function cor_book_catalog_shelf(array $records, string $section): array {
    $books = array_values(array_filter($records, static fn($book) => $book['section'] === $section));
    if (in_array($section, ['agni-yoga', 'grani'], true)) {
        usort($books, static fn($a, $b) => $a['id'] <=> $b['id']);
    } elseif ($section === 'shelf') {
        usort($books, static fn($a, $b) => ($a['slug'] !== 'posvyashchenie') <=> ($b['slug'] !== 'posvyashchenie') ?: strnatcmp($a['slug'], $b['slug']));
    } elseif ($section === 'mahatma') {
        usort($books, static fn($a, $b) => $a['id'] <=> $b['id']);
    } elseif (in_array($section, ['urusvati', 'doctrine', 'letters', 'symphony', 'temple'], true)) {
        usort($books, static fn($a, $b) => strnatcmp($a['slug'], $b['slug']));
    }
    return $books;
}
