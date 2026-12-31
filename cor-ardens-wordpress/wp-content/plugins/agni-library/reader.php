<?php
defined('ABSPATH') || exit;
$post = get_queried_object();
$kind = $post->post_type;
$report = get_option('ayl_pilot_report', []);
?><!doctype html>
<html <?php language_attributes(); ?>><head><meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><?php echo esc_html(get_the_title($post)); ?> — проверочный перенос</title>
<?php wp_head(); ?>
<link rel="stylesheet" href="<?php echo esc_url(plugins_url('reader.css', __FILE__)); ?>">
<?php if (is_readable(get_theme_file_path("symphony-preview.css"))): ?><link rel="stylesheet" href="<?php echo esc_url(get_theme_file_uri("symphony-preview.css")); ?>"><?php endif; ?>
<link rel="stylesheet" href="<?php echo esc_url(plugins_url('assets/notebook-colors.css', __FILE__)); ?>">
</head><body class="ayl-prototype">
<?php wp_body_open(); ?>
<header class="ayl-top"><a href="<?php echo esc_url(home_url('/')); ?>">Библиотека · прототип</a>
<?php if (current_user_can('edit_post', $post->ID)): ?><a href="<?php echo esc_url(get_edit_post_link($post->ID)); ?>">Редактировать</a><?php endif; ?></header>
<main class="ayl-reader">
<?php if ($kind === 'ayl_page'):
    $book_id = $post->post_parent;
    $pages = ayl_pages($book_id);
    $position = array_search($post->ID, array_column($pages, 'ID'), true);
    ?><a class="ayl-back" href="<?php echo esc_url(get_permalink($book_id)); ?>"><?php echo esc_html(get_the_title($book_id)); ?> · содержание</a>
<?php elseif ($kind === 'ayl_collection'): ?><p class="ayl-caption">Подборка · текст из источника</p><?php endif; ?>
<h1><?php echo esc_html(get_the_title($post)); ?></h1>
<?php if ($kind === 'ayl_book'): ?>
<div class="ayl-copy"><?php echo wp_kses_post($post->post_content); ?></div>
<p class="ayl-caption">Полная тетрадь, включая сведения об источнике. Примечания открываются по нажатию на номер.</p>
<ol class="ayl-toc">
<?php foreach (ayl_pages($post->ID) as $page):
    $opening = wp_strip_all_tags(preg_replace('/<span class="[^"]*docx-note-ref[^"]*">.*?<\/span>/s', '', $page->post_content)); ?>
<li><a href="<?php echo esc_url(get_permalink($page)); ?>"><?php echo esc_html($page->post_title); ?><small><?php echo esc_html(wp_html_excerpt($opening, 140, '…')); ?></small></a></li>
<?php endforeach; ?></ol>
<?php elseif ($kind === 'ayl_page'): ?>
<article class="ayl-copy"><?php echo ayl_render_notes(wp_kses_post($post->post_content), $post->ID, 'page-' . $post->ID); ?></article>
<nav class="ayl-paging" aria-label="Страницы тетради">
<?php if ($position > 0): ?><a href="<?php echo esc_url(get_permalink($pages[$position - 1])); ?>">← <?php echo esc_html($pages[$position - 1]->post_title); ?></a><?php endif; ?>
<?php if ($position !== false && isset($pages[$position + 1])): ?><a href="<?php echo esc_url(get_permalink($pages[$position + 1])); ?>"><?php echo esc_html($pages[$position + 1]->post_title); ?> →</a><?php endif; ?></nav>
<?php elseif ($kind === 'ayl_collection'):
    foreach (get_post_meta($post->ID, '_ayl_refs', true) ?: [] as $index => $ref):
        $html = ayl_resolve_ref($ref);
        $source = get_post((int) $ref['page_id']);
        if (!$html): ?><p role="status">Отрывок требует редакторской проверки: исходный абзац удалён или его идентификатор изменён.</p>
        <?php else: ?>
        <article class="ayl-copy" data-source-fragment="<?php echo esc_attr($ref['block_id']); ?>">
        <?php echo ayl_render_notes(wp_kses_post($html), $source->ID, 'collection-' . $index); ?><p class="ayl-omission">[...]</p></article>
        <?php endif;
        if ($source && $source->post_status === 'publish'): ?>
        <a class="ayl-source" href="<?php echo esc_url(get_permalink($source) . '#' . $ref['block_id']); ?>">Из <?php echo esc_html(preg_replace('/^Тетрадь/u', 'Тетради', get_the_title($source->post_parent))); ?>, <?php echo esc_html(get_post_meta($source->ID, '_ayl_label', true)); ?> стр. →</a>
        <?php endif;
    endforeach;
endif; ?>
</main><footer class="ayl-footer">Локальный проверочный перенос · аккаунты и закладки рабочего сайта не подключены</footer>
<script src="<?php echo esc_url(plugins_url('reader.js', __FILE__)); ?>" defer></script>
<?php wp_footer(); ?></body></html>
