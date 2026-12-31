<?php
get_header();
$slug = get_post_field('post_name', get_queried_object_id());
$section = in_array($slug, ['agni-yoga', 'grani', 'mahatma', 'shelf'], true);
$classes = $slug === 'urusvati' ? 'notebook-catalog-page' : ($section ? 'home figma-pages section-page section-' . $slug : (in_array($slug, ['privacy', 'personal-data'], true) ? 'legal-page' : 'figma-pages information-page'));
if ($slug === 'favorites') $classes .= ' favorites-page';
if ($slug === 'slovari-agni-yogi') $classes .= ' dictionary-guide-page';

$parent_id = is_page() ? wp_get_post_parent_id(get_queried_object_id()) : 0;
$parent = $parent_id ? get_post($parent_id) : null;
$mahatma_material = $parent instanceof WP_Post && $parent->post_name === 'mahatma' && !$parent->post_parent;
?>
<?php if ($slug === 'mahatma'): ?>
<nav class="cor-mahatma-toc" aria-label="Оглавление страницы" hidden>
    <button class="cor-mahatma-toc-trigger" type="button" aria-expanded="false" aria-controls="cor-mahatma-toc-panel">
        <span class="cor-mahatma-toc-label"><span class="cor-mahatma-toc-number" aria-hidden="true" hidden></span><span class="cor-mahatma-toc-title">Оглавление</span></span>
        <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"><path d="m5.5 7.5 4.5 5 4.5-5"/></svg>
    </button>
    <div id="cor-mahatma-toc-panel" class="cor-mahatma-toc-panel" inert>
        <ol class="cor-mahatma-toc-list"></ol>
    </div>
</nav>
<?php endif; ?>
<main id="app" class="<?= esc_attr($classes) ?>">
<?php if ($slug === 'mahatma'): ?>
    <?php
    require __DIR__.'/views/sections/mahatma.php';
    if (str_contains(get_post_field('post_content', get_queried_object_id()), 'id="mahatma-materials"')) {
        the_post();
        the_content();
    }
    ?>
<?php elseif ($section && is_file(__DIR__.'/views/sections/'.$slug.'.html')): ?>
    <?= cor_local_html(file_get_contents(__DIR__.'/views/sections/'.$slug.'.html')) ?>
<?php elseif (have_posts()): ?>
    <?php while (have_posts()): the_post(); ?>
        <?php if ($mahatma_material): ?>
            <nav class="cor-breadcrumb" aria-label="Хлебные крошки">
                <ol>
                    <li><a href="<?= esc_url(home_url('/')) ?>">Главная</a></li>
                    <li><svg aria-hidden="true" viewBox="0 0 16 16"><path d="m6 4 4 4-4 4"/></svg><a href="<?= esc_url(get_permalink($parent)) ?>">Письма Махатм</a></li>
                    <li><svg aria-hidden="true" viewBox="0 0 16 16"><path d="m6 4 4 4-4 4"/></svg><span aria-current="page"><?= esc_html(get_the_title()) ?></span></li>
                </ol>
            </nav>
        <?php endif; ?>
        <h1><?php the_title(); ?></h1>
        <?php if ($slug === 'urusvati'): ?>
            <p class="notebook-catalog-range">1920-1955 гг.</p>
            <?php the_content(); ?>
        <?php else: ?>
            <div class="information-copy reading-copy">
                <?php if ($mahatma_material): ?>
                    <?php
                    $content = preg_replace('~<p>\s*<a href="/mahatma/\#mahatma-materials">К материалам о Письмах Махатм</a>\s*</p>~u', '', get_the_content(), 1);
                    $content = preg_replace('~<div class="mahatma-sources"[^>]*>.*?</div>~s', '', $content, 1);
                    echo str_replace(']]>', ']]&gt;', apply_filters('the_content', $content));
                    ?>
                <?php else: ?>
                    <?php the_content(); ?>
                <?php endif; ?>
            </div>
            <?php if ($mahatma_material) cor_mahatma_book_card(); ?>
        <?php endif; ?>
    <?php endwhile; ?>
<?php else: ?>
    <h1>Страница не найдена</h1>
<?php endif; ?>
</main>
<?php get_footer(); ?>
