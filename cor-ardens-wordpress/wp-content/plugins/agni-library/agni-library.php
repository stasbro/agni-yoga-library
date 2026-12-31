<?php
/**
 * Plugin Name: Библиотека Агни Йоги
 * Description: Книги, исходные страницы, примечания и подборки со ссылками на фрагменты.
 * Version: 0.4.0
 */
defined('ABSPATH') || exit;

function ayl_register_types() {
    foreach (['ayl_book' => ['Книги', 'Книга', 'library/book'],
              'ayl_page' => ['Страницы книг', 'Страница книги', 'library/page'],
              'ayl_collection' => ['Подборки', 'Подборка', 'collections']] as $type => $labels) {
        register_post_type($type, [
            'labels' => ['name' => $labels[0], 'singular_name' => $labels[1],
                         'add_new_item' => 'Добавить: ' . $labels[1], 'edit_item' => 'Редактировать: ' . $labels[1]],
            'public' => true, 'show_in_rest' => true, 'has_archive' => true,
            'rewrite' => ['slug' => $labels[2], 'with_front'=>false], 'menu_icon' => 'dashicons-book',
            'show_in_menu' => $type === 'ayl_page' ? 'edit.php?post_type=ayl_book' : true,
            'supports' => $type === 'ayl_book' ? ['title', 'editor', 'revisions', 'author', 'thumbnail'] : ['title', 'editor', 'revisions', 'author'],
        ]);
    }
}
add_action('init', 'ayl_register_types');
add_action('init',function(){
    foreach(['ayl_page'=>'_ayl_notes','ayl_collection'=>'_ayl_refs'] as $type=>$key){
        add_post_type_support($type,'custom-fields');
        register_post_meta($type,$key,['type'=>'array','single'=>true,'show_in_rest'=>false,'revisions_enabled'=>true,'auth_callback'=>fn()=>current_user_can('edit_posts')]);
    }
},11);
add_action('init', function () {
    if (get_option('ayl_routes_version') !== '3') {
        global $wp_rewrite;
        $wp_rewrite->set_permalink_structure('/journal/%postname%/');
        flush_rewrite_rules(false);
        update_option('ayl_routes_version', '3', false);
    }
}, 20);

// Imported page HTML carries stable paragraph IDs. The classic text editor keeps them intact.
add_filter('use_block_editor_for_post_type', function ($enabled, $type) {
    return in_array($type, ['ayl_page', 'ayl_collection'], true) ? false : $enabled;
}, 10, 2);

function ayl_find($type, $key) {
    $posts = get_posts(['post_type' => $type, 'post_status' => 'any', 'numberposts' => 1,
                       'meta_key' => '_ayl_key', 'meta_value' => $key]);
    return $posts ? $posts[0]->ID : 0;
}

function ayl_blocks($html) {
    preg_match_all('/<p\b[^>]*\bid="(ayl-[a-zA-Z0-9-]+)"[^>]*>.*?<\/p>/s', $html, $matches, PREG_SET_ORDER);
    $blocks = [];
    foreach ($matches as $match) {
        // Repeated anchors are ambiguous; never silently choose one.
        if (array_key_exists($match[1], $blocks)) $blocks[$match[1]] = null;
        else $blocks[$match[1]] = $match[0];
    }
    return $blocks;
}

function ayl_resolve_ref($ref) {
    $page=get_post((int)($ref['page_id']??0));
    if(!$page||$page->post_type!=='ayl_page'||($page->post_status!=='publish'&&!current_user_can('edit_post',$page->ID)))return null;
    if($page->post_parent&&get_post_status($page->post_parent)!=='publish'&&!current_user_can('edit_post',$page->post_parent))return null;
    if(!empty($ref['whole_excerpt'])&&get_post_meta($page->ID,'_ayl_quote_source',true))return $page->post_content;
    $blocks=ayl_blocks($page->post_content);
    if(!empty($ref['segments'])){
        $html='';foreach($ref['segments'] as $segment){$block=$blocks[$segment['block_id']]??null;if(!$block)return null;$part=ayl_range_html($block,$segment);if($part===null)return null;$html.=$part;}return $html;
    }
    return $blocks[$ref['block_id']??'']??null;
}

function ayl_pages($book_id) {
    $statuses=get_post_status($book_id)!=='publish'&&current_user_can('edit_post',$book_id)?['publish','draft','private','pending']:['publish'];
    return get_posts(['post_type' => 'ayl_page', 'post_parent' => $book_id,'post_status'=>$statuses,
                      'numberposts' => -1, 'orderby' => 'menu_order', 'order' => 'ASC']);
}

function ayl_render_notes($html, $page_id, $scope, array $additional_notes = []) {
    $notes = array_merge(get_post_meta($page_id, '_ayl_notes', true) ?: [], $additional_notes);
    $used = [];
    $html = preg_replace_callback('/<span class="([^"]*docx-note-ref[^"]*)">(.*?)<\/span>/s',
        function ($match) use ($notes, $scope, &$used) {
            preg_match('/(?:^|\s)docx-note-(\d+)(?:\s|$)/', $match[1], $id);
            foreach ($notes as $note) {
                if (!empty($id[1]) && (($note['id'] ?? '') === 'docx-'.$id[1] || (string) ($note['number'] ?? '') === $id[1])) {
                    $target = sanitize_html_class($scope . '-note-' . $note['id']);
                    $used[$target] = $note;
                    $inline = !empty($note['inline_term']);
                    $class = $inline ? 'cor-symphony-term cor-inline-note' : 'ayl-note';
                    $label = $inline ? html_entity_decode(wp_strip_all_tags($match[2]), ENT_QUOTES | ENT_HTML5, 'UTF-8') : $note['label'];
                    return '<button class="' . $class . '" type="button" data-note="' . esc_attr($target) .
                        '" aria-haspopup="dialog" aria-label="' . esc_attr($label) . '">' .
                        wp_kses_post($match[2]) . '</button>';
                }
            }
            return $match[0];
        }, $html);
    foreach ($used as $id => $note) {
        $html .= '<dialog class="ayl-note-dialog" id="' . esc_attr($id) . '" aria-label="' .
            esc_attr($note['label']) . '">' .
            '<div class="ayl-note-toolbar"><span class="ayl-note-title">'.esc_html($note['label']).'</span><button type="button" data-close-note aria-label="Закрыть примечание">' .
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' .
            wp_kses_post($note['html'] ?? wpautop(esc_html($note['text']))) . '</dialog>';
    }
    return preg_replace_callback('~\b(src|href)="(/wp-content/[^"\s]*)"~',fn($m)=>$m[1].'="'.esc_url(content_url(substr($m[2],strlen('/wp-content')))).'"',$html);
}

add_action('add_meta_boxes', function () {
    add_meta_box('ayl-source', 'Источник и примечания', 'ayl_source_box', 'ayl_page', 'normal', 'high');
    add_meta_box('ayl-refs', 'Отрывки из источников', function ($post) {
        echo '<p>Текст берётся из исходных страниц. Полный редактор состава подборки — следующий этап.</p>';
        foreach (get_post_meta($post->ID, '_ayl_refs', true) ?: [] as $ref) {
            echo '<p><a href="' . esc_url(get_edit_post_link($ref['page_id'])) . '">Редактировать страницу источника</a> · ' .
                 esc_html($ref['block_id']) . '</p>';
        }
    }, 'ayl_collection');
});

function ayl_source_box($post) {
    echo '<p>Исходный адрес: <code>' . esc_html(get_post_meta($post->ID, '_ayl_path', true)) . '</code></p>';
    echo '<p>Примечания привязаны к тексту страницы. Их номера сохраняются при редактировании.</p>';
    wp_nonce_field('ayl-save-notes', 'ayl_notes_nonce');
    foreach (get_post_meta($post->ID, '_ayl_notes', true) ?: [] as $index => $note) {
        echo '<p><label>' . esc_html($note['label']) . '<br><textarea style="width:100%" rows="3" name="ayl_notes[' .
             (int) $index . ']">' . esc_textarea($note['html'] ?? $note['text']) . '</textarea></label></p>';
    }
}

add_action('save_post_ayl_page', function ($id) {
    if (wp_is_post_revision($id) || wp_is_post_autosave($id) || !current_user_can('edit_post', $id)) return;
    if (!isset($_POST['ayl_notes_nonce']) || !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['ayl_notes_nonce'])), 'ayl-save-notes')) return;
    $notes = get_post_meta($id, '_ayl_notes', true) ?: [];
    $submitted = isset($_POST['ayl_notes']) && is_array($_POST['ayl_notes']) ? wp_unslash($_POST['ayl_notes']) : [];
    foreach ($notes as $index => &$note) {
        if (isset($submitted[$index]) && is_string($submitted[$index])) {
            $safe=wp_kses_post($submitted[$index]);
            if($safe!==($note['html']??'')){
                $note['html']=$safe;
                $note['text']=wp_strip_all_tags($safe);
            }
        }
    }
    unset($note);
    update_post_meta($id, '_ayl_notes', wp_slash($notes));
});

add_filter('template_include', function ($template) {
    return get_stylesheet() !== 'cor-ardens' && is_singular(['ayl_book', 'ayl_page', 'ayl_collection']) ? __DIR__ . '/reader.php' : $template;
});

add_shortcode('ayl_pilot', function () {
    $report = get_option('ayl_pilot_report', []);
    $html = '<p>Этап 2: одна тетрадь, связанная подборка и статья. Это проверочная версия; оформление сайта ещё не перенесено.</p><ul>';
    foreach (['book_id', 'collection_id', 'article_id'] as $key) {
        if (!empty($report[$key])) $html .= '<li><a href="' . esc_url(get_permalink($report[$key])) . '">' . esc_html(get_the_title($report[$key])) . '</a></li>';
    }
    return $html . '</ul>';
});

require_once __DIR__ . '/editor.php';
// DOCX conversion uses the local Python worker, not a shared-hosting service.
if(wp_get_environment_type()==='local')require_once __DIR__ . '/admin-import.php';

require_once __DIR__.'/corpus.php';
require_once __DIR__.'/newsletter.php';

require_once __DIR__.'/accounts.php';

// Use a Latin slug on first publication only. Preserve hand-written addresses.
function ayl_journal_slug($title) {
    $letters = [
        'а'=>'a','б'=>'b','в'=>'v','г'=>'g','д'=>'d','е'=>'e','ё'=>'yo','ж'=>'zh','з'=>'z','и'=>'i','й'=>'y',
        'к'=>'k','л'=>'l','м'=>'m','н'=>'n','о'=>'o','п'=>'p','р'=>'r','с'=>'s','т'=>'t','у'=>'u','ф'=>'f',
        'х'=>'kh','ц'=>'ts','ч'=>'ch','ш'=>'sh','щ'=>'shch','ъ'=>'','ы'=>'y','ь'=>'','э'=>'e','ю'=>'yu','я'=>'ya'
    ];
    $text=html_entity_decode(wp_strip_all_tags($title),ENT_QUOTES|ENT_HTML5,'UTF-8');
    $text=strtr(mb_strtolower($text,'UTF-8'),$letters);
    return trim(substr(preg_replace('/[^a-z0-9]+/','-',remove_accents($text)),0,180),'-');
}
add_filter('wp_insert_post_data',static function($data,$postarr){
    if($data['post_type']!=='post' || !in_array($data['post_status'],['publish','future'],true))return $data;
    $id=(int)($postarr['ID']??0);
    if($id && in_array(get_post_status($id),['publish','future','private'],true))return $data;
    $slug=rawurldecode($data['post_name']);
    if($slug!=='' && !preg_match('/[а-яё]/iu',$slug))return $data;
    $base=ayl_journal_slug($slug?:wp_unslash($data['post_title']));
    if($base!=='')$data['post_name']=wp_unique_post_slug($base,$id,$data['post_status'],'post',(int)$data['post_parent']);
    return $data;
},20,2);
