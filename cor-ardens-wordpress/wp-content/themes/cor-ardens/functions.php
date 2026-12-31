<?php
defined('ABSPATH') || exit;
add_action('after_setup_theme',function(){add_theme_support('title-tag');add_theme_support('post-thumbnails');});
add_filter('show_admin_bar','__return_false');
// Use the same CA mark for browser tabs, bookmarks and saved home-screen shortcuts.
add_filter('get_site_icon_url',function($url,$size){
 $sizes=[32,180,192,270,512];$file=512;
 foreach($sizes as $candidate){if($candidate>=$size){$file=$candidate;break;}}
 return get_theme_file_uri('assets/branding/favicon-'.$file.'.png?v=ca2');
},10,2);
add_action('wp_head',function(){echo '<link rel="icon" type="image/svg+xml" href="'.esc_url(get_theme_file_uri('assets/branding/favicon.svg?v=ca2')).'">';},100);
add_action('wp_enqueue_scripts',function(){
 wp_enqueue_style('ayl-reader',plugins_url('agni-library/reader.css'),[],'0.4.1');
 wp_enqueue_style('reference',get_theme_file_uri('reference-style.css'),['ayl-reader'],filemtime(get_theme_file_path('reference-style.css')));
 wp_enqueue_style('reference-pages',get_theme_file_uri('reference-design-pages.css'),['reference'],filemtime(get_theme_file_path('reference-design-pages.css')));
 wp_enqueue_style('cor-ardens',get_stylesheet_uri(),['reference-pages'],filemtime(get_theme_file_path('style.css')));
 wp_enqueue_style('cor-visual-refresh',get_theme_file_uri('visual-refresh.css'),['cor-ardens'],filemtime(get_theme_file_path('visual-refresh.css')));
 wp_enqueue_style('cor-reader-ui',get_theme_file_uri('reader-ui.css'),['cor-visual-refresh'],filemtime(get_theme_file_path('reader-ui.css')));
 wp_enqueue_style('cor-symphony-preview',get_theme_file_uri('symphony-preview.css'),['cor-reader-ui'],filemtime(get_theme_file_path('symphony-preview.css')));
 wp_enqueue_style('cor-newsletter',get_theme_file_uri('newsletter.css'),['cor-visual-refresh'],filemtime(get_theme_file_path('newsletter.css')));
 wp_enqueue_style('ayl-colors',plugins_url('agni-library/assets/notebook-colors.css'),[],'0.3.0');
 wp_enqueue_script('ayl-notes',plugins_url('agni-library/reader.js'),[],filemtime(WP_PLUGIN_DIR.'/agni-library/reader.js'),true);
 if (is_front_page() || is_page('journal')) {
  wp_enqueue_script('cor-cover-palette',get_theme_file_uri('cover-palette.js'),[],filemtime(get_theme_file_path('cover-palette.js')),true);
 }
 if (is_page('mahatma')) {
  wp_enqueue_style('cor-mahatma-toc',get_theme_file_uri('mahatma-toc.css'),['cor-visual-refresh'],filemtime(get_theme_file_path('mahatma-toc.css')));
  wp_enqueue_script('cor-mahatma-toc',get_theme_file_uri('mahatma-toc.js'),[],filemtime(get_theme_file_path('mahatma-toc.js')),true);
 }
 wp_enqueue_script('cor-typography',get_theme_file_uri('typography.js'),[],filemtime(get_theme_file_path('typography.js')),true);
 wp_enqueue_script('cor-ardens',get_theme_file_uri('theme.js'),[],filemtime(get_theme_file_path('theme.js')),true);
 wp_localize_script('cor-ardens','aylPublic',['search'=>rest_url('agni/v1/search'),'searchPage'=>home_url('/search/'),'catalog'=>home_url('/urusvati/'),'bookInfo'=>rest_url('agni/v1/book-info/'),'subscribe'=>rest_url('agni/v1/subscribe')]);
});
// Load the shared interaction styles after page-specific and account controls.
add_action('wp_enqueue_scripts',function(){
 wp_enqueue_style('cor-form-interactions',get_theme_file_uri('form-interactions.css'),['cor-reader-ui'],filemtime(get_theme_file_path('form-interactions.css')));
},999);
require_once __DIR__.'/design-data.php';
require_once __DIR__.'/arrivals.php';
require_once __DIR__.'/design-components.php';
require_once __DIR__.'/book-catalog.php';
require_once __DIR__.'/parts/journal-related-book.php';
require_once __DIR__.'/parts/related-reading.php';
// The publication byline is independent of the author credited inside the source text.
add_action('add_meta_boxes_post',function(){add_meta_box('ayl-publication-author','Автор публикации',function($post){wp_nonce_field('ayl_publication_author','ayl_publication_nonce');echo '<label for="ayl-publication-name">Имя в подписи статьи</label><input class="widefat" id="ayl-publication-name" name="ayl_publication_author" value="'.esc_attr(get_post_meta($post->ID,'_ayl_publication_author',true)).'"><p>Если поле пустое, используется имя автора записи WordPress.</p>';},'post','side');});
add_action('save_post_post',function($id){if(wp_is_post_revision($id)||wp_is_post_autosave($id)||!current_user_can('edit_post',$id)||!wp_verify_nonce($_POST['ayl_publication_nonce']??'','ayl_publication_author'))return;update_post_meta($id,'_ayl_publication_author',sanitize_text_field(wp_unslash($_POST['ayl_publication_author']??'')));});

require_once __DIR__.'/article-share.php';
add_filter('the_content',function($html){$html=str_replace(['href="#cooperation"','href="cooperation/"','href="/cooperation/"'],'href="'.esc_url(home_url('/cooperation/')).'"',$html);$html=preg_replace('~<p\b[^>]*>\s*<a\b[^>]*class="[^"]*notebook-history-link[^"]*"[^>]*>.*?</a>\s*</p>~s','',$html);return preg_replace('~<a\b[^>]*class="[^"]*notebook-history-link[^"]*"[^>]*>.*?</a>~s','',$html);},20);

// Imported editorial images must also work when WordPress lives under /ay/.
add_filter('the_content',function($html){return preg_replace_callback('~\b(src|href)="(/wp-content/[^"\s]*)"~',fn($m)=>$m[1].'="'.esc_url(content_url(substr($m[2],strlen('/wp-content')))).'"',$html);},25);

// Local imports predate the illustration added to the live page via Media Library.
add_filter('the_content', function($html) {
    if (!is_page('faq') || str_contains($html, 'cor-ardens-heart')) return $html;
    $end = 'круглосуточно без выходных.</p>';
    $image = '<img src="'.esc_url(get_theme_file_uri('assets/cor-ardens-heart.jpg')).'" width="1640" height="982" loading="lazy" style="display:block;width:100%;height:auto;margin:32px 0 0" alt="Пылающее сердце с цветущей ветвью в лучах света">';
    return str_replace($end, $end.$image, $html);
}, 12);

