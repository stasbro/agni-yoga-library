<?php
defined('ABSPATH') || exit;
// Reuse the artwork of volume I and repeat its original numeral glyph.
$volume = $args['volume'];
$id = 'cor-fire-cover-' . $volume;
$source = get_theme_file_uri('assets/figma-20261213/home-imgImage36.png');
$offsets = [1 => [], 2 => [-25, 25], 3 => [-50, 0, 50]][$volume];
?>
<svg class="cor-bc-fire-cover" viewBox="0 0 1512 2006" width="1512" height="2006" aria-hidden="true" focusable="false">
    <defs>
        <image id="<?= esc_attr($id) ?>-art" href="<?= esc_url($source) ?>" width="1512" height="2006"/>
        <filter id="<?= esc_attr($id) ?>-ink" color-interpolation-filters="sRGB">
            <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -1.244 0 0 1.244" result="ink-mask"/>
            <feFlood flood-color="currentColor"/>
            <feComposite in2="ink-mask" operator="in"/>
        </filter>
        <?php if ($offsets): ?>
            <clipPath id="<?= esc_attr($id) ?>-without"><path clip-rule="evenodd" d="M0 0H1512V2006H0Z M731 1163H782V1277H731Z"/></clipPath>
            <clipPath id="<?= esc_attr($id) ?>-glyph"><rect x="731" y="1163" width="51" height="114"/></clipPath>
        <?php endif; ?>
    </defs>
    <g filter="url(#<?= esc_attr($id) ?>-ink)">
        <use href="#<?= esc_attr($id) ?>-art" <?= $offsets ? 'clip-path="url(#' . esc_attr($id) . '-without)"' : '' ?>/>
        <?php foreach ($offsets as $offset): ?>
            <g transform="translate(<?= (int) $offset ?> 0)">
                <use href="#<?= esc_attr($id) ?>-art" clip-path="url(#<?= esc_attr($id) ?>-glyph)"/>
            </g>
        <?php endforeach; ?>
    </g>
</svg>
