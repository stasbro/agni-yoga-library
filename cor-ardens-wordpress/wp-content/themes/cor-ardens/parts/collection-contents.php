<?php
defined('ABSPATH') || exit;
$base = get_permalink($args['post']);
// Read the opening of each actual excerpt, in bounded batches, without loading full books.
global $wpdb;
$previews = $groups = [];
foreach ($args['items'] as $i => $entry) {
    $refs = ayl_collection_item_refs($args['post']->ID, $args['refs'], $entry);
    $ref = reset($refs);
    if ($ref) {
        $groups[(int)$ref['page_id']][$i] = $ref;
    } else {
        $previews[$i] = ayl_forum_excerpt($args['post']->ID, $entry)['text'] ?? '';
    }
}
foreach (array_chunk(array_keys($groups), 30) as $ids) {
    $ids = implode(',', array_map('intval', $ids));
    $rows = $wpdb->get_results("SELECT p.ID,p.post_content FROM $wpdb->posts p LEFT JOIN $wpdb->posts b ON b.ID=p.post_parent
        WHERE p.ID IN ($ids) AND p.post_type='ayl_page' AND p.post_status='publish' AND (p.post_parent=0 OR b.post_status='publish')");
    foreach ($rows as $page) {
        $blocks = ayl_blocks($page->post_content);
        foreach ($groups[$page->ID] as $i => $ref) {
            $text = '';
            foreach ($ref['segments'] ?? [$ref] as $segment) {
                $part = $blocks[$segment['block_id']] ?? '';
                if (!empty($ref['whole_excerpt'])) $part = $page->post_content;
                $part = preg_replace('~<span[^>]*class="[^"]*docx-note-ref[^"]*"[^>]*>.*?</span>~s','',$part);
                $part = html_entity_decode(wp_strip_all_tags(preg_replace('~<br\s*/?>~i',' ',$part)), ENT_QUOTES, 'UTF-8');
                if (isset($segment['start'],$segment['end'])) {
                    $part = mb_substr($part,$segment['start'],$segment['end']-$segment['start']);
                }
                $text .= ' '.$part;
                if (mb_strlen($text)>145) break;
            }
            $previews[$i] = $text;
        }
    }
}
?>
<dialog id="reader-contents" class="side-drawer toc section-contents" aria-labelledby="toc-title">
<div class="toc-heading drawer-stage">
<h2 id="toc-title"><?php echo esc_html($args['post']->post_title); ?></h2>
<button data-close-drawer class="toc-close" aria-label="Закрыть содержание"><?php echo cor_icon('close'); ?></button>
</div>
<form class="notebook-jump-form page-jump drawer-stage">
<input inputmode="numeric" placeholder="Перейти к номеру…" aria-label="Номер в подборке" required>
<button type="submit">Перейти</button><span role="status"></span>
</form>
<ul class="toc-items drawer-stage">
<?php foreach ($args['items'] as $index=>$entry):
    $number=$index+1;
    $summary=trim(preg_replace('/\s+/u',' ',$previews[$index]??''));
    if(mb_strlen($summary)>140) $summary=preg_replace('/\s+\S*$/u','',mb_substr($summary,0,141));
    $summary=preg_replace('/[. …]+$/u','',$summary);
?>
<li><a <?php if ($number===$args['item']) echo 'aria-current="page"'; ?> data-page-label="<?php echo $number; ?>" href="<?php echo esc_url(add_query_arg('item',$number,$base)); ?>"><span class="toc-number"><?php echo $number; ?></span><span><?php echo esc_html(($summary ?: 'Материал '.$entry['id']).'…'); ?></span></a></li>
<?php endforeach; ?>
</ul></dialog>
