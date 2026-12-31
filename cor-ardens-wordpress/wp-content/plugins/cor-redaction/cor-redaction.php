<?php
/**
 * Plugin Name: Cor Ardens — Редакция
 * Description: Авторские материалы и публикация в Журнале. Кабинет на /redaction/ использует вход библиотеки.
 * Version: 1.6.0
 * Requires PHP: 8.1
 */
namespace CorArdens\Desk;
defined('ABSPATH') || exit;

const CATEGORIES = ['ЕИР','НКР','СНР','ЮНР','ГАЙ','Тетради','ММ','ЕПБ','Теософия','Православие','Старцы','Ученики','Худлит','Из книги','Статья','Другое'];

function table() {
    global $wpdb;
    return $wpdb->prefix . 'cor_articles';
}

// Keep submissions and their covers outside public queries, feeds, REST and uploads.
register_activation_hook(__FILE__, function () {
    global $wpdb;
    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    $name = table();
    dbDelta("CREATE TABLE $name (
        id bigint unsigned NOT NULL AUTO_INCREMENT,
        owner bigint unsigned NOT NULL,
        created datetime NOT NULL,
        original mediumtext NOT NULL,
        edition mediumtext NULL,
        cover mediumtext NULL,
        edited_cover mediumtext NULL,
        post_id bigint unsigned DEFAULT NULL,
        revision bigint unsigned NOT NULL DEFAULT 1,
        archived tinyint NOT NULL DEFAULT 0,
        PRIMARY KEY  (id),
        UNIQUE KEY post_id (post_id),
        KEY owner (owner)
    ) " . $wpdb->get_charset_collate() . ';');
    if ($wpdb->get_var($wpdb->prepare('SHOW TABLES LIKE %s', $wpdb->esc_like($name))) !== $name) {
        wp_die('Не удалось создать таблицу редакции.');
    }
});

// Access is disabled until an administrator configures the desk outside Git.
// The email code can unlock this desk only. Never modify WordPress roles.
function desk_owner($user) {
    $email = get_option('cor_desk_owner_email', '');
    return $user && $email && strcasecmp($email,$user->user_email)===0
        && function_exists('ayl_reader_otp_allowed') && ayl_reader_otp_allowed($user);
}

add_filter('rest_request_before_callbacks',static function($response,$handler,$request) {
    if ($request->get_route()==='/agni/v1/account/request' && ($handler['callback']??'')==='ayl_account_request'
        && $request['mode']==='login' && is_string($request['email'])) {
        $email=strtolower(trim($request['email']));
        if ($email && $email===get_option('cor_desk_owner_email') && !get_user_by('email',$email)) {
            $request->set_param('mode','register');
            $request->set_param('name','Cor Ardens');
        }
    }
    if ($request->get_route()==='/agni/v1/account/verify' && ($handler['callback']??'')==='ayl_account_verify') {
        add_action('set_logged_in_cookie',__NAMESPACE__.'\\verify_session',10,6);
    }
    return $response;
},10,3);
add_filter('rest_request_after_callbacks',static function($response,$handler,$request) {
    if ($request->get_route()==='/agni/v1/account/verify')
        remove_action('set_logged_in_cookie',__NAMESPACE__.'\\verify_session',10);
    return $response;
},10,3);
function verify_session($cookie,$expire,$expiration,$id,$scheme,$token) {
    if ($token && desk_owner(get_userdata($id))) {
        set_transient('cor_desk_session_'.hash('sha256',$token),get_option('cor_desk_generation'),12*HOUR_IN_SECONDS);
    }
}
function owner_admin() {
    return current_user_can('manage_options') && current_user_can('publish_posts')
        && (wp_get_environment_type()==='local' || (defined('COR_OWNER_ID') && (int)COR_OWNER_ID > 0 && get_current_user_id()===(int)COR_OWNER_ID));
}
function chief() {
    if (owner_admin()) return true;
    $generation = get_option('cor_desk_generation');
    return $generation && desk_owner(wp_get_current_user()) && wp_get_session_token()
        && get_transient('cor_desk_session_'.hash('sha256',wp_get_session_token()))===$generation;
}

// This status never gives a reader WordPress publishing capabilities.
function eligible($id) {
    $user=get_userdata($id);
    return $user && function_exists('ayl_reader_otp_allowed') && ayl_reader_otp_allowed($user) && !desk_owner($user);
}
function author_access($id) {
    return get_user_meta($id,'_cor_journal_author',true)==='1' && eligible($id);
}
function set_author($id,$allow) {
    if (!chief() || !eligible($id)) fail();
    if ($allow) update_user_meta($id,'_cor_journal_author','1');
    else delete_user_meta($id,'_cor_journal_author');
}
add_filter('manage_users_columns',static function($columns){
    if(owner_admin()) $columns['cor_author']='Автор Журнала';
    return $columns;
});
add_filter('manage_users_custom_column',static function($value,$column,$id){
    if($column!=='cor_author'||!owner_admin())return $value;
    if(!eligible($id))return '—';
    $on=author_access($id);
    return ($on?'Автор':'Читатель').' · <a href="'.esc_url(get_edit_user_link($id).'#cor-author').'">'.($on?'Снять статус':'Назначить').'</a>';
},10,3);
add_action('edit_user_profile',static function($user){
    if(!owner_admin()||!eligible($user->ID))return;
    echo '<h2 id="cor-author">Журнал Cor Ardens</h2>';
    wp_nonce_field('cor_author_'.$user->ID,'cor_author_nonce',false);
    echo '<label><input type="checkbox" name="cor_author" value="1" '.checked(author_access($user->ID),true,false).'> Автор Журнала</label><p>Может отправлять свои статьи без права публикации.</p>';
});
add_action('edit_user_profile_update',static function($id){
    if(owner_admin() && current_user_can('edit_user',$id) && isset($_POST['cor_author_nonce']) &&
       wp_verify_nonce(field('cor_author_nonce'),'cor_author_'.$id)) set_author($id,field('cor_author')==='1');
});
// Reader accounts have no WordPress dashboard workflow.
add_action('admin_init',static function(){
    if(wp_doing_ajax() || wp_doing_cron() || in_array($GLOBALS['pagenow']??'', ['admin-post.php','async-upload.php'],true)) return;
    if(function_exists('ayl_reader_otp_allowed') && ayl_reader_otp_allowed(wp_get_current_user())){
        wp_safe_redirect(home_url(chief() || author_access(get_current_user_id()) ? '/redaction/' : '/profile/'));
        exit;
    }
});
add_filter('show_admin_bar',static function($show){
    return $show && !(function_exists('ayl_reader_otp_allowed') && ayl_reader_otp_allowed(wp_get_current_user()));
});

function directory_row($id,$users){
    if($users){
        if(!eligible($id)) return null;
        $u=get_userdata($id);
        return ['id'=>$id,'name'=>$u->display_name,'email'=>$u->user_email,'date'=>$u->user_registered.' UTC','allowed'=>author_access($id)];
    }
    $p=get_post($id);
    if(!$p || $p->post_type!=='ayl_subscriber' || $p->post_status!=='private')return null;
    return ['id'=>$id,'name'=>(string)get_post_meta($id,'_cor_subscriber_name',true),'email'=>$p->post_title,'date'=>$p->post_date_gmt.' UTC'];
}
function directory_action($action){
    if(!chief())fail();
    $entity=field('entity');
    if(!in_array($entity,['users','subscribers'],true))fail();
    $users=$entity==='users';
    if($action==='directory'){
        $readers=get_users(['role'=>'subscriber','fields'=>'ID','meta_key'=>'_ayl_otp_enabled','meta_value'=>'1','orderby'=>'registered','order'=>'DESC']);
        $readers=array_values(array_filter($readers,__NAMESPACE__.'\eligible'));
        $subscriptions=get_posts(['post_type'=>'ayl_subscriber','post_status'=>'private','numberposts'=>-1,'fields'=>'ids']);
        $rows=[];
        foreach(($users?$readers:$subscriptions) as $id) {
            $row=directory_row((int)$id,$users);
            if(!$row)continue;
            $row['date']=wp_date('d.m.Y H:i',strtotime($row['date']));
            $rows[]=$row;
        }
        wp_send_json_success(['rows'=>$rows,'counts'=>['users'=>count($readers),'subscribers'=>count($subscriptions)]]);
    }
    $id=absint(field('id'));
    $old=$id?directory_row($id,$users):null;
    if(!$old || $old['email']!==field('originalEmail') || $old['name']!==field('originalName'))fail('Запись изменилась. Обновите список.',409);
    if($action==='grant'){
        if(!$users)fail();
        set_author($id,field('allow')==='1');
        wp_send_json_success(['allowed'=>author_access($id)]);
    }
    $name=sanitize_text_field(field('name'));
    $email=trim(field('email'));
    if(($users && !$name)||mb_strlen($name)>120 || !is_email($email) || strlen($email)>100)fail('Проверьте имя и почту.',400);
    $changed=strcasecmp($email,$old['email'])!==0;
    if($users){
        if($changed && (email_exists($email)||strcasecmp($email,get_option('cor_desk_owner_email',''))===0))fail('Этот адрес недоступен.',409);
        $result=wp_update_user(wp_slash(['ID'=>$id,'display_name'=>$name,'user_email'=>$email]));
        if(!is_wp_error($result) && $changed) \WP_Session_Tokens::get_instance($id)->destroy_all();
    }else{
        $hash=hash('sha256',strtolower($email));
        if($changed && get_posts(['post_type'=>'ayl_subscriber','post_status'=>['private','trash'],'meta_key'=>'_cor_email_hash','meta_value'=>$hash,'fields'=>'ids']))fail('Этот адрес уже есть в списке.',409);
        $result=wp_update_post(['ID'=>$id,'post_title'=>wp_slash($email)],true);
        if(!is_wp_error($result)){
            update_post_meta($id,'_cor_email_hash',$hash);
            update_post_meta($id,'_cor_subscriber_name',wp_slash($name));
        }
    }
    if(is_wp_error($result))fail('Не удалось сохранить запись.',400);
    wp_send_json_success(['updated'=>true]);
}
function saved($post_id=0) {
    $public=$post_id && get_post_status($post_id)==='publish';
    wp_send_json_success(['url'=>$public ? get_permalink($post_id) : null]);
}

function settings() {
    if (!owner_admin()) wp_die('Нет доступа.');
    if ($_SERVER['REQUEST_METHOD']==='POST') {
        check_admin_referer('cor_desk_rights');
        $email=strtolower(trim(field('owner')));
        if ($email!=='' && (!is_email($email) || sanitize_email($email)!==$email)) wp_die('Проверьте адрес.');
        update_option('cor_desk_generation',wp_generate_uuid4(),false);
        update_option('cor_desk_owner_email',$email,false);
        echo '<div class="notice notice-success"><p>Сохранено. Войдите в редакцию заново по коду.</p></div>';
    }
    echo '<div class="wrap"><h1>Редакция Журнала</h1><p><a class="button button-primary" href="'.esc_url(home_url('/redaction/')).'">Открыть редакцию</a></p>';
    echo '<form method="post"><h2>Доступ ко всем статьям по коду</h2><p>Укажите личную почту читателя. Владелец сможет редактировать и публиковать любые статьи Журнала в течение 12 часов после входа по коду. Для отзыва доступа очистите поле и сохраните.</p>';
    wp_nonce_field('cor_desk_rights');
    echo '<label>Почта редактора <input class="regular-text" type="email" name="owner" value="'.esc_attr(get_option('cor_desk_owner_email','')).'"></label>';
    submit_button();
    echo '</form></div>';
}

function fail($message = 'Нет доступа к материалу.', $status = 403) {
    wp_send_json_error($message, $status);
}

function field($key) {
    $v = $_POST[$key] ?? '';
    if (!is_string($v)) fail('Проверьте поля формы.', 400);
    return wp_unslash($v);
}

function row($id) {
    global $wpdb;
    $sql = 'SELECT * FROM ' . table() . ' WHERE id=%d';
    if (!chief()) $sql .= $wpdb->prepare(' AND owner=%d', get_current_user_id());
    $r = $wpdb->get_row($wpdb->prepare($sql, $id));
    if (!$r) fail();
    return $r;
}

function cover_upload() {
    $f = $_FILES['image'] ?? null;
    if (!$f || ($f['error'] ?? null) === UPLOAD_ERR_NO_FILE) return null;
    if (($f['error'] ?? null) !== UPLOAD_ERR_OK || !is_uploaded_file($f['tmp_name']) ||
        filesize($f['tmp_name']) > 2 * MB_IN_BYTES) fail('Выберите изображение до 2 МБ.', 422);
    $tmp = $f['tmp_name'];
    $size = wp_getimagesize($tmp);
    $mime = wp_get_image_mime($tmp);
    if (!$size || $size['mime'] !== $mime || !in_array($mime, ['image/jpeg','image/png','image/webp'], true)
        || $size[0] * $size[1] > 12000000 || max($size[0],$size[1]) > 6000) {
        fail('Нужен JPEG, PNG или WebP до 12 Мп, сторона до 6000 пикселей.', 422);
    }
    // Fully decode before accepting an image. Reject malformed headers and truncated files.
    if (is_wp_error(wp_get_image_editor($tmp, ['mime_type'=>$mime]))) {
        fail('Не удалось прочитать изображение. Выберите другой файл.',422);
    }
    return $mime . ',' . base64_encode(file_get_contents($tmp));
}

function picture($id) {
    $r = row($id);
    $cover = chief() && isset($_GET['edited']) && $r->edited_cover ? $r->edited_cover : $r->cover;
    if (!$cover) fail('Нет обложки.', 404);
    [$mime, $bytes] = explode(',', $cover, 2);
    header('Content-Type: ' . $mime);
    echo base64_decode($bytes, true);
    exit;
}

function card($r) {
    $original = json_decode($r->original, true);
    $data = (chief() && $r->edition) ? json_decode($r->edition, true) : $original;
    $id = (int)$r->id;
    $image = home_url('/redaction/?picture=' . $id . '&v=' . $r->revision);
    $published = $r->post_id && get_post_status($r->post_id) === 'publish';
    return [
        'id'=>$id, 'revision'=>(int)$r->revision, 'date'=>$r->created,
        'author'=>get_the_author_meta('display_name', $r->owner),
        ...(chief() ? ['authorEmail'=>get_userdata($r->owner)->user_email ?? ''] : []),
        'original'=>$original, 'data'=>$data, 'image'=>$r->has_cover && empty($data['removeCover']) ? $image : '',
        'editedImage'=>chief() && $r->has_edit ? $image . '&edited=1' : '',
        'archived'=>(bool)$r->archived, 'published'=>(bool)$published,
        'link'=>$published ? get_permalink($r->post_id) : '',
        'locked'=>!chief() && ($r->edition || $r->post_id),
        'reviewed'=>(bool)$r->edition
    ];
}

function listing() {
    global $wpdb;
    $sql = 'SELECT id,owner,created,original,edition,post_id,revision,archived,
            cover IS NOT NULL AS has_cover, edited_cover IS NOT NULL AS has_edit FROM ' . table();
    if (!chief()) $sql .= $wpdb->prepare(' WHERE owner=%d', get_current_user_id());
    $rows = $wpdb->get_results($sql . ' ORDER BY created DESC,id DESC');
    if ($wpdb->last_error) fail('Не удалось прочитать архив.', 500);
    $cards = array_map(__NAMESPACE__ . '\\card', $rows);
    // Existing journal records retain their WordPress markup and taxonomy.
    if (chief()) {
        $hidden = get_user_meta(get_current_user_id(), '_cor_archived_posts', true) ?: [];
        $ids = array_filter(array_map('intval', wp_list_pluck($rows, 'post_id')));
        foreach (get_posts(['post_type'=>'post','post_status'=>['publish','draft','pending'],
                  'exclude'=>$ids, 'numberposts'=>-1]) as $post) {

            $cats = wp_get_post_categories($post->ID, ['fields'=>'names']);
            $data = ['title'=>$post->post_title,'body'=>$post->post_content,'category'=>implode(', ', $cats) ?: 'Статья'];
            $published = $post->post_status === 'publish';
            $cards[] = ['id'=>-$post->ID,'native'=>true,'revision'=>fingerprint($post),
                'date'=>$post->post_date,'author'=>get_the_author_meta('display_name',$post->post_author),
                'authorEmail'=>get_userdata($post->post_author)->user_email ?? '',
                'original'=>$data,'data'=>$data,
                'plain'=>html_entity_decode(wp_strip_all_tags(preg_replace('~</(p|h[1-6]|blockquote)>~i', "\n\n", $post->post_content)),ENT_QUOTES,'UTF-8'),
                'published'=>$published,'link'=>$published ? get_permalink($post) : '',
                'image'=>function_exists('cor_journal_preview_url') ? cor_journal_preview_url($post) : (get_the_post_thumbnail_url($post,'medium') ?: ''),'archived'=>in_array($post->ID,$hidden,true)];
        }
    }
    wp_send_json_success(['items'=>$cards, 'stars'=>array_values((array)(get_user_meta(get_current_user_id(), '_cor_stars', true) ?: []))]);
}

function fingerprint($post) {
    return hash('sha256',serialize([$post->post_modified_gmt,$post->post_status,$post->post_title,
        $post->post_content,get_post_thumbnail_id($post),wp_get_post_categories($post->ID)]));
}

function input($native = false, $previousTitle = '') {
    $title = sanitize_text_field(field('title'));
    $text = trim(field('body'));
    $category = field('category');
    $tags=array_unique(array_filter(array_map('trim',explode(',',$category)),'strlen'));
    if (!$tags || count($tags)>12) fail('Укажите от 1 до 12 категорий.',422);
    foreach($tags as $tag) if(!preg_match('/^[\p{L}\p{N}_][\p{L}\p{N} _-]{0,59}$/uD',$tag)) fail('Проверьте название категории.',422);
    $category=implode(', ', $tags);
    if (mb_strlen($title)>35 && $title!==$previousTitle) fail('Заголовок должен быть не длиннее 35 символов.',422);
    if ($title === '' ||
        $text === '' || strlen($text)>600000) fail('Нужны заголовок, текст до 600 КБ и категория.',422);
    $rich = field('format')==='html';
    $body = $native ? wp_kses_post($text) : ($rich ? clean_article($text) : wp_check_invalid_utf8($text));
    if ($rich && trim(html_entity_decode(wp_strip_all_tags($body)))==='') fail('Введите текст статьи.',422);
    if (!$body) fail('Введите текст статьи.',422);
    return compact('title','body','category','rich');
}

function category_ids($names) {
    return array_map(__NAMESPACE__.'\\category_id', array_map('trim',explode(',', $names)));
}

function clean_article($html) {
    $allowed=array_fill_keys(['p','div','br','strong','b','em','i','blockquote','h2','h3','ul','ol','li'],[]);
    $allowed['a']=['href'=>true];
    return wp_kses(preg_replace('/<!--.*?-->/s','',$html),$allowed,['https','http','mailto']);
}

// Only transform text nodes. Preserve link targets, tags, code and literal URLs.
function typeset_article($html) {
    $parts=wp_html_split($html);
    $literal=0;
    foreach($parts as &$part) {
        if(str_starts_with($part,'<')){
            if(preg_match('~^<(/?)(pre|code|script|style|textarea)\b~i',$part,$m)) $literal+=$m[1] ? -1 : 1;
            continue;
        }
        if($literal)continue;
        $part=preg_replace_callback('~https?://[^\s]+(*SKIP)(*F)|[^\s]+(?:\s+(?!https?://)[^\s]+)*~u',static function($m){
            $s=preg_replace('/(?:&quot;|")([^"\n]+?)(?:&quot;|")/u','«$1»',$m[0]);
            $s=preg_replace('/(?<!\.)\.{3}(?!\.)/u','…',$s);
            $s=preg_replace('/(?<=\S) (?:--?|–|—) /u'," — ",$s);
            $s=preg_replace('/^--? /m','— ',$s);
            return preg_replace('/(?<![\pL\d])((?:и|а|не|в|во|на|к|с|со|у|о|об|от|до|по|из|за|под|над|при|про|для|без|или|что|как|же|бы|№|§)) (?=\S)/iu','$1 ',$s);
        },$part) ?? $part;
    }
    return implode('',$parts);
}

function article_markup($text) {
    $safe=esc_html($text);
    $safe=preg_replace_callback('~\[([^\]\n]+)\]\((https?://[^\s()<>"]+)\)~iu', static function($m){
        $href=esc_url(html_entity_decode($m[2],ENT_QUOTES,'UTF-8'),['http','https']);
        return $href ? '<a href="'.$href.'">'.$m[1].'</a>' : $m[1];
    },$safe);
    $safe=preg_replace('~\*\*([^*\n]+)\*\*~u','<strong>$1</strong>',$safe);
    return wp_kses(str_replace(['[',']'],['&#91;','&#93;'],$safe),['strong'=>[],'a'=>['href'=>true]],['http','https']);
}

function category_id($category) {
    require_once ABSPATH . 'wp-admin/includes/taxonomy.php';
    $id = get_cat_ID($category) ?: wp_create_category($category);
    if (!$id || is_wp_error($id)) fail('Не удалось сохранить рубрику.',500);
    return (int)$id;
}

function attach($cover, $title, $post_id) {
    require_once ABSPATH . 'wp-admin/includes/file.php';
    require_once ABSPATH . 'wp-admin/includes/image.php';
    require_once ABSPATH . 'wp-admin/includes/media.php';
    [$mime,$bytes] = explode(',', $cover, 2);
    $ext = ['image/jpeg'=>'jpg','image/png'=>'png','image/webp'=>'webp'][$mime];
    $tmp = wp_tempnam();
    if (!$tmp || !file_put_contents($tmp,base64_decode($bytes,true))) fail('Не удалось подготовить обложку.',500);
    $id = media_handle_sideload(['name'=>'cor-cover-'.wp_generate_password(10,false).'.'.$ext,
        'tmp_name'=>$tmp],$post_id,$title);
    if (is_file($tmp)) wp_delete_file($tmp);
    if (is_wp_error($id)) fail('Не удалось добавить обложку в медиатеку.',500);
    update_post_meta($id,'_wp_attachment_image_alt',wp_slash($title));
    return $id;
}

function publish($r, $data, $cover) {
    global $wpdb;
    $post_id = (int)$r->post_id;
    if (!chief() || ($post_id && (
        get_post_type($post_id)!=='post' || get_post_status($post_id)==='trash'))) fail();
    $category = category_ids($data['category']);
    if (!$post_id) {
        $post_id = wp_insert_post(wp_slash(['post_type'=>'post','post_status'=>'draft',
            'post_title'=>$data['title'],'post_author'=>(int)$r->owner]),true);
        if (is_wp_error($post_id)) fail('Не удалось создать черновик WordPress.',500);
        if (!$wpdb->update(table(),['post_id'=>$post_id],['id'=>$r->id])) {
            wp_trash_post($post_id);
            fail('Не удалось связать статью с журналом.',500);
        }
    }
    $digest = hash('sha256',(string)$cover);
    if ($cover && ($digest !== get_post_meta($post_id,'_cor_cover_hash',true) || !has_post_thumbnail($post_id))) {
        $attachment = attach($cover,$data['title'],$post_id);
        if (!set_post_thumbnail($post_id,$attachment)) fail('Не удалось назначить обложку.',500);
        update_post_meta($post_id,'_cor_cover_hash',$digest);
    }
    // Do not evaluate WordPress shortcodes or blocks supplied by readers.
    $body = !empty($data['rich']) ? str_replace(['[',']'],['&#91;','&#93;'],clean_article($data['body'])) : article_markup($data['body']);
    $result = wp_update_post(wp_slash(['ID'=>$post_id,'post_status'=>'publish','post_title'=>$data['title'],
        'post_content'=>typeset_article(wpautop($body)),'post_category'=>$category]),true);
    if (is_wp_error($result) || get_post_status($post_id)!=='publish') fail('Не удалось опубликовать. Редакция сохранена.',500);
    if (!empty($data['removeCover'])) {
        update_post_meta($post_id,'_cor_cover_removed',1);
        delete_post_thumbnail($post_id);
        delete_post_meta($post_id,'_cor_cover_hash');
    }
    return $post_id;
}

function native_action($id,$action) {
    $post = get_post($id);
    if (!chief() || !$post || $post->post_type!=='post'
        || !in_array($post->post_status,['publish','pending','draft'],true)) fail();
    if (field('revision') !== fingerprint($post)) fail('Запись изменилась. Обновите список.',409);
    // An archive action in the desk never unpublishes an existing WP article.
    if (in_array($action,['remove','restore'],true)) {
        $uid = get_current_user_id();
        $hidden = get_user_meta($uid,'_cor_archived_posts',true) ?: [];
        $hidden = array_diff($hidden,[$id]);
        if ($action==='remove') $hidden[] = $id;
        update_user_meta($uid,'_cor_archived_posts',array_values($hidden));
        wp_send_json_success();
    }
    if (!in_array($action,['save','publish'],true) || ($action==='save' && $post->post_status==='publish')) fail();
    $data = input(true,$post->post_title);
    if (!current_user_can('manage_options') && preg_match('/\[[a-zA-Z_]/', $data['body']) && $data['body']!==$post->post_content) {
        fail('Изменять шорткоды можно только через WordPress.',422);
    }
    if (str_replace("\r\n", "\n", field('body')) === str_replace("\r\n", "\n", $post->post_content)) {
        $data['body'] = $post->post_content;
    }
    $cover = cover_upload();
    $cats=category_ids($data['category']);
    $changes = ['ID'=>$id,'post_title'=>$data['title'],'post_content'=>$data['body'],'post_category'=>array_values($cats)];
    if ($action==='publish') {
        $changes['post_status']='publish';
        $changes['post_content']=typeset_article($changes['post_content']);
    }

    if ($cover) $changes['_thumbnail_id']=attach($cover,$data['title'],$id);
    if (is_wp_error(wp_update_post(wp_slash($changes),true))) fail('Не удалось обновить запись.',500);
    if (!$cover && field('remove_cover')==='1') {
        update_post_meta($id,'_cor_cover_removed',1);
        delete_post_thumbnail($id);
    } elseif ($cover) delete_post_meta($id,'_cor_cover_removed');
    saved($action==='publish'?$id:0);
}

function change() {
    global $wpdb;
    $uid = get_current_user_id();
    $action = field('action');
    $key = field('id');
    if (!preg_match('/^-?\d{1,12}$/D',$key)) fail();
    $id = (int)$key;
    if ($action==='star') {
        if ($id>0) row($id);
        elseif (!$id || !chief() || get_post_type(-$id)!=='post') fail();
        $stars = (array)(get_user_meta($uid,'_cor_stars',true) ?: []);
        $stars = in_array($id,$stars,true) ? array_diff($stars,[$id]) : array_merge($stars,[$id]);
        update_user_meta($uid,'_cor_stars',array_values($stars));
        wp_send_json_success();
    }
    if ($id < 0) native_action(-$id,$action);
    if (!$id && ($action==='save' || ($action==='publish' && chief()))) {
        $data = input();
        $count = $wpdb->get_var($wpdb->prepare('SELECT COUNT(*) FROM '.table().' WHERE owner=%d AND created>=%s',
            $uid, current_datetime()->modify('-1 day')->format('Y-m-d H:i:s')));
        if (!chief() && $count>=10) fail('Сегодня уже отправлено 10 статей. Попробуйте завтра.',429);
        if (!$wpdb->insert(table(),['owner'=>$uid,'created'=>current_time('mysql'),
            'original'=>wp_json_encode($data,JSON_UNESCAPED_UNICODE),'cover'=>cover_upload()])) fail('Не удалось сохранить статью.',500);
        if ($action==='publish') {
            $new = row((int)$wpdb->insert_id);
            saved(publish($new,$data,$new->cover));
        }
        wp_send_json_success();
    }
    $r = row($id);
    if (!chief() && ($r->edition || $r->post_id)) fail();
    $where = ['id'=>$id,'revision'=>(int)field('revision')];
    $changes = ['revision'=>$where['revision']+1];
    if (in_array($action,['remove','restore'],true)) {
        $changes['archived'] = (int)($action==='remove');
    } elseif (!$r->archived && ($action==='save' || ($action==='publish' && chief()))) {
        $previous = json_decode($r->edition ?: $r->original,true);
        $data = input(false,$previous['title'] ?? '');
        $image = cover_upload();
        $edit = chief();
        $data['removeCover']=!$image && (field('remove_cover')==='1' || !empty($previous['removeCover']));
        if ($data['removeCover']) $changes[$edit?'edited_cover':'cover']=null;
        $changes[$edit?'edition':'original'] = wp_json_encode($data,JSON_UNESCAPED_UNICODE);
        if ($image) $changes[$edit?'edited_cover':'cover'] = $image;
    } else fail();
    if (!$wpdb->update(table(),$changes,$where)) fail('Статья изменилась. Обновите список перед сохранением.',409);
    if ($action==='publish') saved(publish($r,$data,$data['removeCover'] ? null : ($image ?: ($r->edited_cover ?: $r->cover))));
    wp_send_json_success();
}

add_action('admin_menu', function () {
    if (!owner_admin()) return;
    add_menu_page('Редакция Журнала','Редакция Журнала','manage_options','cor-redaction',__NAMESPACE__.'\\settings','dashicons-edit-page',6);
});

add_action('template_redirect',function () {
    global $wp;
    if (!preg_match('~^redaction(?:/users|/new|/edit/-?[1-9][0-9]*)?$~D',trim($wp->request,'/'))) return;
    status_header(200);
    nocache_headers();
    header('Cache-Control: private, no-store, max-age=0');
    header('X-Robots-Tag: noindex, nofollow');
    header("Content-Security-Policy: default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'");
    header('Referrer-Policy: same-origin');
    header('X-Content-Type-Options: nosniff');
    $signed = is_user_logged_in() && current_user_can('read') && (chief() || author_access(get_current_user_id()));
    if($signed && trim($wp->request,'/')==='redaction/users' && !chief()){wp_safe_redirect(home_url('/redaction/'));exit;}
    if (isset($_GET['picture'])) {
        if (!is_string($_GET['picture']) || !ctype_digit($_GET['picture'])) fail();
        if (!$signed) fail();
        picture(absint($_GET['picture']));
    }
    if ($_SERVER['REQUEST_METHOD']==='POST') {
        if (isset($_SERVER['HTTP_SEC_FETCH_SITE']) && $_SERVER['HTTP_SEC_FETCH_SITE']==='cross-site') fail();
        if (!$signed || !wp_verify_nonce(field('nonce'),'cor_desk')) fail('Обновите страницу и войдите снова.');
        if(in_array(field('action'),['directory','update-person','grant'],true))directory_action(field('action'));
        if (field('action')==='list') listing();
        change();
    }
    require __DIR__.'/desk.php';
    exit;
},-10);
