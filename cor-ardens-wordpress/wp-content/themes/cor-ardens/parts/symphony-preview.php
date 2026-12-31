<?php
defined('ABSPATH') || exit;

/** Reviewed headwords used instead of automatic quote labels on the pilot pages. */
function cor_symphony_preview(WP_Post $page): array {
    $config = [
        'agni-yoga-489' => [
            ['Риши', ['Риши'], 67, [4]],
        ],
        'agni-yoga-144' => [
            ['Лейденская банка', ['Лейденской банкой'], 61, [23]],
            ['Первичная Материя', ['Первичной Материи', 'Первичная Материя'], 61, [24]],
            ['Фохат', ['Фохат'], 61, [26, 27]],
        ],
    ];
    if ($page->post_type!=='ayl_page' || !isset($config[$page->post_name])
        || get_post_field('post_name',$page->post_parent)!=='agni-yoga') return [];

    $paragraph = (int)get_post_meta($page->ID,'_ayl_label',true);
    $source_pages = [];
    $entries = [];
    $plain = static fn($html) => trim(preg_replace('/[\s\x{00a0}\x{202f}]+/u', ' ', html_entity_decode(wp_strip_all_tags($html), ENT_QUOTES | ENT_HTML5, 'UTF-8')));

    foreach ($config[$page->post_name] as [$title,$forms,$number,$indices]) {
        if (!array_key_exists($number,$source_pages)) {
            $source_page = get_post(ayl_find('ayl_page','simfoniya-agni-yogi-1:'.$number));
            $source_pages[$number] = $source_page && $source_page->post_status==='publish'
                && get_post_status($source_page->post_parent)==='publish'
                && get_post_field('post_name',$source_page->post_parent)==='simfoniya-agni-yogi-1'
                ? [get_permalink($source_page),ayl_blocks($source_page->post_content)] : null;
        }
        if (!$source_pages[$number]) continue;
        [$url,$blocks] = $source_pages[$number];
        if (!$url) continue;
        $prefix = 'ayl-simfoniya-agni-yogi-1-'.$number.'-';
        $anchor = $prefix.$indices[0];
        $lines = [];
        foreach ($indices as $index) {
            if (empty($blocks[$prefix.$index])) continue 2;
            $lines[] = $plain($blocks[$prefix.$index]);
        }
        if (!preg_match('~^§\h*'.$paragraph.'\.\h*.+?[.!?…]{2,}\h+[–—]\h+(.+)$~u',$lines[0],$parts)) continue;
        $lines[0] = preg_replace('~^'.preg_quote($title,'~').'\h+[–—]\h+~u','',$parts[1],1);
        $entries[] = [
            'title'=>$title,
            'forms'=>$forms,
            'text'=>implode("\n\n",$lines),
            'sourceLabel'=>'«Симфония Агни Йоги», том I · стр. '.$number,
            'url'=>$url.'#'.$anchor,
        ];
    }
    return $entries;
}

/** Return only source-confirmed notes for this edition and passage. */
function cor_symphony_glossary(WP_Post $page, string $volume): array {
    if ($page->post_type !== 'ayl_page' || !preg_match('~\A[a-z0-9-]+\z~D', $volume)) return [];
    $file = __DIR__.'/symphony-glossary/'.$volume.'.json';
    if (!is_readable($file)) return [];
    $data = json_decode(file_get_contents($file), true);
    $entries = cor_symphony_preview($page);
    $used = array_fill_keys(array_map(static fn($e) => substr($e['url'], strrpos($e['url'], '#')), $entries), true);
    foreach ($data[$page->post_name] ?? [] as $entry) {
        $path = $entry['path'];
        if (!preg_match('~\A/books/simfoniya-agni-yogi-[1-3]/[0-9]+/#ayl-simfoniya-agni-yogi-[0-9-]+\z~D', $path)) continue;
        $anchor = strstr($path, '#');
        if (isset($used[$anchor])) continue;
        $used[$anchor] = true;
        $entry['url'] = home_url($path);
        unset($entry['path']);
        $entries[] = $entry;
    }
    return $entries;
}

/** Contextual matches to the user-supplied electronic edition, with exact source anchors. */
function cor_spravochnik_glossary(WP_Post $page, string $volume): array {
    if ($page->post_type !== 'ayl_page' || !preg_match('~\A[a-z0-9-]+\z~D', $volume)) return [];
    $book = get_page_by_path('spravochnik-agni-yogi', OBJECT, 'ayl_book');
    if (!$book || $book->post_status !== 'publish') return [];
    $dir = __DIR__.'/spravochnik-glossary';
    $file = $dir.'/'.$volume.'.json';
    if (!is_readable($file)) return [];
    $data = json_decode(file_get_contents($file), true);
    $entries = []; $loaded = []; $notes = [];
    foreach ($data[$page->post_name] ?? [] as [$number, $id, $forms]) {
        $number = (int)$number; $id = (int)$id;
        if ($number < 1 || $id < 1) continue;
        if (!isset($loaded[$number])) {
            $source = $dir.'/definitions/'.$number.'.json';
            $loaded[$number] = is_readable($source) ? (json_decode(file_get_contents($source), true) ?: []) : [];
        }
        $item = $loaded[$number][$id] ?? null;
        if (!$item || empty($item['text'])) continue;
        $bucket = intdiv($id, 1000);
        if (!isset($notes[$bucket])) {
            $file = $dir.'/popover/'.$bucket.'.json';
            $notes[$bucket] = is_readable($file) ? (json_decode(file_get_contents($file), true) ?: []) : [];
        }
        $compiled = $notes[$bucket][$id] ?? null;
        $typography = static fn($text) => function_exists('cor_new_book_typography')
            ? html_entity_decode(cor_new_book_typography(esc_html($text), 'spravochnik-agni-yogi'), ENT_QUOTES|ENT_HTML5, 'UTF-8') : $text;
        $entry = [
            'title'=>$item['title'], 'forms'=>$forms,
            'text'=>$typography($item['text']),
            'sourceLabel'=>'Открыть статью «'.$item['title'].'»',
            'url'=>home_url('/books/spravochnik-agni-yogi/'.$number.'/?entry='.$id),
        ];
        if (is_array($compiled)) {
            $entry['notes'] = [];
            foreach ($compiled['notes'] ?? [] as $note) {
                if (empty($note['text']) || empty($note['id']) || empty($note['page'])) continue;
                $entry['notes'][] = [
                    'text'=>$typography($note['text']), 'title'=>$note['title'],
                    'related'=>(int)$note['id'] !== $id,
                    'url'=>home_url('/books/spravochnik-agni-yogi/'.(int)$note['page'].'/?entry='.(int)$note['id']),
                ];
            }
            $entry['incomplete'] = !empty($compiled['incomplete']);
            $entry['more'] = !empty($compiled['more']);
            $entry['text'] = $entry['notes'] ? $entry['notes'][0]['text'] : $typography($compiled['fallback'] ?: 'В справочнике нет отдельного толкования.');
        }
        $entries[] = $entry;
    }
    return $entries;
}
