<?php defined('ABSPATH') || exit; ?>
<div class="cor-bc-heading-actions">
    <a class="information-button" href="<?= esc_url(cor_book_catalog_url(['catalog_section' => $args['key']])) ?>" aria-label="<?= esc_attr('Все книги: ' . $args['label']) ?>">Все книги</a>
</div>
