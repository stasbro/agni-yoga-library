<?php
defined('ABSPATH') || exit;

$material = $args['material'] ?? null;
$refs = $args['refs'] ?? [];
if (!$material) {
    echo '<p role="status">В этой подборке пока нет материалов.</p>';
    return;
}
$material_refs = ayl_collection_item_refs(get_queried_object_id(), $refs, $material);
foreach ($material_refs as $index => $ref) {
    $html = $ref ? ayl_resolve_ref($ref) : null;
    if (!$html) {
        echo '<p role="status">Отрывок требует редакторской проверки: сохранённую привязку не удалось открыть.</p>';
        continue;
    }
    echo '<div class="ayl-copy text rich-text reading-copy" data-verbatim>'.
        ayl_render_notes(wp_kses_post($html), $ref['page_id'], 'collection-'.$index).'</div>';
    echo ayl_source_citation($ref);
}
$excerpt = !$material_refs && function_exists('ayl_forum_excerpt') ? ayl_forum_excerpt(get_queried_object_id(), $material) : null;
if (!empty($excerpt['text'])) {
    echo '<div class="ayl-copy text rich-text reading-copy" data-verbatim>';
    foreach (preg_split('/\R\s*\R/u', trim($excerpt['text'])) as $paragraph) {
        echo '<p>'.nl2br(esc_html(trim($paragraph)), false).'</p>';
    }
    echo '</div>';
    $links = [];
    foreach ($excerpt['links'] as $path => $anchor) {
        if (!preg_match('~^books/tetrad-([\p{L}0-9-]+)/[\p{L}0-9-]+/$~uD', $path, $parts)) continue;
        $page_id = ayl_route_id('/'.$path);
        $page = $page_id ? get_post($page_id) : null;
        if (!$page || $page->post_type !== 'ayl_page' || $page->post_status !== 'publish' || !$page->post_parent || get_post_status($page->post_parent) !== 'publish') continue;
        $fragment = $anchor && str_contains($page->post_content, 'id="'.$anchor.'"') ? '#'.rawurlencode($anchor) : '';
        $prefix = !empty($excerpt['link_label']) ? ($links ? 'Конец раздела' : $excerpt['link_label']).' · ' : '';
        $label = $prefix.($anchor ? '' : 'Для сверки · ').'Тетрадь № '.$parts[1].', '.get_the_title($page_id);
        $links[] = '<a class="source-link" href="'.esc_url(add_query_arg(['from-collection'=>get_post_meta(get_queried_object_id(),'_ayl_key',true),'collection-post'=>$material['id']],get_permalink($page_id)).$fragment).'">'.esc_html($label).'</a>';
    }
    echo implode(' ', $links);
} elseif (!$material_refs) {
    $candidates = [];
    foreach ($material['sources'] ?? [] as $source) {
        $path = (string) ($source['path'] ?? '');
        if (!preg_match('~^books/[\p{L}\p{N}-]+/[\p{L}\p{N}-]+/$~uD', $path)) continue;
        $id = ayl_route_id('/'.$path);
        $page = $id ? get_post($id) : null;
        if (!$page || $page->post_type !== 'ayl_page' || $page->post_status !== 'publish'
            || !$page->post_parent || get_post_status($page->post_parent) !== 'publish') continue;
        $candidates[$id] = 'Тетрадь № '.($source['notebook'] ?? '').', разворот '.($source['page'] ?? '');
    }
    if ($candidates) {
        echo '<p class="collection-unmatched" role="status">Страница в библиотеке найдена, но точный отрывок ещё не подтверждён.</p><ul>';
        foreach ($candidates as $id => $label) {
            echo '<li><a class="source-link" href="'.esc_url(get_permalink($id)).'">'.esc_html($label).'</a> (для сверки)</li>';
        }
        echo '</ul>';
    } else {
        echo '<p class="collection-unmatched" role="status">Подтверждённый источник этого материала в библиотеке не найден.</p>';
    }
}
