<?php
defined('ABSPATH') || exit;

// Reusable editorial widget. Put a list of links inside [cor_related_reading].
add_shortcode('cor_related_reading', function ($atts, $content = null) {
    if ($content === null) return '';
    $links = wp_kses(trim($content), [
        'ul' => [],
        'li' => [],
        'a' => ['href' => true],
    ]);
    if (!str_contains($links, 'href=')) return '';

    $id = wp_unique_id('cor-related-reading-');
    return '<aside class="cor-related-reading" aria-labelledby="' . esc_attr($id) . '">'
        . '<h2 id="' . esc_attr($id) . '">' . esc_html('Ещё по теме') . '</h2>'
        . $links . '</aside>';
});
