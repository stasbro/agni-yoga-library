<?php

/** Keep the reader picker in the same order as the section's book cards. */
function cor_reader_section_books(string $section): array {
    $books = array_values(array_filter(cor_books(), fn($book) => cor_section($book->ID) === $section));
    if ($section !== 'agni-yoga') return $books;

    $catalog = file_get_contents(__DIR__.'/../views/sections/agni-yoga.html');
    preg_match_all('~\bhref="(?:/)?books/([^/"]+)/~', $catalog, $links);
    $rank = array_flip(array_values(array_unique($links[1])));
    usort($books, fn($a, $b) => ($rank[$a->post_name] ?? PHP_INT_MAX) <=> ($rank[$b->post_name] ?? PHP_INT_MAX));
    return $books;
}

function cor_reader_edition_markup(string $html, string $slug, bool $first_page): string {
    if ($slug === 'filosofskie-aforizmy-mahatm') {
        if ($first_page) {
            $html = preg_replace('~<p id="ayl-serov-1-2">\s*<img\b[^>]*>\s*</p>~', '', $html, 1);
        }
        // The EPUB supplies 14 captions as separate paragraphs after their images.
        $captions = ['4-5','7-8','11-8','14-23','14-48','14-65','16-14','17-5',
            '29-9','29-21','41-26','49-5','69-6','84-16'];
        $caption_ids = implode('|', $captions);
        return preg_replace_callback(
            '~<p id="(ayl-serov-\d+-\d+)">\s*(<img\b[^>]*>)\s*</p>(?:\s*<p id="(ayl-serov-(?:'.$caption_ids.'))">(.*?)</p>)?~s',
            static function ($m) {
                $figure = '<figure class="ayl-serov-figure"><p id="'.$m[1].'" class="ayl-serov-illustration">'.$m[2].'</p>';
                if (isset($m[3])) $figure .= '<figcaption id="'.$m[3].'">'.$m[4].'</figcaption>';
                return $figure.'</figure>';
            },
            $html
        );
    }
    if ($slug === 'pisma-zhivogo-usopshego' && $first_page) {
        // The page already has the book title; keep the author's one byline and the subtitle.
        return preg_replace('~<p id="ayl-barker-1-1-2">[^<]*</p>~u', '', $html, 1);
    }
    if (!$first_page) return $html;
    if ($slug === 'posvyashchenie') {
        return preg_replace('~<p id="ayl-posvyashchenie-1-2">\s*ПОСВЯЩЕНИЕ\s*</p>~u', '', $html, 1);
    }
    if ($slug !== 'dve-zhizni-1') return $html;

    $html = preg_replace('~<img\b[^>]*\bsrc="[^"]*/lives-i_001\.jpg"[^>]*>~', '', $html, 1);
    $html = preg_replace('~<p id="ayl-dve-zhizni-1-1-[12]">[^<]*</p>~u', '', $html, 2);

    $portrait = 'assets/arrivals/dve-zhizni-antarova-wide.jpg';
    if (!is_file(get_theme_file_path($portrait))) return $html;
    $heading = '<p id="ayl-dve-zhizni-1-1-3"><strong>Об авторе</strong></p>';
    return str_replace($heading, $heading.'<img class="illustration antarova-portrait" src="'.esc_url(get_theme_file_uri($portrait)).'" alt="Кора Антарова" width="1942" height="809">', $html);
}

function cor_reader_caption_text(string $html): string {
    return trim(preg_replace('~[\s\x{00a0}\x{202f}]+~u', ' ', html_entity_decode(strip_tags($html), ENT_QUOTES | ENT_HTML5, 'UTF-8')));
}

function cor_reader_page_opening(string $caption, string $html, $page_label, string $slug): array {
    $temple = cor_temple_opening($html,$slug,$page_label);
    if ($temple !== null) return $temple;
    if (ctype_digit((string)$page_label)) {
        $caption = preg_replace('~(?<=·)\h*стр\.\h*\d+\h*$~u', ' стр. '.$page_label, $caption);
    }
    $view = ['label'=>$caption, 'html'=>$html, 'anchor'=>'', 'copy'=>'', 'label_html'=>''];
    $kind = cor_reader_heading_kind($caption);
    if ($kind===''
        || !preg_match(cor_reader_first_block_pattern(), $html, $first)) {
        return $view;
    }

    // Move only a simple opening heading. Keep links, notes and other rich markup in the original text.
    if (!preg_match('~^\s*(?:id=(["\x27])([a-zA-Z0-9_.:-]+)\1\s*)?$~', $first[3], $attrs)) return $view;
    $inner = preg_replace('~</?(?:strong|b|em|i)>~i', '', $first[4]);
    if (str_contains(preg_replace('~</?(?:sup|sub)>~i', '', $inner), '<')) return $view;
    $inline = cor_reader_caption_text($inner);
    if ($inline==='') return $view;
    $normalize = static fn($text) => mb_strtolower(trim(str_replace(['–','—'], '-', $text), " .:"));
    $opening = $normalize($inline);
    $label = $normalize(cor_reader_caption_text($caption));
    $parts = explode(' · ', $label);
    $tail = end($parts);
    if (str_contains($inner, '<')) {
        // A literal superscript is part of the heading, not a removable footnote link.
        if ($opening!==$label) return $view;
        $view['label_html'] = $inner;
    }
    // Two Lives chapter captions were capped at 100 characters by the importer.
    $truncated = $kind==='opening' && str_starts_with($slug,'dve-zhizni-')
        && mb_strlen($caption)===100 && strlen($opening)>strlen($label) && str_starts_with($opening,$label);
    if ($truncated || ($kind==='opening' && preg_match('~^Предисловие(?:\h|$)~u', $caption)
        && str_starts_with($opening,$label.' к изданию '))) {
        $view['label'] = $inline; // Keep the edition detail in the surviving heading.
    } elseif ($opening!==$label && ($kind!=='opening' || count($parts)<2 || $opening!==$tail)) {
        return $view;
    }
    $view['anchor'] = $attrs[2] ?? '';
    $view['copy'] = $inline;
    $view['html'] = $first[1].substr($html, strlen($first[0]));
    return $view;
}

function cor_reader_heading_kind(string $caption): string {
    $caption=cor_reader_caption_text($caption);
    if (preg_match('~(?<!\p{L})продолжение(?!\p{L})|[·,]\h*стр\.\h*\d+\h*$~iu',$caption)) return 'continuation';
    return preg_match('~\p{L}~u',$caption) ? 'opening' : '';
}

function cor_reader_first_block_pattern(): string {
    return '~^(\s*(?:<!--.*?-->\s*)*)<(h[1-6]|p)\b([^>]*?)>(.*?)</\2>~is';
}

/** Both Temple volumes start each imported reading page with the real title. */
function cor_temple_opening(string $html, string $slug, $page_label): ?array {
    if (!in_array($slug, ['uchenie-hrama-1','uchenie-hrama-2'], true)
        || !preg_match(cor_reader_first_block_pattern(),$html,$first)
        || !preg_match('~^\s*id="(ayl-temple-[12]-[0-9]+-[0-9]+)"\s*$~D',$first[3],$anchor)) return null;

    if ($slug==='uchenie-hrama-1' && (string)$page_label==='1') {
        // Title page and publishing credits are part of the edition, not a chapter.
        $normalized = preg_replace_callback('~(?<=>)TEACHINGS OF THE TEMPLE(?=<)~', static fn()=>'Teachings of the Temple', $html);
        return ['label'=>'Об издании','html'=>$normalized,'anchor'=>'','copy'=>'','label_html'=>''];
    }

    $parts = [$first[4]];
    $rest = substr($html,strlen($first[0]));
    $secondary = '';
    if ($slug==='uchenie-hrama-2' && (string)$page_label==='127'
        && preg_match(cor_reader_first_block_pattern(),$rest,$line)
        && preg_match('~^\s*id="(ayl-temple-2-127-2)"\s*$~D',$line[3],$id)
        && cor_reader_caption_text($line[4])==='И ЕГО СВЯЗЬ С ХРАМОМ') {
        $secondary = ' <span id="'.esc_attr($id[1]).'"></span>';
        $parts[] = $line[4];
        $rest = substr($rest,strlen($line[0]));
    } elseif ($slug==='uchenie-hrama-1' && (string)$page_label==='4') {
        $rest = preg_replace('~^(\s*<p id="ayl-temple-1-4-2">)УЧИТЕЛЬ(</p>)~u','$1Учитель$2',$rest,1);
    }

    $format = static function(string $title,bool $initial=true): string {
        $title = mb_strtolower($title,'UTF-8');
        $title = preg_replace(['~«\h+~u','~\h+»~u'], ['«','»'], $title);
        $proper = [
            'белого братства'=>'Белого Братства', 'белое братство'=>'Белое Братство',
            'великой белой ложи'=>'Великой Белой Ложи', 'храма человечества'=>'Храма Человечества',
            'храма'=>'Храма', 'храмом'=>'Храмом', 'великий храм'=>'великий Храм',
            'христа'=>'Христа', 'христос'=>'Христос', 'бога'=>'Бога', 'боге'=>'Боге',
            'бог'=>'Бог', 'боже'=>'Боже', 'господа'=>'Господа', 'маммоны'=>'Маммоны',
            'мире на земле'=>'мире на Земле', 'на земле'=>'на Земле', '«ка»'=>'«Ка»',
            'восток и запад'=>'восток и Запад',
        ];
        $keys = array_keys($proper);
        $title = preg_replace_callback('~(?<!\p{L})(?:'.implode('|',array_map(static fn($v)=>preg_quote($v,'~'),$keys)).')(?!\p{L})~u',
            static fn($m)=>$proper[$m[0]],$title);
        return $initial ? preg_replace_callback('~\p{L}~u',static fn($m)=>mb_strtoupper($m[0],'UTF-8'),$title,1) : $title;
    };
    $labels = $rendered = [];
    foreach ($parts as $i=>$part) {
        $part = preg_replace('~</?(?:strong|b|em|i)>~i','',$part);
        // Keep the source's numbered reference in the heading, but not in the contents.
        $tokens = preg_split('~(<span class="docx-note-ref docx-note-[0-9]+">\[[0-9]+\]</span>)~u',
            $part,-1,PREG_SPLIT_DELIM_CAPTURE);
        $labels[] = $format(cor_reader_caption_text(implode('',array_filter($tokens,static fn($key)=>$key%2===0,ARRAY_FILTER_USE_KEY))),$i===0);
        $line = '';
        foreach ($tokens as $j=>$token) {
            if ($j%2===1) $line .= $token;
            elseif (str_contains($token,'<')) return null;
            else $line .= esc_html($format(html_entity_decode($token,ENT_QUOTES|ENT_HTML5,'UTF-8'),$i===0 && $j===0));
        }
        $rendered[] = $line;
    }
    $label=implode(' ',$labels);
    if ($label==='') return null;
    $label_html=implode($secondary ?: ' ', $rendered);
    // An attribution can stand between the title and the numbered instruction.
    $offset = 0;
    for ($i=0; $i<2 && preg_match(cor_reader_first_block_pattern(),substr($rest,$offset),$line); $i++) {
        $line_text = cor_reader_caption_text($line[4]);
        if (preg_match('~^Наставление\h+([0-9]+)$~iu',$line_text,$instruction)
            && preg_match('~^\s*id="(ayl-temple-[12]-[0-9]+-[0-9]+)"\s*$~D',$line[3],$id)
            && !str_contains(preg_replace('~</?(?:strong|b|em|i)>~i','',$line[4]),'<')) {
            if (!preg_match('~[.!?…](?:[»”])?$~u',$label)) $label_html .= '.';
            $label_html .= ' <span class="cor-temple-instruction" id="'.esc_attr($id[1]).'">Наставление&nbsp;'.esc_html($instruction[1]).'</span>';
            $rest = substr($rest,0,$offset).$line[1].substr($rest,$offset+strlen($line[0]));
            break;
        }
        $offset += strlen($line[0]);
    }
    return ['label'=>$label,'html'=>$first[1].$rest,'anchor'=>$anchor[1],'copy'=>cor_reader_caption_text($label_html),'label_html'=>$label_html];
}
