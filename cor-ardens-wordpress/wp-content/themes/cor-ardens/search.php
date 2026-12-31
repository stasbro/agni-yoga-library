<?php
get_header();

$search_url = home_url('/search/');
$query = sanitize_text_field(wp_unslash($_GET['q'] ?? $_GET['s'] ?? ''));
$scopes = [
    'all' => 'Везде',
    'notebooks' => 'Тетради Урусвати',
    'teaching' => 'Агни Йога',
    'grani' => 'Грани Агни Йоги',
    'journal' => 'Журнал',
];
$scope = sanitize_key($_GET['scope'] ?? 'all');
$scope = isset($scopes[$scope]) ? $scope : 'all';
$book_id = absint($_GET['book_id'] ?? 0);
$collection_id = absint($_GET['collection_id'] ?? 0);
$page = max(1, absint($_GET['page'] ?? 1));

$context = [];
$context_label = '';
if ($collection_id || $book_id) {
    $source = get_post($collection_id ?: $book_id);
    if ($source && $source->post_status === 'publish'
        && $source->post_type === ($collection_id ? 'ayl_collection' : 'ayl_book')) {
        $context = [$collection_id ? 'collection_id' : 'book_id' => $source->ID];
        $context_label = ($collection_id ? 'В подборке · ' : 'В книге · ') . get_the_title($source);
    }
    $scope = 'all';
}
$args = ['q' => $query, 'scope' => $scope] + $context;
$has_query = mb_strlen($query) >= 2;
$result = $has_query
    ? (isset($context['collection_id'])
        ? ayl_search_collection($context['collection_id'], $query, $page)
        : ayl_search($query, $page, $scope, $context['book_id'] ?? 0))
    : ['total' => 0, 'results' => [], 'page' => 1, 'pages' => 0];
?>
<main id="app" class="search-page">
    <h1>Поиск по библиотеке</h1>
    <form class="results-search search-with-submit" role="search" action="<?= esc_url($search_url) ?>">
        <label class="search cor-search-field">
            <?= cor_icon('search') ?>
            <input name="q" type="search" value="<?= esc_attr($query) ?>" placeholder="Поиск по библиотеке" aria-label="Поиск по библиотеке">
        </label>
        <?php foreach (array_diff_key($args, ['q' => true]) as $name => $value): ?>
            <input type="hidden" name="<?= esc_attr($name) ?>" value="<?= esc_attr($value) ?>">
        <?php endforeach; ?>
        <button type="submit" class="cor-search-submit">Найти</button>
    </form>
    <?php if ($context): ?>
        <div class="search-context">
            <span><?= esc_html($context_label) ?></span>
            <a href="<?= esc_url(add_query_arg('q', $query, $search_url)) ?>">Искать везде</a>
        </div>
    <?php else: ?>
        <nav class="search-scope-tabs" aria-label="Раздел поиска">
            <?php foreach ($scopes as $key => $label): ?>
                <a href="<?= esc_url(add_query_arg(['q' => $query, 'scope' => $key], $search_url)) ?>" <?= $scope === $key ? 'aria-current="page"' : '' ?>><?= esc_html($label) ?></a>
            <?php endforeach; ?>
        </nav>
    <?php endif; ?>
    <div class="search-response">
        <?php if (!$has_query): ?>
            <p class="search-count"><?= $query === '' ? 'Введите слово или фразу для поиска.' : 'Введите хотя бы два символа.' ?></p>
        <?php elseif (!$result['total']): ?>
            <p class="search-count">Ничего не найдено. Попробуйте изменить запрос<?= $context ? ' или поискать по всей библиотеке' : '' ?>.</p>
        <?php else: ?>
            <p class="search-count">Найдено: <?= (int) $result['total'] ?></p>
            <?php foreach ($result['results'] as $index => $row): ?>
                <article class="search-result">
                    <a class="search-result-card" href="<?= esc_url($row['url']) ?>">
                        <div class="search-result-source"><span class="search-result-number"><?= ((int)$result['page'] - 1) * 10 + $index + 1 ?>.</span> <?= cor_search_mark($row['book'] . ' · ' . $row['title'], $query) ?></div>
                        <p data-verbatim><?= cor_search_mark($row['snippet'], $query) ?></p>
                    </a>
                </article>
            <?php endforeach; ?>
        <?php endif; ?>
    </div>
    <?php cor_number_paging((int) $result['page'], (int) $result['pages'],
        fn($i) => add_query_arg($args + ['page' => $i], $search_url), 'Страницы результатов', 'search-pagination'); ?>
</main>
<?php get_footer(); ?>
