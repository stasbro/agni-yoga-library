<?php
/**
 * Typography for the 29 newly imported volumes. This is a reader-only
 * transform: the edition, search index, DOM anchors and links are unchanged.
 */
function cor_new_book_typography($html, $book_slug) {
    if (!preg_match('/\A(?:uchenie-hrama-[12]|pisma-zhivogo-usopshego|taynaya-doktrina-[12]-[1-3]|pisma-ei-rerikh-[1-9]|dve-zhizni-[1-6]|posvyashchenie|simfoniya-agni-yogi-[1-3]|filosofiya-yogi|spravochnik-agni-yogi)\z/', $book_slug)) {
        return $html;
    }
    // Split with WordPress's HTML tokenizer: never rewrite an attribute or tag.
    $parts = wp_html_split($html);
    $blocked = [];
    $quote_stack = [];
    $text_segments = [];
    foreach ($parts as $i => $part) {
        if ($i % 2 === 1) {
            if (preg_match('/^<\s*(\/?)(pre|code|kbd|samp|script|style|textarea|svg|math)\b/i', $part, $tag)) {
                $name = strtolower($tag[2]);
                if ($tag[1] === '/') {
                    if (end($blocked) === $name) {
                        array_pop($blocked);
                    }
                } elseif (!preg_match('/\/\s*>$/', $part)) {
                    $blocked[] = $name;
                }
            }
            if (preg_match('/^<\/?(?:p|h[1-6]|li|blockquote|div|td|th)\b/i', $part)) {
                $quote_stack = [];
            }
            continue;
        }
        if ($blocked || $part === '') {
            continue;
        }
        // Leave source URLs and email addresses intact even in non-linked text.
        $chunks = preg_split('~((?:(?:https?|ftp)://|www\.)[^\s\x{00a0}<>"«»]+|[\w.+-]+@[\w.-]+\.[\p{L}]{2,})~iu', $part, -1, PREG_SPLIT_DELIM_CAPTURE);
        if ($chunks === false) {
            continue;
        }
        foreach ($chunks as $j => $chunk) {
            if ($j % 2 === 1) {
                $text_segments[$i][$j] = [$chunk];
                continue;
            }
            $chunk = preg_replace(
                [
                    '/(?<=\S)[ \t]+(?:--|—)[ \t]+(?=\S)/u',
                    '/(?<=\p{L})[ \t]+(?:-|–)[ \t]+(?=\p{L})/u',
                    '/^([ \t]*)(?:--|—)[ \t]+(?=\p{L})/u',
                    '/(?<!\.)\.{3}(?!\.)/u',
                    '/(?<![\p{L}\p{N}])(без|для|над|под|при|про|через|или|из|на|не|ни|но|об|от|по|со|до|во|ко|за|у|а|в|и|к|о|с)[ \t]+(?=[\p{L}\p{N}«„"—]|&quot;|&#0*34;|&#x0*22;)/iu',
                    '/(?<!\p{L})([А-ЯЁ]\.)[ \t]+(?=[А-ЯЁ])/u',
                    '/(№|§)[ \t]+(?=\d)/u',
                ],
                [" — ", " — ", '$1' . "— ", '…', '$1' . " ", '$1' . " ", '$1' . " "],
                $chunk
            ) ?? $chunk;

            $tokens = preg_split('/("|&quot;|&#0*34;|&#x0*22;|«|»|„|“)/iu', $chunk, -1, PREG_SPLIT_DELIM_CAPTURE);
            $text_segments[$i][$j] = $tokens;
            for ($k = 1; $k < count($tokens); $k += 2) {
                $quote = $tokens[$k];
                $last = end($quote_stack);
                if ($quote === '«' || $quote === '„') {
                    $quote_stack[] = ['closing' => $quote === '«' ? '»' : '“'];
                    continue;
                }
                if ($quote === '»' || $quote === '“') {
                    if (is_array($last) && $last['closing'] === $quote) {
                        array_pop($quote_stack);
                    }
                    continue;
                }
                $before = $tokens[$k - 1] ?? '';
                $after = $tokens[$k + 1] ?? '';
                $left_word = $before === '' || (bool)preg_match('/[\p{L}\p{N}.…!?,;:»)\]“]$/u', $before);
                $right_word = $after === '' || (bool)preg_match('/^[\p{L}\p{N}(\[«„—]/u', $after);
                if ($left_word && is_array($last) && isset($last['position']) && (!$right_word || $after === '')) {
                    array_pop($quote_stack);
                    [$ii, $jj, $kk] = $last['position'];
                    $text_segments[$ii][$jj][$kk] = $last['opening'];
                    $text_segments[$i][$j][$k] = $last['closing'];
                } elseif ($right_word && (!$left_word || $before === '')) {
                    $nested = count($quote_stack) % 2 === 1;
                    $quote_stack[] = [
                        'position' => [$i, $j, $k],
                        'opening' => $nested ? '„' : '«',
                        'closing' => $nested ? '“' : '»',
                    ];
                }
            }
        }
    }
    foreach ($text_segments as $i => $chunks) {
        $parts[$i] = implode('', array_map(static function ($tokens) { return implode('', $tokens); }, $chunks));
    }
    return implode('', $parts);
}
