<?php
defined('ABSPATH') || exit;
$book = $args['book'];
$source = $book['id'] ? get_post($book['id']) : null;
$href = $book['href'] ?? cor_first_url($source);
$cover = $source ? get_the_post_thumbnail($source, 'medium', ['alt' => '', 'loading' => 'lazy']) : '';
$fire_volume = array_search($book['slug'], [1 => 'mir-ognennyi-1', 2 => 'mir-ognennyi-2', 3 => 'mir-ognennyi-3'], true);
$credit = array_filter([$book['author'], $book['year']]);
if (!$credit) $credit[] = cor_section_title($book['section']);
?>
<li class="cor-bc-book">
    <a class="cor-bc-card" href="<?= esc_url($href) ?>">
        <div class="journal-visual cor-bc-cover <?= $fire_volume || $cover || $book['cover'] ? 'cor-bc-cover-image' : 'cor-bc-cover-written' ?>" data-collection="<?= esc_attr($book['section']) ?>" aria-hidden="true">
            <?php if ($fire_volume): ?>
                <?php get_template_part('parts/catalog-fire-cover', null, ['volume' => $fire_volume]); ?>
            <?php elseif ($cover): ?>
                <?= $cover ?>
            <?php elseif ($book['cover']): ?>
                <img src="<?= esc_url(get_theme_file_uri($book['cover'])) ?>" alt="" loading="lazy" decoding="async" width="360" height="510">
            <?php else: ?>
                <span class="cor-bc-cover-series"><?= esc_html(cor_book_catalog_sections()[$book['section']][0] ?? cor_section_title($book['section'])) ?></span>
                <span class="cor-bc-cover-title"><?= esc_html($book['cover_title']) ?></span>
                <span class="cor-bc-cover-mark">CA</span>
            <?php endif; ?>
        </div>
        <h3 class="cor-bc-card-title"><?= esc_html($book['title']) ?></h3>
        <div class="cor-bc-credit"><?= esc_html(implode(' · ', $credit)) ?></div>
        <?php if (!empty($book['source_label'])): ?><div class="cor-bc-source"><?= esc_html($book['source_label']) ?></div><?php endif; ?>
    </a>
</li>
