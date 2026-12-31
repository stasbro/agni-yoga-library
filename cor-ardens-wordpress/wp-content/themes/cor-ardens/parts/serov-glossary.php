<?php
defined('ABSPATH') || exit;

/** The EPUB marks these glossary terms with an asterisk. Match only those marks. */
function cor_serov_glossary_notes(string $html): array {
    $terms = [
        'авидьи' => 2,
        'авитчи' => 3,
        'агностиками' => 4,
        'адвайты' => 5,
        'акаша' => 7,
        'аллотропическая' => 8,
        'браме' => 13,
        'братья тьмы' => 15,
        'буддхи' => 18,
        'бхикшу' => 16,
        'веданты' => 19,
        'врил' => 22,
        'гольбах' => 24,
        'дикшита' => 26,
        'дхиан-чоханы' => 28,
        'дэвачан' => 31,
        'инициатор' => 32,
        'ишвара' => 33,
        'йога-видьи' => 34,
        'книге жизней' => 36,
        'кхандхака' => 38,
        'майяви-рупа' => 45,
        'мамо-чоханы' => 46,
        'манасом' => 47,
        'манвантары' => 50,
        'мары' => 51,
        'маха-юги' => 54,
        'месмеризму' => 58,
        'некроманта' => 60,
        'неофиты' => 61,
        'обскурации' => 62,
        'парабрахман' => 64,
        'пионер' => 65,
        'планетными духами' => 66,
        'позитивист' => 69,
        'пополь-вух' => 70,
        'пракрити' => 71,
        'пралайи' => 72,
        'пуруши' => 73,
        'риши' => 74,
        'рупа' => 75,
        'садху' => 76,
        'самадхи' => 80,
        'самбуддха' => 81,
        'самкхары' => 82,
        'саньясинов' => 79,
        'сезам' => 86,
        'скандами' => 88,
        'скандха' => 88,
        'татхагаты' => 91,
        'урувелле' => 94,
        'чохана' => 53,
        'чоханы тьмы' => 67,
        'шабероны' => 101,
        'шаммарам' => 102,
        'шанкарачарьи' => 100,
        'шастрам' => 103,
        'элементалов' => 108,
        'эон' => 111,
    ];
    $notes = [];
    if (!str_contains($html, '<strong>*</strong>')) return [$html, $notes];
    $glossary = get_post(ayl_find('ayl_page', 'filosofskie-aforizmy-mahatm:85'));
    if (!$glossary || $glossary->post_status !== 'publish') return [$html, $notes];
    $entries = ayl_blocks($glossary->post_content);
    $continuations = [47 => [48, 49], 67 => [68], 91 => [92]];

    $html = preg_replace_callback('~(<em>([^<>]+)</em>)<strong>\*</strong>~u',
        static function ($m) use ($terms, $entries, $continuations, &$notes) {
            $term = mb_strtolower(html_entity_decode($m[2], ENT_QUOTES | ENT_HTML5, 'UTF-8'));
            $term = preg_replace('~^[\s«»]+|[\s«»]+$~u', '', str_replace('ё', 'е', $term));
            $index = $terms[$term] ?? 0;
            $entry = $entries['ayl-serov-85-'.$index] ?? '';
            if (!$entry || !preg_match('~<strong>.*?</strong>~s', $entry)) return $m[1];
            $number = 1000 + $index;
            if (isset($notes[$number])) return $m[1];
            foreach ($continuations[$index] ?? [] as $extra) {
                $entry .= $entries['ayl-serov-85-'.$extra] ?? '';
            }
            // Avoid duplicating the original glossary's fragment IDs inside note dialogs.
            $entry = preg_replace('~<p\b[^>]*>~', '<p>', $entry);
            $notes[$number] = [
                'id' => 'docx-'.$number,
                'label' => 'Примечание автора',
                'inline_term' => true,
                'html' => $entry,
            ];
            return '<span class="docx-note-ref docx-note-'.$number.'">'.$m[1].'</span>';
        }, $html);
    return [$html, array_values($notes)];
}
