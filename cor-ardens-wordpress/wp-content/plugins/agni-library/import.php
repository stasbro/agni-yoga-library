<?php
defined('ABSPATH') || exit;

function ayl_store($type, $key, $fields) {
    $existing = ayl_find($type, $key);
    $fields['post_type'] = $type;
    if ($existing) $fields['ID'] = $existing;
    $id = wp_insert_post(wp_slash($fields), true);
    if (is_wp_error($id)) throw new RuntimeException($id->get_error_message());
    update_post_meta($id, '_ayl_key', $key);
    return $id;
}

// Called only from the local Playground blueprint; there is no public import endpoint.
function ayl_import_pilot($filename) {
    if (!current_user_can('manage_options')) throw new RuntimeException('Administrator required');
    if (get_option('ayl_pilot_imported')) return;
    $data = json_decode(file_get_contents($filename), true, 512, JSON_THROW_ON_ERROR);
    ayl_register_types();
    $book = $data['book'];
    $book_id = ayl_store('ayl_book', $book['key'], ['post_status' => 'publish',
        'post_title' => $book['title'], 'post_name' => $book['slug'],
        'post_content' => wpautop(esc_html($book['description']))]);
    if (is_wp_error($book_id)) throw new RuntimeException($book_id->get_error_message());
    update_post_meta($book_id, '_ayl_key', $book['key']);
    update_post_meta($book_id, '_ayl_archive', wp_slash($book['archive']));
    $ids = [];
    foreach ($data['pages'] as $page) {
        $html = wp_kses_post($page['html']);
        if ($html !== $page['html']) {
            file_put_contents('/migration/markup-difference.json', wp_json_encode(['before'=>$page['html'],'after'=>$html], JSON_UNESCAPED_UNICODE));
            throw new RuntimeException('Markup requires review: ' . $page['key']);
        }
        $id = ayl_store('ayl_page', $page['key'], ['post_status' => 'publish',
            'post_parent' => $book_id, 'menu_order' => $page['order'], 'post_title' => $page['title'],
            'post_name' => $book['slug'] . '-' . basename(rtrim($page['path'], '/')),
            'post_content' => $html]);
        if (is_wp_error($id)) throw new RuntimeException($id->get_error_message());
        $ids[$page['key']] = $id;
        foreach (['_ayl_key' => $page['key'], '_ayl_path' => $page['path'],
                  '_ayl_label' => $page['label'], '_ayl_source_hash' => $page['source_hash'],
                  '_ayl_notes' => $page['notes']] as $key => $value) {
            update_post_meta($id, $key, wp_slash($value));
        }
        if (get_post($id)->post_content !== $html) throw new RuntimeException('Stored text differs: ' . $page['key']);
    }
    $topic = $data['collection'];
    $refs = [];
    foreach ($topic['refs'] as $ref) {
        $ref['page_id'] = $ids[$ref['page_key']];
        unset($ref['page_key']);
        if (!ayl_resolve_ref($ref)) throw new RuntimeException('Unresolved fragment');
        $refs[] = $ref;
    }
    $collection_id = ayl_store('ayl_collection', $topic['key'], ['post_status' => 'publish',
        'post_title' => $topic['title'], 'post_name' => $topic['key'], 'post_content' => '']);
    if (is_wp_error($collection_id)) throw new RuntimeException($collection_id->get_error_message());
    update_post_meta($collection_id, '_ayl_key', $topic['key']);
    update_post_meta($collection_id, '_ayl_refs', wp_slash($refs));
    $article = $data['article'];
    $article_html = '<!-- wp:paragraph --><p>' . esc_html($article['author']) . '</p><!-- /wp:paragraph -->' . $article['html'];
    $article_id = ayl_store('post', $article['key'], ['post_status' => 'publish',
        'post_title' => $article['title'], 'post_name' => $article['key'], 'post_content' => $article_html]);
    if (is_wp_error($article_id)) throw new RuntimeException($article_id->get_error_message());
    update_post_meta($article_id, '_ayl_key', $article['key']);
    $home_id = ayl_store('page', 'ayl-pilot-home', ['post_status' => 'publish',
        'post_title' => 'Проверочный перенос библиотеки', 'post_content' => '[ayl_pilot]']);
    if (is_wp_error($home_id)) throw new RuntimeException($home_id->get_error_message());
    update_option('show_on_front', 'page');
    update_option('page_on_front', $home_id);
    global $wp_rewrite;
    $wp_rewrite->set_permalink_structure('/journal/%postname%/');
    flush_rewrite_rules(false);
    $report = ['book_id' => $book_id, 'collection_id' => $collection_id, 'article_id' => $article_id,
               'pages' => count($ids), 'notes' => array_sum(array_map(fn($p) => count($p['notes']), $data['pages'])),
               'references' => count($refs), 'page_ids' => $ids,
               'links' => ['book' => get_permalink($book_id), 'collection' => get_permalink($collection_id),
                           'article' => get_permalink($article_id), 'source' => get_permalink($refs[0]['page_id']) . '#' . $refs[0]['block_id']]];
    update_option('ayl_pilot_report', $report, false);
    update_option('ayl_pilot_imported', true, false);
    file_put_contents('/migration/import-report.json', wp_json_encode($report, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
}
