<?php
defined('ABSPATH') || exit;

function ayl_job_path($id) {
    return preg_match('/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/D',$id) ? '/migration/jobs/'.$id : '';
}
function ayl_owned_job($id) {
    $path=ayl_job_path($id);
    if(!$path||!is_file($path.'/request.json'))return new WP_Error('job','Задание не найдено.');
    $request=json_decode(file_get_contents($path.'/request.json'),true);
    if((int)($request['owner']??0)!==get_current_user_id())return new WP_Error('owner','Нет доступа к этому заданию.');
    return $path;
}
function ayl_validate_bundle($bundle) {
    if(!is_array($bundle)||!is_array($bundle['book']??null)||!is_array($bundle['pages']??null)||count($bundle['pages'])<1||count($bundle['pages'])>1000)return new WP_Error('bundle','Неверный формат книги.');
    $book=$bundle['book'];
    if(!is_string($book['key']??null)||!preg_match('/^[a-zA-Z0-9:._-]{1,120}$/D',$book['key'])||!is_string($book['title']??null)||!trim($book['title']))return new WP_Error('book','У книги должны быть название и корректный ключ.');
    if(ayl_find('ayl_book',$book['key']))return new WP_Error('duplicate','Эта книга уже есть в библиотеке. Повторный импорт не заменяет редакторские правки.');
    $document_hash=$book['archive']['sourceSHA256']??'';
    if($document_hash&&is_string($document_hash)&&preg_match('/^[a-f0-9]{64}$/D',$document_hash)){
        $duplicates=get_posts(['post_type'=>'ayl_book','post_status'=>'any','numberposts'=>1,'meta_query'=>['relation'=>'OR',['key'=>'_ayl_document_hash','value'=>$document_hash],['key'=>'_ayl_archive','value'=>$document_hash,'compare'=>'LIKE']]]);
        if($duplicates)return new WP_Error('duplicate_document','Этот исходный документ уже импортирован. Существующая редакция не изменена.');
    }
    $seen=[];$warnings=(array)($bundle['warnings']??[]);
    foreach($bundle['pages'] as &$page){
        if(!is_array($page)||!is_string($page['key']??null)||isset($seen[$page['key']])||!is_string($page['html']??null)||strlen($page['html'])>2000000)return new WP_Error('page','Неверный текст или повторяющийся ключ страницы.');
        $seen[$page['key']]=true;
        $safe=wp_kses_post($page['html']);
        if($safe!==$page['html'])$warnings[]='Разметка страницы «'.sanitize_text_field($page['title']??'').' очищена WordPress; проверьте предпросмотр.';
        $page['html']=$safe;
        $blocks=ayl_blocks($safe);
        if(!$blocks||in_array(null,$blocks,true)||trim(preg_replace('/<p\b[^>]*>.*?<\/p>/s','',$safe))!=='')return new WP_Error('structure','Каждый абзац должен иметь уникальную привязку. Подготовьте JSON штатным конвертером.');
        preg_match_all('/<img\b[^>]*src="([^"]+)"/i',$safe,$images);
        foreach($images[1] as $src)if(!preg_match('~^(?:assets/notebooks/images/[a-zA-Z0-9_-]+/[a-f0-9]+\.(?:png|jpe?g|gif|webp)|/wp-content/(?:plugins/agni-library/assets|uploads)/[^"<>]+)$~D',$src))return new WP_Error('image','Изображение с внешним или небезопасным адресом требует отдельного импорта.');
        if(!is_array($page['notes']??[]))return new WP_Error('notes','Неверный список примечаний.');
        foreach($page['notes'] as &$note){if(!is_array($note)||!is_string($note['id']??null))return new WP_Error('note','Неверное примечание.');$note['html']=wp_kses_post($note['html']??wpautop(esc_html($note['text']??'')));}
        unset($note);
        preg_match_all('/docx-note-(\d+)(?:\s|"|$)/',$safe,$anchors);$note_ids=array_column($page['notes'],'id');
        foreach($anchors[1] as $number)if(!in_array('docx-'.$number,$note_ids,true))return new WP_Error('missing_note','В тексте есть ссылка на отсутствующее примечание '.$number.'.');
    }
    unset($page);$bundle['warnings']=array_values(array_unique(array_map('sanitize_text_field',$warnings)));
    return $bundle;
}

add_action('admin_menu',function(){add_submenu_page('edit.php?post_type=ayl_book','Импорт книги','Импорт книги','manage_options','ayl-import','ayl_import_screen');});
add_action('admin_enqueue_scripts',function(){
    if(($_GET['page']??'')==='ayl-import'){
        wp_enqueue_style('ayl-import-colors',plugins_url('assets/notebook-colors.css',__FILE__),[],'0.3.0');
        wp_add_inline_style('ayl-import-colors','.ayl-import-preview{font:18px/25px Georgia,serif}.ayl-import-preview img{max-width:100%;height:auto}.source-bracket{color:#aaa89f}.docx-color-ff0000{color:#da4d4d!important}');
    }
});
add_action('admin_post_ayl_upload_import',function(){
    if(!current_user_can('manage_options'))wp_die('Нет доступа.','',['response'=>403]);
    check_admin_referer('ayl-upload');
    $file=$_FILES['book_file']??null;
    if(!$file||$file['error']!==UPLOAD_ERR_OK||$file['size']>30*1024*1024||!is_uploaded_file($file['tmp_name']))wp_die('Не удалось загрузить файл. Максимум — 30 МБ.','',['response'=>400,'back_link'=>true]);
    $format=strtolower(pathinfo($file['name'],PATHINFO_EXTENSION));
    if(!in_array($format,['json','docx'],true))wp_die('Выберите DOCX или подготовленный JSON.','',['response'=>400,'back_link'=>true]);
    $id=wp_generate_uuid4();$path=ayl_job_path($id);
    if(!wp_mkdir_p($path)||!copy($file['tmp_name'],$path.'/source.'.$format))wp_die('Не удалось сохранить оригинал.','',['response'=>500]);
    chmod($path,0700);chmod($path.'/source.'.$format,0600);
    $request=['owner'=>get_current_user_id(),'format'=>$format,'filename'=>sanitize_file_name($file['name']),
        'title'=>sanitize_text_field(wp_unslash($_POST['book_title']??'')),
        'date'=>sanitize_text_field(wp_unslash($_POST['book_date']??'')),
        'section'=>in_array($_POST['book_section']??'',['urusvati','agni-yoga','grani','mahatma','shelf'],true)?$_POST['book_section']:'urusvati'];
    file_put_contents($path.'/request.tmp',wp_json_encode($request,JSON_UNESCAPED_UNICODE));rename($path.'/request.tmp',$path.'/request.json');
    wp_safe_redirect(admin_url('edit.php?post_type=ayl_book&page=ayl-import&job='.$id));exit;
});

function ayl_commit_bundle($bundle,$job) {
    $bundle=ayl_validate_bundle($bundle);if(is_wp_error($bundle))return $bundle;
    $lock='ayl_import_lock_'.hash('sha256',$bundle['book']['key']);
    if(!add_option($lock,time(),'','no'))return new WP_Error('locked','Эта книга уже обрабатывается.');
    $created=[];
    try{
        if(ayl_find('ayl_book',$bundle['book']['key']))throw new RuntimeException('Книга уже импортирована.');
        $book=$bundle['book'];$id=wp_insert_post(wp_slash(['post_type'=>'ayl_book','post_status'=>'draft','post_title'=>sanitize_text_field($book['title']),'post_name'=>sanitize_title($book['slug']??$book['title']),'post_content'=>wpautop(esc_html($book['description']??''))]),true);
        if(is_wp_error($id))throw new RuntimeException($id->get_error_message());$created[]=$id;
        update_post_meta($id,'_ayl_key',$book['key']);update_post_meta($id,'_ayl_archive',wp_slash($book['archive']??[]));update_post_meta($id,'_ayl_section',sanitize_key($book['section']??'urusvati'));update_post_meta($id,'_ayl_import_pending',1);
        if(!empty($book['archive']['sourceSHA256']))update_post_meta($id,'_ayl_document_hash',$book['archive']['sourceSHA256']);
        $replacements=[];$uploads=wp_upload_dir();
        if(!empty($bundle['images'])){
            if($uploads['error'])throw new RuntimeException($uploads['error']);
            $dir=$uploads['basedir'].'/agni/'.basename($job);wp_mkdir_p($dir);
            foreach($bundle['images'] as $image){
                if(!is_string($image)||!preg_match('~^assets/notebooks/images/[a-zA-Z0-9_-]+/[a-f0-9]+\.(?:png|jpe?g|gif|webp)$~D',$image)||!is_file($job.'/'.$image))throw new RuntimeException('Неверное вложение изображения.');
                $target=$dir.'/'.basename($image);if(!copy($job.'/'.$image,$target))throw new RuntimeException('Не удалось перенести изображение.');
                $replacements[$image]=$uploads['baseurl'].'/agni/'.basename($job).'/'.basename($image);
            }
        }
        foreach($bundle['pages'] as $index=>$page){
            $html=strtr($page['html'],$replacements);
            $page_id=wp_insert_post(wp_slash(['post_type'=>'ayl_page','post_status'=>'draft','post_parent'=>$id,'menu_order'=>$index,'post_title'=>sanitize_text_field($page['title']??('Страница '.($index+1))),'post_name'=>'book-'.$id.'-'.($index+1),'post_content'=>$html]),true);
            if(is_wp_error($page_id))throw new RuntimeException($page_id->get_error_message());$created[]=$page_id;
            foreach(['_ayl_key'=>$page['key'],'_ayl_label'=>sanitize_text_field($page['label']??(string)($index+1)),'_ayl_path'=>sanitize_text_field($page['path']??''),'_ayl_notes'=>$page['notes']??[],'_ayl_source_hash'=>$page['source_hash']??''] as $key=>$value)update_post_meta($page_id,$key,wp_slash($value));
            if(get_post($page_id)->post_content!==$html)throw new RuntimeException('WordPress изменил текст страницы при сохранении. Импорт отменён.');
        }
        update_post_meta($id,'_ayl_source_job',basename($job));
        return ['book_id'=>$id,'pages'=>count($bundle['pages']),'notes'=>array_sum(array_map(fn($p)=>count($p['notes']??[]),$bundle['pages']))];
    }catch(Throwable $error){foreach(array_reverse($created) as $post_id)wp_delete_post($post_id,true);return new WP_Error('import_failed',$error->getMessage());}
    finally{delete_option($lock);}
}
add_action('admin_post_ayl_commit_import',function(){
    if(!current_user_can('manage_options'))wp_die('Нет доступа.','',['response'=>403]);
    $id=sanitize_text_field(wp_unslash($_POST['job']??''));check_admin_referer('ayl-commit-'.$id);
    if(empty($_POST['reviewed']))wp_die('Подтвердите проверку предпросмотра.','',['response'=>400,'back_link'=>true]);
    $job=ayl_owned_job($id);if(is_wp_error($job))wp_die(esc_html($job->get_error_message()),'',['response'=>403]);
    $result=json_decode(file_get_contents($job.'/result.json'),true);
    if(empty($result['ok']))wp_die('Нет готового результата обработки.','',['response'=>400]);
    $import=ayl_commit_bundle($result['bundle'],$job);
    if(is_wp_error($import)){file_put_contents($job.'/import-error.json',wp_json_encode(['error'=>$import->get_error_message()]));wp_die(esc_html($import->get_error_message()),'',['response'=>400,'back_link'=>true]);}
    file_put_contents($job.'/imported.json',wp_json_encode($import));
    wp_safe_redirect(admin_url('edit.php?post_type=ayl_book&page=ayl-import&job='.$id));exit;
});

add_action('transition_post_status',function($new,$old,$post){
    if($post->post_type!=='ayl_book'||$new===$old)return;
    if($old==='publish'&&$new!=='publish'){
        foreach(get_posts(['post_type'=>'ayl_page','post_parent'=>$post->ID,'post_status'=>'publish','numberposts'=>-1]) as $page){update_post_meta($page->ID,'_ayl_hidden_with_book',1);wp_update_post(['ID'=>$page->ID,'post_status'=>'draft']);}
    }
    if($new==='publish'&&$old!=='publish'){
        $pending=get_post_meta($post->ID,'_ayl_import_pending',true);
        foreach(get_posts(['post_type'=>'ayl_page','post_parent'=>$post->ID,'post_status'=>'draft','numberposts'=>-1]) as $page){
            if($pending||get_post_meta($page->ID,'_ayl_hidden_with_book',true)){wp_update_post(['ID'=>$page->ID,'post_status'=>'publish']);delete_post_meta($page->ID,'_ayl_hidden_with_book');}
        }
        delete_post_meta($post->ID,'_ayl_import_pending');
    }
},10,3);

function ayl_import_screen(){
    if(!current_user_can('manage_options'))return;
    echo '<div class="wrap"><h1>Импорт книги</h1><p>Загрузите DOCX тетради или подготовленный JSON. Сначала появится предпросмотр, затем книга будет сохранена черновиком. Оригинал хранится вне публичной папки.</p>';
    $id=sanitize_text_field(wp_unslash($_GET['job']??''));
    if(!$id){
        if(!is_file('/migration/jobs/.heartbeat')||time()-(float)file_get_contents('/migration/jobs/.heartbeat')>15)echo '<div class="notice notice-warning"><p>Локальный конвертер не запущен. Перезапустите сайт через start.sh.</p></div>';
        echo '<form action="'.esc_url(admin_url('admin-post.php')).'" method="post" enctype="multipart/form-data"><input type="hidden" name="action" value="ayl_upload_import">';wp_nonce_field('ayl-upload');
        echo '<p><label>Название книги<br><input class="regular-text" name="book_title" required></label></p><p><label>Датировка<br><input class="regular-text" name="book_date"></label></p><p><label>Раздел<br><select name="book_section">';
        foreach(['urusvati'=>'Тетради Урусвати','agni-yoga'=>'Агни Йога','grani'=>'Грани Агни Йоги','mahatma'=>'Письма Махатм','shelf'=>'Полка Агни Йоги'] as $value=>$label)echo '<option value="'.esc_attr($value).'">'.esc_html($label).'</option>';
        echo '</select></label></p><p><input type="file" name="book_file" accept=".docx,.json" required></p><button class="button button-primary">Подготовить предпросмотр</button></form></div>';return;
    }
    $job=ayl_owned_job($id);if(is_wp_error($job)){echo '<p>'.esc_html($job->get_error_message()).'</p></div>';return;}
    if(is_file($job.'/imported.json')){$done=json_decode(file_get_contents($job.'/imported.json'),true);echo '<div class="notice notice-success"><p>Книга сохранена черновиком. Страниц: '.(int)$done['pages'].', примечаний: '.(int)$done['notes'].'.</p></div><p><a class="button button-primary" href="'.esc_url(get_edit_post_link($done['book_id'])).'">Открыть книгу в редакторе</a></p><p>При публикации книги её импортированные страницы будут опубликованы вместе с ней.</p></div>';return;}
    if(!is_file($job.'/result.json')){echo '<p role="status">Обрабатываем документ…</p><p>Если обработка затянулась, проверьте, запущен ли конвертер.</p><script>setTimeout(()=>location.reload(),2000)</script></div>';return;}
    $result=json_decode(file_get_contents($job.'/result.json'),true);
    if(empty($result['ok'])){echo '<div class="notice notice-error"><p>'.esc_html($result['error']??'Не удалось обработать файл.').'</p></div></div>';return;}
    $bundle=ayl_validate_bundle($result['bundle']);if(is_wp_error($bundle)){echo '<div class="notice notice-error"><p>'.esc_html($bundle->get_error_message()).'</p></div></div>';return;}
    echo '<h2>'.esc_html($bundle['book']['title']).'</h2><p>'.count($bundle['pages']).' страниц · '.array_sum(array_map(fn($p)=>count($p['notes']??[]),$bundle['pages'])).' примечаний</p>';
    foreach($bundle['warnings'] as $warning)echo '<div class="notice notice-warning"><p>'.esc_html($warning).'</p></div>';
    $index=max(0,min(count($bundle['pages'])-1,absint($_GET['source_page']??0)));
    echo '<form method="get"><input type="hidden" name="post_type" value="ayl_book"><input type="hidden" name="page" value="ayl-import"><input type="hidden" name="job" value="'.esc_attr($id).'"><label>Страница <select name="source_page">';
    foreach($bundle['pages'] as $i=>$page)echo '<option value="'.(int)$i.'" '.selected($index,$i,false).'>'.esc_html($page['title']).'</option>';
    echo '</select></label> <button class="button">Показать</button></form><div class="ayl-import-preview" style="max-width:760px;background:#fff;padding:24px;margin:24px 0;border:1px solid #ddd">';
    $page=$bundle['pages'][$index];$preview=$page['html'];
    foreach((array)($bundle['images']??[]) as $image_index=>$image){
        $url=wp_nonce_url(add_query_arg(['action'=>'ayl_preview_image','job'=>$id,'image'=>$image_index],admin_url('admin-post.php')),'ayl-image-'.$id);
        $preview=str_replace('src="'.esc_attr($image).'"','src="'.esc_url($url).'"',$preview);
    }
    echo wp_kses_post($preview);
    foreach($page['notes']??[] as $note)echo '<details><summary>'.esc_html($note['label']??'Примечание').'</summary>'.wp_kses_post($note['html']).'</details>';
    echo '</div><form action="'.esc_url(admin_url('admin-post.php')).'" method="post"><input type="hidden" name="action" value="ayl_commit_import"><input type="hidden" name="job" value="'.esc_attr($id).'">';wp_nonce_field('ayl-commit-'.$id);
    echo '<p><label><input type="checkbox" name="reviewed" value="1" required> Предпросмотр и предупреждения проверены</label></p><button class="button button-primary">Импортировать черновик</button></form></div>';
}

add_action('admin_post_ayl_preview_image',function(){
    if(!current_user_can('manage_options'))wp_die('Нет доступа.','',['response'=>403]);
    $id=sanitize_text_field(wp_unslash($_GET['job']??''));check_admin_referer('ayl-image-'.$id);
    $job=ayl_owned_job($id);if(is_wp_error($job))wp_die('Нет доступа.','',['response'=>403]);
    $result=json_decode(file_get_contents($job.'/result.json'),true);
    $image=$result['bundle']['images'][absint($_GET['image']??0)]??'';
    if(!is_string($image)||!preg_match('~^assets/notebooks/images/[a-zA-Z0-9_-]+/[a-f0-9]+\.(?:png|jpe?g|gif|webp)$~D',$image)||!is_file($job.'/'.$image))wp_die('Изображение не найдено.','',['response'=>404]);
    nocache_headers();header('X-Content-Type-Options: nosniff');header('Content-Type: '.(wp_check_filetype($image)['type']?:'image/png'));readfile($job.'/'.$image);exit;
});
