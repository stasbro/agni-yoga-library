<?php
/**
 * Plugin Name: Cor Ardens - Latin URLs
 * Description: Canonical Latin addresses and permanent redirects for library routes.
 * Version: 2.1.0
 */
defined('ABSPATH') || exit;

function ca_lat_map() {
    static $map = null;
    if ($map === null) $map = get_option('ca_latin_urls_v1', ['old'=>[],'new'=>[]]);
    return $map;
}
function ca_lat_path($url) {
    $path = wp_parse_url($url, PHP_URL_PATH);
    if (!is_string($path) || !str_starts_with($path, '/')) return '';
    $key=trim(rawurldecode($path),'/');
    return $key==='' ? '/' : '/'.$key.'/';
}
function ca_lat_rewrite($url) {
    if (!is_string($url) || !preg_match('/[\x80-\xff]|%d[0-4]/i',$url)) return $url;
    if (!preg_match('~^((?:https?://|//)(?:www\.)?corardens\.ru)?(/[^?#]*)([?#].*)?$~iD',$url,$m)) return $url;
    $map=ca_lat_map();
    $mapped=$map['old'][ca_lat_path($m[2])]??'';
    return $mapped ? ($m[1]??'').$mapped.($m[3]??'') : $url;
}
add_filter('home_url','ca_lat_rewrite',30);
add_filter('content_url','ca_lat_rewrite',30);
add_filter('wp_get_attachment_url','ca_lat_rewrite',30);
function ca_lat_links($html) {
    if (!is_string($html) || stripos($html,'href')===false) return $html;
    return preg_replace_callback('~(\bhref\s*=\s*)(["\'])(.*?)\2~is',static fn($m)=>$m[1].$m[2].ca_lat_rewrite($m[3]).$m[2],$html);
}
add_filter('the_content','ca_lat_links',99);
add_filter('wp_nav_menu_items','ca_lat_links',99);
add_action('parse_request',static function($wp){
    $path=ca_lat_path($_SERVER['REQUEST_URI']??'');
    if (!str_starts_with($path,'/books/') || !empty($wp->query_vars['p'])) return;
    $id=(int)(ca_lat_map()['new'][$path]??0);
    if (!$id) return;
    $post=get_post($id);
    if ($post && $post->post_status==='publish' && in_array($post->post_type,['ayl_book','ayl_page'],true)) {
        $wp->query_vars=['p'=>$id,'post_type'=>$post->post_type];
    }
},2);
add_action('template_redirect',static function(){
    if (!in_array($_SERVER['REQUEST_METHOD']??'GET',['GET','HEAD'],true)) return;
    $request=$_SERVER['REQUEST_URI']??'';
    $path=ca_lat_path($request);
    if (!$path || !preg_match('/\p{Cyrillic}/u',$path)) return;
    $mapped=ca_lat_map()['old'][$path]??'';
    if (!$mapped) return;
    $query=wp_parse_url($request,PHP_URL_QUERY);
    if (wp_safe_redirect(home_url($mapped).(is_string($query)&&$query!==''?'?'.$query:''),301,'Cor Ardens Latin URLs')) exit;
},-100);

function ca_lat_target() {
    return untrailingslashit(get_option('home'))==='https://corardens.ru' && get_template()==='cor-ardens' && function_exists('ayl_route_id');
}
function ca_lat_plan($validate=true) {
    global $wpdb;
    $routes=$wpdb->prefix.'ayl_routes';
    // Read only public book/library routes. Archive keys and hash aliases are deliberately unchanged.
    $rows=$wpdb->get_results("SELECT r.path,r.post_id,p.post_type,p.post_name FROM $routes r JOIN $wpdb->posts p ON p.ID=r.post_id WHERE (r.path LIKE '/books/%' OR r.path LIKE '/library/%') AND p.post_status='publish' AND r.path REGEXP '[^ -~]'",ARRAY_A);
    $old=[];$new=[];$conflicts=[];$books=[];
    foreach($rows as $row) {
        $path=$row['path']; $id=(int)$row['post_id'];
        if (!preg_match('/\p{Cyrillic}/u',$path)) continue;
        if (str_starts_with($path,'/library/')) {
            $canonical=get_post_meta($id,'_ayl_path',true);
            $latin='/'.trim((string)$canonical,'/').'/';
            if (!preg_match('~^/books/[a-z0-9/-]+/$~D',$latin) || ($validate && ayl_route_id($latin)!==$id)) {
                $conflicts[]=$path;
                continue;
            }
            $old[$path]=$latin;
            continue;
        }
        if (!preg_match('~^/books/(tetrad-[0-9а-б-]+)/(?:[a-z0-9-]+/)?$~Du',$path,$m)) {
            $conflicts[]=$path;
            continue;
        }
        $latin=strtr($path,['а'=>'a','б'=>'b']);
        $occupied=$validate ? ayl_route_id($latin) : 0;
        if (($occupied && $occupied!==$id)||(!empty($new[$latin]) && $new[$latin]!==$id)) {
            $conflicts[]=$path;
            continue;
        }
        $old[$path]=$latin;
        $new[$latin]=$id;
        $books[$m[1]]=true;
    }
    $ordinary=$wpdb->get_results("SELECT ID,post_type,post_name FROM $wpdb->posts WHERE post_status='publish' AND post_type IN ('post','page') AND post_name REGEXP '[^a-z0-9_-]'",ARRAY_A);
    $other=[];
    $oldFront=in_array(rawurldecode(get_post_field('post_name',201)),['проверочный-перенос-библиотеки','library-migration'],true);
    foreach($ordinary as $row) if (!($oldFront && (int)$row['ID']===201) && preg_match('/\p{Cyrillic}/u',rawurldecode($row['post_name']))) $other[]=$row;
    $terms=$wpdb->get_results("SELECT t.term_id,t.slug,tt.taxonomy FROM $wpdb->terms t JOIN $wpdb->term_taxonomy tt ON tt.term_id=t.term_id WHERE tt.taxonomy IN ('category','post_tag') AND tt.count>0 AND t.slug REGEXP '[^a-z0-9_-]'",ARRAY_A);
    foreach($terms as $row) if(preg_match('/\p{Cyrillic}/u',rawurldecode($row['slug']))) $other[]=$row;
    $f=get_post(47897);
    if ($f && $f->post_type==='post' && $f->post_status==='publish' && $f->post_name==='jeff-foster') {
        $old['/journal/джефф-фостер-о-духовности/']='/journal/jeff-foster/';
    }
    if ($oldFront) {
        $old['/проверочный-перенос-библиотеки/']='/';
    }
    foreach ([4=>['изкниги','iz-knigi'],5=>['джефффостер','jeff-foster']] as $id=>[$legacy,$slug]) {
        $term=get_term($id,'category');
        if (!$term instanceof WP_Term || $term->slug!==$slug) continue;
        $actual=get_term_link($term);
        if (!is_wp_error($actual)) {
            $newCategory=ca_lat_path($actual);
            if ($newCategory==='/journal/category/'.$slug.'/') {
                $old['/journal/category/'.$legacy.'/']=$newCategory;
            }
        }
    }
    $docs=[];
    $docdir=WP_CONTENT_DIR.'/uploads/source-docx';
    if (realpath($docdir)===$docdir) {
        foreach (new DirectoryIterator($docdir) as $file) {
            $name=$file->getFilename();
            if (!preg_match('~^[0-9.а-б]+\.docx$~Du',$name) || !preg_match('/[аб]/u',$name) || !$file->isFile() || $file->isLink()) continue;
            $latin=strtr($name,['а'=>'a','б'=>'b']);
            $src=$docdir.'/'.$name;
            $dst=$docdir.'/'.$latin;
            if (is_link($dst) || (file_exists($dst) && (!is_file($dst) || hash_file('sha256',$src)!==hash_file('sha256',$dst)))) {
                $conflicts[]=$latin;
                continue;
            }
            $old[ca_lat_path('/wp-content/uploads/source-docx/'.$name)]='/wp-content/uploads/source-docx/'.$latin;
            $docs[$src]=$dst;
        }
    }
    ksort($old);ksort($new);

    return compact('old','new','conflicts','books','other','docs');
}
function ca_lat_scan($after,$plan) {
    global $wpdb;
    $types="'post','page','ayl_page','ayl_book','ayl_collection','wp_navigation','wp_block','nav_menu_item'";
    $rows=$wpdb->get_results($wpdb->prepare("SELECT ID,post_content FROM $wpdb->posts WHERE ID>%d AND post_status='publish' AND post_type IN ($types) ORDER BY ID LIMIT 3500",$after),ARRAY_A);
    $found=[];$unknown=[];$old=$plan['old'];
    $take=static function($value,$id) use (&$found,&$unknown,$old) {
        $url=html_entity_decode($value,ENT_QUOTES|ENT_HTML5,'UTF-8');
        $host=wp_parse_url($url,PHP_URL_HOST);
        if ($host && !in_array(strtolower($host),['corardens.ru','www.corardens.ru'],true)) return;
        $path=ca_lat_path($url);
        if (!$path || !preg_match('/\p{Cyrillic}/u',$path)) return;
        if (isset($old[$path])) $found[$path]=true;
        else $unknown[$path]=$id;
    };
    foreach($rows as $row) {
        if (preg_match_all('~\bhref\s*=\s*(["\'])(.*?)\1~is',$row['post_content'],$matches)) {
            foreach($matches[2] as $v) $take($v,(int)$row['ID']);
        }
    }
    if (!$after) {
        $urls=$wpdb->get_results("SELECT m.post_id,m.meta_value FROM $wpdb->postmeta m JOIN $wpdb->posts p ON p.ID=m.post_id WHERE m.meta_key='_menu_item_url' AND p.post_status='publish'",ARRAY_A);
        foreach($urls as $row) $take($row['meta_value'],(int)$row['post_id']);
    }
    return ['after'=>$rows?(int)end($rows)['ID']:$after,'count'=>count($rows),'known'=>array_keys($found),'unknown'=>$unknown];
}
add_action('admin_menu',static function(){
    if (!ca_lat_target()) return;
    add_management_page('Cor Ardens URL','Cor Ardens URL','manage_options','cor-latin-urls',static function(){
        if (!current_user_can('manage_options')) wp_die('Unavailable');
        echo '<div class="wrap"><h1>Cor Ardens URL</h1>';
        foreach(['plan'=>'Проверить адреса','scan'=>'Проверить ссылки в материалах','apply'=>'Включить латинские адреса'] as $mode=>$label) {
            echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="ca_lat"><input type="hidden" name="mode" value="'.esc_attr($mode).'">';
            if ($mode==='scan') echo '<label>Cursor <input name="cursor" type="number" value="0"></label>';
            wp_nonce_field('ca_lat');
            submit_button($label);
            echo '</form>';
        }
        echo '</div>';
    });
});
add_action('admin_post_ca_lat',static function(){
    if (!ca_lat_target() || !current_user_can('manage_options')) wp_die('Unavailable');
    check_admin_referer('ca_lat');
    $mode=sanitize_key($_POST['mode']??'');
    // Binding the scan to the production route inventory avoids guessing localized URLs.
    $plan=ca_lat_plan($mode!=='scan');
    if ($mode==='scan') $report=ca_lat_scan(absint($_POST['cursor']??0),$plan);
    else {
        $report=['books'=>array_keys($plan['books']),'routes'=>count($plan['new']),'redirects'=>count($plan['old'])-count($plan['docs']),'downloads'=>count($plan['docs']),'conflicts'=>$plan['conflicts'],'other'=>$plan['other']];
        if ($mode==='apply') {
            if ($plan['conflicts']||$plan['other']||!$plan['new']) wp_die('Review conflicts before enabling');
            if (!get_option('ca_latin_urls_v1_before',null)) {
                add_option('ca_latin_urls_v1_before',['enabled'=>get_option('ca_latin_urls_v1',false),'time'=>time()],'',false);
            }
            foreach($plan['docs'] as $src=>$dst) {
                if (is_file($dst)) continue;
                $tmp=tempnam(dirname($dst),'.cor-url-');
                if (!$tmp || !copy($src,$tmp) || hash_file('sha256',$tmp)!==hash_file('sha256',$src) || !chmod($tmp,0644) || !rename($tmp,$dst)) {
                    if ($tmp && is_file($tmp)) unlink($tmp);
                    wp_die('A download could not be copied');
                }
            }
            $value=['old'=>$plan['old'],'new'=>$plan['new']];
            update_option('ca_latin_urls_v1',$value,false);
            if (get_option('ca_latin_urls_v1')!==$value) wp_die('Address map was not saved');
            delete_transient('cor_first_pages_v1');
            if (has_action('litespeed_purge_all')) do_action('litespeed_purge_all');
            $report['enabled']=true;
        }
    }
    wp_die('<pre>'.esc_html(wp_json_encode($report,JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT)).'</pre>','Cor Ardens URL',['response'=>200]);
});
