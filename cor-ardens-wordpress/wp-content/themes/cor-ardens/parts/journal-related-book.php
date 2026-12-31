<?php
defined('ABSPATH') || exit;

const COR_JOURNAL_BOOK_META = '_cor_journal_related_book';

add_action('add_meta_boxes_post', static function(): void {
    add_meta_box('cor-journal-related-book', 'Книга к статье', 'cor_journal_book_box', 'post', 'side');
});

function cor_journal_book_box(WP_Post $post): void {
    wp_nonce_field('cor_journal_book_save','cor_journal_book_nonce');
    $selected = (int)get_post_meta($post->ID,COR_JOURNAL_BOOK_META,true);
    $groups = [];
    foreach (cor_books() as $book) {
        if ($book->post_status==='publish') $groups[cor_section_title(cor_section($book->ID))][]=$book;
    }
    ksort($groups,SORT_LOCALE_STRING);
    ?>
    <label for="cor-journal-book-select">Книга из библиотеки</label>
    <select id="cor-journal-book-select" name="cor_journal_book" class="widefat">
      <option value="0">Не показывать виджет</option>
      <?php foreach ($groups as $section=>$books): ?>
        <optgroup label="<?= esc_attr($section) ?>">
          <?php foreach ($books as $book): ?>
            <option value="<?= esc_attr($book->ID) ?>" <?php selected($selected,$book->ID); ?>><?= esc_html($book->post_title) ?></option>
          <?php endforeach; ?>
        </optgroup>
      <?php endforeach; ?>
    </select>
    <p class="description">Карточка появится под текстом статьи и откроет книгу в читалке.</p>
    <?php
}

add_action('save_post_post', static function(int $post_id): void {
    $nonce = $_POST['cor_journal_book_nonce'] ?? null;
    $value = $_POST['cor_journal_book'] ?? null;
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id) || !current_user_can('edit_post',$post_id)
        || !is_string($nonce) || !wp_verify_nonce(wp_unslash($nonce),'cor_journal_book_save')
        || !is_string($value) || !ctype_digit($value)) return;

    $book_id = (int)$value;
    if ($book_id===0) {
        delete_post_meta($post_id,COR_JOURNAL_BOOK_META);
        return;
    }
    $book = get_post($book_id);
    if ($book && $book->post_type==='ayl_book' && $book->post_status==='publish') {
        update_post_meta($post_id,COR_JOURNAL_BOOK_META,$book_id);
    }
});

function cor_journal_book_card(int $post_id): void {
    $book_id = (int)get_post_meta($post_id,COR_JOURNAL_BOOK_META,true);
    if (!$book_id) return;
    $book = get_post($book_id);
    if (!$book instanceof WP_Post) return;

    $summary = trim(wp_strip_all_tags(strip_shortcodes((string)get_post_field('post_excerpt',$post_id))));
    cor_related_book_card($book, $summary);
}

function cor_mahatma_book_card(): void {
    $book = get_page_by_path('pisma-makhatm', OBJECT, 'ayl_book');
    if (!$book) return;

    cor_related_book_card(
        $book,
        'Избранные письма Махатм Мории и Кут Хуми о карме, перевоплощении и духовном развитии человека. Перевод Елены Рерих.',
        'assets/figma-20261213/home-imgM1.png'
    );
}

function cor_related_book_card(WP_Post $book, string $summary, string $cover = ''): void {
    if (!$book || $book->post_type!=='ayl_book' || $book->post_status!=='publish') return;

    $image = $cover ? '' : get_the_post_thumbnail($book->ID,'medium',['alt'=>'','loading'=>'lazy','decoding'=>'async']);
    if (!$image) {
        $asset = $cover ?: ($book->post_name==='pisma-zhivogo-usopshego' ? 'assets/barker-cover.png' : '');
        foreach (cor_arrivals() as $entry) {
            if (!$cover && isset($entry['parts'][$book->post_name])) {
                $asset='assets/arrivals/'.$entry['cover'];
                break;
            }
        }
        if ($asset && is_file(get_theme_file_path($asset))) {
            $image='<img src="'.esc_url(get_theme_file_uri($asset)).'" alt="" loading="lazy" decoding="async">';
        }
    }
    ?>
    <section class="cor-journal-book" aria-labelledby="cor-journal-book-title-<?= esc_attr((string)$book->ID) ?>">
      <div class="cor-journal-book-card">
        <span class="cor-journal-book-visual<?= $image?'':' cor-journal-book-placeholder' ?>" aria-hidden="true"><?= $image ?></span>
        <div class="cor-journal-book-copy">
          <h2 class="cor-journal-book-title" id="cor-journal-book-title-<?= esc_attr((string)$book->ID) ?>"><?= esc_html($book->post_title) ?></h2>
          <?php if ($summary!==''): ?><p class="cor-journal-book-description"><?= esc_html($summary) ?></p><?php endif; ?>
          <a class="cor-journal-book-action" href="<?= esc_url(cor_first_url($book)) ?>"><?= esc_html('Читать') ?></a>
        </div>
      </div>
    </section>
    <?php
}
