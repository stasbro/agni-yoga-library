<?php
defined('ABSPATH') || exit;

function ayl_inline_paragraph($html) {
    $html = trim(wp_kses_post($html));
    if (preg_match('/^<p\b[^>]*>(.*)<\/p>$/s', $html, $match)) $html = $match[1];
    if (preg_match('/<\/?(?:p|div|h[1-6]|ul|ol|li|table|blockquote)\b/i', $html)) {
        return new WP_Error('paragraph_structure', 'В одном поле должен быть один абзац. Для нового используйте кнопку «Добавить абзац».');
    }
    return $html;
}

function ayl_compose_blocks($id, $submitted, $removed, $new) {
    $original = ayl_blocks(get_post($id)->post_content);
    if (array_diff(array_keys($submitted), array_keys($original)) || array_diff(array_keys($removed), array_keys($original))) {
        return new WP_Error('unknown_anchor', 'Структура страницы изменилась. Обновите редактор перед сохранением.');
    }
    $result = '';
    foreach ($original as $key => $html) {
        if ($html === null) return new WP_Error('duplicate_anchor', 'У страницы повторяются идентификаторы абзацев. Требуется проверка.');
        if (!empty($removed[$key])) continue;
        if (isset($submitted[$key])) {
            if (!is_string($submitted[$key]) || strlen($submitted[$key]) > 300000) return new WP_Error('invalid_block', 'Слишком большой или неверный абзац.');
            $inner = ayl_inline_paragraph($submitted[$key]);
            if (is_wp_error($inner)) return $inner;
            preg_match('/^<p\b[^>]*>/', $html, $opening);
            $html = $opening[0] . $inner . '</p>';
        }
        $result .= $html;
    }
    if (count($new) > 100) return new WP_Error('too_many_blocks', 'Добавляйте не более 100 абзацев за один раз.');
    foreach ($new as $html) {
        if (!is_string($html) || strlen($html) > 300000) return new WP_Error('invalid_block', 'Неверный новый абзац.');
        $inner = ayl_inline_paragraph($html);
        if (is_wp_error($inner)) return $inner;
        if (trim(wp_strip_all_tags($inner)) !== '') $result .= '<p id="ayl-new-' . wp_generate_uuid4() . '">' . $inner . '</p>';
    }
    return $result;
}

add_action('edit_form_after_title', function ($post) {
    if ($post->post_type !== 'ayl_page') return;
    wp_nonce_field('ayl-edit-blocks', 'ayl_blocks_nonce');
    echo '<section class="ayl-editor"><h2>Текст страницы</h2><p>Правьте текст в полях. Связи с подборками сохраняются автоматически. Отдельный абзац можно добавить кнопкой внизу.</p>';
    $index = 0;
    $canonical=get_post($post->ID,OBJECT,'raw')->post_content;
    foreach (ayl_blocks($canonical) as $key => $html) {
        if ($html === null) { echo '<p>Повторяющийся абзац: требуется проверка структуры.</p>'; continue; }
        $inner = preg_replace('/^<p\b[^>]*>|<\/p>$/', '', $html);
        echo '<div class="ayl-editor-block"><h3>Абзац ' . (++$index) . '</h3>';
        wp_editor($inner, 'aylblock' . $index, ['textarea_name'=>'ayl_blocks['.$key.']', 'textarea_rows'=>5,
            'media_buttons'=>false, 'wpautop'=>false, 'tinymce'=>['toolbar1'=>'bold italic underline undo redo', 'toolbar2'=>'']]);
        echo '<label><input type="checkbox" name="ayl_removed[' . esc_attr($key) . ']" value="1"> Удалить абзац</label></div>';
    }
    echo '<div id="ayl-new-blocks"></div><button type="button" class="button" id="ayl-add-block">Добавить абзац</button></section>';
});

add_filter('wp_insert_post_data', function ($data, $postarr) {
    if (($data['post_type'] ?? '') !== 'ayl_page' || empty($_POST['ayl_blocks_nonce'])) return $data;
    $id = absint($postarr['ID'] ?? 0);
    if (!$id || !current_user_can('edit_post', $id) || !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['ayl_blocks_nonce'])), 'ayl-edit-blocks')) {
        wp_die('Нет доступа к сохранению страницы.', '', ['response'=>403]);
    }
    $html = ayl_compose_blocks($id, wp_unslash((array) ($_POST['ayl_blocks'] ?? [])),
        wp_unslash((array) ($_POST['ayl_removed'] ?? [])), wp_unslash((array) ($_POST['ayl_new'] ?? [])));
    if (is_wp_error($html)) wp_die(esc_html($html->get_error_message()), 'Страница не сохранена', ['response'=>400, 'back_link'=>true]);
    $data['post_content'] = wp_slash($html);
    return $data;
}, 10, 2);

function ayl_validate_refs($refs) {
    if (!is_array($refs) || count($refs) > 5000) return new WP_Error('refs', 'Неверный список отрывков.');
    $result = [];
    foreach ($refs as $ref) {
        if (!is_array($ref)) return new WP_Error('ref', 'Неверный отрывок.');
        $page_id = absint($ref['page_id'] ?? 0);
        $block_id = sanitize_text_field($ref['block_id'] ?? '');
        $page = get_post($page_id);
        if (!$page || $page->post_type !== 'ayl_page' || !current_user_can('edit_post', $page_id) || empty(ayl_blocks($page->post_content)[$block_id])) {
            return new WP_Error('ref', 'Один из отрывков больше не найден в источнике. Обновите выбор.');
        }
        if(isset($ref['original_index'])){$old=get_post_meta(absint($_POST['post_ID']??0),'_ayl_refs',true)?:[];$original=$old[absint($ref['original_index'])]??null;if(!$original||$original['page_id']!==$page_id||$original['block_id']!==$block_id)return new WP_Error('ref','Исходная ссылка изменилась. Обновите страницу.');$result[]=$original;continue;}
        $result[] = ['page_id'=>$page_id, 'block_id'=>$block_id,
            'source_path'=>get_post_meta($page_id, '_ayl_path', true),
            'legacy_post'=>sanitize_text_field($ref['legacy_post'] ?? '')];
    }
    return $result;
}

add_action('add_meta_boxes', function () {
    remove_meta_box('ayl-refs', 'ayl_collection', 'advanced');
    add_meta_box('ayl-refs-editor', 'Состав подборки', function ($post) {
        wp_nonce_field('ayl-edit-refs', 'ayl_refs_nonce');
        echo '<p>Выберите книгу, страницу, затем абзац. Существующие точные диапазоны сохраняются при перестановке.</p><label>Книга <select id="ayl-source-book"><option value="">Выберите книгу</option>';
        foreach(get_posts(['post_type'=>'ayl_book','numberposts'=>-1,'post_status'=>['publish','draft']]) as $book)echo '<option value="'.(int)$book->ID.'">'.esc_html($book->post_title).'</option>';
        echo '</select></label> <label>Страница источника <select id="ayl-source-page"><option value="">Сначала выберите книгу</option></select></label><div id="ayl-source-blocks" aria-live="polite"></div><h3>Выбранные отрывки</h3><ol id="ayl-ref-list">';
        foreach (get_post_meta($post->ID, '_ayl_refs', true) ?: [] as $index => $ref) {
            $html = ayl_resolve_ref($ref) ?: '';
            echo '<li class="ayl-ref-item"><input type="hidden" name="ayl_refs['.$index.'][page_id]" value="'.(int)$ref['page_id'].'">' .
                '<input type="hidden" name="ayl_refs['.$index.'][block_id]" value="'.esc_attr($ref['block_id']).'">' .
                '<input type="hidden" name="ayl_refs['.$index.'][original_index]" value="'.$index.'"><input type="hidden" name="ayl_refs['.$index.'][legacy_post]" value="'.esc_attr($ref['legacy_post'] ?? '').'">' .
                '<p>'.esc_html(get_the_title($ref['page_id'])).' · '.esc_html(wp_html_excerpt(wp_strip_all_tags($html),160,'…')).'</p>' .
                '<button type="button" class="button" data-ref-up>↑</button> <button type="button" class="button" data-ref-down>↓</button> <button type="button" class="button" data-ref-remove>Убрать</button></li>';
        }
        echo '</ol>';
    }, 'ayl_collection', 'normal', 'high');
}, 20);

add_filter('wp_insert_post_data', function ($data, $postarr) {
    if (($data['post_type'] ?? '') !== 'ayl_collection' || empty($_POST['ayl_refs_nonce'])) return $data;
    $id = absint($postarr['ID'] ?? 0);
    if (!current_user_can('edit_post', $id) || !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['ayl_refs_nonce'])), 'ayl-edit-refs')) wp_die('Нет доступа.', '', ['response'=>403]);
    $refs = ayl_validate_refs(wp_unslash($_POST['ayl_refs'] ?? []));
    if (is_wp_error($refs)) wp_die(esc_html($refs->get_error_message()), '', ['response'=>400,'back_link'=>true]);
    $GLOBALS['ayl_pending_refs'][$id] = $refs;
    $data['post_content'] = '';
    return $data;
}, 10, 2);
add_action('save_post_ayl_collection', function ($id) {
    if (isset($GLOBALS['ayl_pending_refs'][$id])) {
        update_post_meta($id, '_ayl_refs', wp_slash($GLOBALS['ayl_pending_refs'][$id]));
        unset($GLOBALS['ayl_pending_refs'][$id]);
    }
});

add_action('rest_api_init', function () {
    register_rest_route('agni/v1', '/blocks/(?P<id>\d+)', [
        'methods'=>'GET', 'permission_callback'=>fn($r)=>current_user_can('edit_post',(int)$r['id']),
        'callback'=>function ($r) {
            $page = get_post((int)$r['id']);
            if (!$page || $page->post_type !== 'ayl_page') return new WP_Error('page','Страница не найдена.',['status'=>404]);
            $blocks=[];
            foreach (ayl_blocks($page->post_content) as $key=>$html) if ($html !== null) $blocks[]=['id'=>$key,'text'=>wp_strip_all_tags($html)];
            return ['page_id'=>$page->ID,'title'=>$page->post_title,'blocks'=>$blocks];
        }
    ]);
});
add_action('admin_enqueue_scripts', function ($hook) {
    if (!in_array(get_current_screen()->post_type ?? '', ['ayl_page','ayl_collection'], true)) return;
    wp_enqueue_editor();
    wp_enqueue_script('ayl-editor', plugins_url('editor.js',__FILE__), ['wp-api'], '0.4.0', true);
    wp_enqueue_style('ayl-editor', plugins_url('editor.css',__FILE__), [], '0.4.0');
    wp_localize_script('ayl-editor','aylEditor',['root'=>rest_url('agni/v1/'),'nonce'=>wp_create_nonce('wp_rest')]);
});

add_action('add_meta_boxes',function(){
    add_meta_box('ayl-book-info','Сведения о книге',function($post){
        wp_nonce_field('ayl-book-info','ayl_book_nonce');$archive=get_post_meta($post->ID,'_ayl_archive',true)?:[];
        echo '<p><label>Датировка <input type="text" name="ayl_book_date" value="'.esc_attr($archive['date']??'').'"></label></p><p><label>Описание<br><textarea name="ayl_book_description" rows="4" style="width:100%">'.esc_textarea($archive['description']??wp_strip_all_tags($post->post_content)).'</textarea></label></p><p><label>Раздел <select name="ayl_book_section">';
        $section=get_post_meta($post->ID,'_ayl_section',true)?:'urusvati';
        foreach(['urusvati'=>'Тетради Урусвати','agni-yoga'=>'Агни Йога','grani'=>'Грани Агни Йоги','mahatma'=>'Письма Махатм','shelf'=>'Полка Агни Йоги'] as $value=>$label)echo '<option value="'.esc_attr($value).'" '.selected($section,$value,false).'>'.esc_html($label).'</option>';
        echo '</select></label></p><p>После импорта книга и страницы сохраняются черновиками. При первой публикации книги её импортированные страницы публикуются вместе с ней.</p>';
    },'ayl_book');
});
add_action('save_post_ayl_book',function($id){
    if(wp_is_post_revision($id)||wp_is_post_autosave($id)||!current_user_can('edit_post',$id)||empty($_POST['ayl_book_nonce'])||!wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['ayl_book_nonce'])),'ayl-book-info'))return;
    $archive=get_post_meta($id,'_ayl_archive',true)?:[];$archive['date']=sanitize_text_field(wp_unslash($_POST['ayl_book_date']??''));$archive['description']=sanitize_textarea_field(wp_unslash($_POST['ayl_book_description']??''));
    update_post_meta($id,'_ayl_archive',wp_slash($archive));$section=sanitize_key($_POST['ayl_book_section']??'urusvati');
    if(in_array($section,['urusvati','agni-yoga','grani','mahatma','shelf'],true))update_post_meta($id,'_ayl_section',$section);
});
