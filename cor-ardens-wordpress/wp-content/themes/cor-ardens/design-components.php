<?php
defined('ABSPATH')||exit;
function cor_local_html($html){
 $html=cor_book_copy_view($html);
 return preg_replace_callback('~\b(href|src)="([^"#][^"]*)"~',function($m){$url=$m[2];if(preg_match('~^(?:https?:|mailto:|data:|tel:)~',$url))return $m[0];$url=str_starts_with($url,'assets/')?get_theme_file_uri($url):home_url('/'.ltrim($url,'/'));return $m[1].'="'.esc_url($url).'"';},$html);
}
// Keep editorial book descriptions in WordPress, accessible to the editor and MCP.
function cor_book_copy_view($html){
 foreach(['home-cryptograms'=>'65','home-buddhism'=>'64','home-leader'=>'41'] as $class=>$key){
  if(!str_contains($html,$class))continue;
  $id=ayl_find('ayl_book',$key);if(!$id)continue;
  $intro=get_post_meta($id,'_cor_description_intro',true);
  $body=get_post_meta($id,'_cor_description_body',true);
  $cover = get_the_post_thumbnail($id, 'medium_large', ['loading' => 'lazy']);
  $html=preg_replace_callback('~<section\b[^>]*class="[^"]*\b'.preg_quote($class,'~').'\b[^"]*"[^>]*>.*?</section>~s',function($m)use($intro,$body,$cover){
   $section=$m[0];
   if($intro!=='')$section=preg_replace_callback('~(<p class="home-section-intro">).*?(</p>)~s',fn($p)=>$p[1].esc_html($intro).$p[2],$section,1);
   if($body!=='')$section=preg_replace_callback('~(<div class="home-copy">).*?(</div>)~s',fn($p)=>$p[1].wpautop(esc_html($body)).$p[2],$section,1);
   if($cover)$section=preg_replace_callback('~(<figure\b[^>]*>).*?(</figure>)~s',
    fn($figure)=>$figure[1].$cover.$figure[2],$section,1);
   return $section;
  },$html);
 }
 return $html;
}
function cor_section($id){return get_post_meta($id,'_ayl_section',true)?:'urusvati';}
function cor_section_title($section){return ['urusvati'=>'Тетради Урусвати','legacy'=>'Тетради Урусвати','agni-yoga'=>'Агни Йога','grani'=>'Грани Агни Йоги','shelf'=>'Полка Агни Йоги','mahatma'=>'Письма Махатм','nikolai'=>'Николай Рерих'][$section]??(cor_book_catalog_sections()[$section][0]??'Библиотека');}
function cor_first_url($book){$archive=get_post_meta($book->ID,'_ayl_archive',true)?:[];if(!empty($archive['firstPart']))return home_url('/books/'.$book->post_name.'/'.$archive['firstPart'].'/');static $paths=null;if($paths===null){$paths=get_transient('cor_first_pages_v1');if($paths===false){global $wpdb;$paths=[];$rows=$wpdb->get_results("SELECT p.post_parent,m.meta_value AS path FROM $wpdb->posts p JOIN (SELECT post_parent,MIN(menu_order) first_order FROM $wpdb->posts WHERE post_type='ayl_page' AND post_status='publish' GROUP BY post_parent) firsts ON p.post_parent=firsts.post_parent AND p.menu_order=firsts.first_order JOIN $wpdb->postmeta m ON m.post_id=p.ID AND m.meta_key='_ayl_path' WHERE p.post_type='ayl_page' AND p.post_status='publish' ORDER BY p.ID",ARRAY_A);foreach($rows as $row)if(!isset($paths[$row['post_parent']]))$paths[$row['post_parent']]=$row['path'];set_transient('cor_first_pages_v1',$paths,DAY_IN_SECONDS);}}return !empty($paths[$book->ID])?home_url($paths[$book->ID]):get_permalink($book);}
add_action('save_post_ayl_page',fn()=>delete_transient('cor_first_pages_v1'));
add_action('before_delete_post',function($id){if(get_post_type($id)==='ayl_page')delete_transient('cor_first_pages_v1');});
add_action('updated_post_meta',function($mid,$id,$key){if($key==='_ayl_path')delete_transient('cor_first_pages_v1');},10,3);
foreach(['added_post_meta','deleted_post_meta'] as $hook)add_action($hook,function($mid,$id,$key){if($key==='_ayl_path')delete_transient('cor_first_pages_v1');},10,3);
function cor_drawer_open($id,$label,$icon='menu',$attrs=''){echo '<button class="pill" type="button" data-open-drawer="'.esc_attr($id).'" '.$attrs.'><span class="picker-label">'.esc_html($label).'</span>'.cor_icon($icon).'</button>';}
function cor_archive_card($book,$reading_pages=null){$a=cor_card_archive($book);if($reading_pages!==null)$a['records']=$reading_pages;ob_start(); ?>
<article class="archive-notebook-card archive-spread-card"><div class="archive-card-content"><h3><?php echo esc_html($book->post_title); ?></h3><div class="archive-variable"><p class="archive-date"><?php echo esc_html($a['date']??''); ?></p><p class="archive-description"><?php echo esc_html($a['description']??''); ?></p></div><div class="archive-tags"><span>Московский корпус</span><span><?php echo esc_html($a['sourceType']??''); ?></span><span><?php echo (int)($a['records']??0); ?> страниц чтения</span></div><div class="archive-links"><?php if(!empty($a['pdf'])): ?><a href="<?php echo esc_url($a['pdf']); ?>" target="_blank" rel="noopener">Скан-копия в музее Востока <?php echo cor_icon('arrow'); ?></a><?php endif; ?><?php if(!empty($a['archiveNumber'])): ?><a download href="<?php echo esc_url(content_url('/uploads/source-docx/'.$a['archiveNumber'].'.docx')); ?>">Скачать документ .docx <?php echo cor_icon('arrow'); ?></a><?php endif; ?><a href="<?php echo esc_url(home_url('/urusvati/')); ?>">Каталог тетрадей <?php echo cor_icon('arrow'); ?></a></div><div class="archive-editorial"><p>Вставки в тексте курсивом, в том числе взятые в круглые скобки, являются комментариями или дополнением Е. И. Рерих; некоторые из таких дополнений или пометок Е. И. Рерих в оригинале выполнены чернилами красного цвета.</p><p>Примечания и дополнения, выражающие нашу точку зрения, отмечены <em>– А.В.</em> Дополнения или вставки, с очевидностью и бесспорностью следующие из контекста, взяты в квадратные скобки, а выражающие наше мнение, взяты в наклонные скобки.</p></div><p class="archive-credit"><?php $transcription=trim((string)($a['transcription']??''));if($transcription!==''&&$transcription!=='Оцифровка — сведения в исходном документе')echo esc_html($transcription).' '; ?>Редакция: <?php echo esc_html($a['editor']??'А. В. Владимиров'); ?></p></div></article>
<?php return ob_get_clean(); }
function cor_book_card($book,$current=0){$a=cor_card_archive($book);$key=get_post_meta($book->ID,'_ayl_key',true); ?>
<div class="notebook-result-row<?php echo $current===$book->ID?' is-current':''; ?>" data-notebook-row="<?php echo $book->ID; ?>"><a href="<?php echo esc_url(cor_first_url($book)); ?>"><span class="notebook-result-number"><?php echo esc_html($book->post_title); ?><?php if($current===$book->ID): ?><small>Сейчас читаете</small><?php endif; ?></span><span class="notebook-result-title"><?php echo esc_html($a['description']??''); ?></span><span class="notebook-result-date"><?php echo esc_html($a['date']??'');$structure=cor_notebook_structure();if(!empty($structure[$key]['uncertain']))echo ' · датировка уточняется'; ?></span><span class="notebook-result-pages"><?php echo (int)($a['records']??0); ?> стр.</span></a><button type="button" data-book-info="<?php echo $book->ID; ?>" aria-label="О тетради <?php echo esc_attr($book->post_title); ?>"><?php echo '<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/></svg>'; ?></button></div>
<?php }
function cor_filter($name,$label,$options,$value){$descriptions=json_decode(file_get_contents(__DIR__.'/section-descriptions.json'),true); ?>
<div class="wp-filter <?php echo $name==='year'?'notebook-year-control':($name==='sort'?'notebook-sort-control':'notebook-section-control'); ?>"><label class="notebook-native-select"><span class="sr-only"><?php echo esc_html($label); ?></span><select form="<?php echo esc_attr($GLOBALS['cor_catalog_form']??''); ?>" name="<?php echo $name; ?>" aria-label="<?php echo esc_attr($label); ?>"><?php foreach($options as $key=>$text): ?><option value="<?php echo esc_attr($key); ?>" <?php selected((string)$value,(string)$key); ?>><?php echo esc_html(is_array($text)?$text['label']:$text); ?></option><?php endforeach; ?></select><?php echo cor_icon('down'); ?></label><button type="button" class="notebook-section-trigger <?php echo $name==='sort'?'notebook-sort-trigger':($name==='year'?'notebook-year-trigger':''); ?><?php echo $value&&$name!=='sort'?' is-selected':''; ?>" data-filter-toggle aria-expanded="false"><span class="picker-label"><?php $item=$options[$value]??$label;echo esc_html(is_array($item)?$item['label']:$item); ?></span><?php echo cor_icon('down'); ?></button><div class="notebook-section-menu" hidden><?php foreach($options as $key=>$text): ?><button type="button" data-filter-value="<?php echo esc_attr($key); ?>"><span class="notebook-section-name"><span><?php echo esc_html($key===''?($name==='year'?'Все годы':($name==='section'?'Все разделы':$label)):(is_array($text)?$text['label']:$text)); ?></span><?php if(is_array($text)): ?><b><?php echo $text['count']; ?></b><?php endif; ?></span><?php if($name==='section'&&isset($descriptions[$key]))echo '<small>'.implode('<br>',array_map('esc_html',array_filter($descriptions[$key]))).'</small>'; ?></button><?php endforeach; ?></div></div>
<?php }
function cor_catalog($current=0,$collection=0){
 $current=$current?:absint($_GET['context_book']??0);$collection=$collection?:absint($_GET['context_collection']??0);if(!$collection&&is_singular('ayl_collection'))$collection=get_queried_object_id();$selected_group=$collection?(get_post_meta($collection,'_ayl_group',true)['id']??null):null;
 $tab=($_GET['tab']??($current?'books':'collections'))==='books'?'books':'collections';$q=sanitize_text_field(wp_unslash($_GET['catalog_q']??''));$year=sanitize_text_field($_GET['year']??'');$section=sanitize_key($_GET['section']??'');$sort=($_GET['sort']??'')==='date'?'date':'number';$structure=cor_notebook_structure();
 $books=array_values(array_filter(cor_books(),fn($b)=>cor_section($b->ID)==='urusvati'));$groups=$tab==='collections'?get_posts(['post_type'=>'ayl_collection','numberposts'=>-1,'update_post_meta_cache'=>false]):[];$sections=[''=>'Раздел','conversations'=>'Беседы с Учителем','additional'=>'Дополнительные записи','urusvati'=>'Записи Урусвати','working'=>'Рабочие и дополнительные материалы'];$counts=array_fill_keys(array_keys($sections),0);
 foreach($books as $b){$info=$structure[get_post_meta($b->ID,'_ayl_key',true)]??[];if(isset($counts[$info['section']??'']))$counts[$info['section']??'']++;}
 $visible=$tab==='books'?array_filter($books,function($b)use($q,$year,$section,$structure){$i=$structure[get_post_meta($b->ID,'_ayl_key',true)]??[];$a=cor_book_archive($b);return (!$q||mb_stripos($b->post_title.' '.($a['description']??'').' '.($a['date']??''),$q)!==false)&&(!$year||($year==='uncertain'?($i['uncertain']??false):in_array((int)$year,$i['years']??[])))&&(!$section||($i['section']??'')===$section);}):[];
 usort($visible,function($a,$b)use($sort,$structure){$ka=get_post_meta($a->ID,'_ayl_key',true);$kb=get_post_meta($b->ID,'_ayl_key',true);if($sort==='date')return ($structure[$ka]['order']??[9999])<=>($structure[$kb]['order']??[9999]);return strnatcmp(preg_replace('/^Тетрадь № /u','',$a->post_title),preg_replace('/^Тетрадь № /u','',$b->post_title));});
 $topics=[];$order=json_decode(file_get_contents(__DIR__.'/collection-order.json'),true);foreach($groups as $c){$group=get_post_meta($c->ID,'_ayl_group',true);if(!$group)continue;if($q&&mb_stripos($group['name'].' '.$c->post_title,$q)===false)continue;$topics[$group['id']]['name']=$group['name'];$topics[$group['id']]['topics'][]=$c;}
 $GLOBALS['cor_catalog_form']='catalog-form-'.$current;ob_start(); ?>
<section class="notebook-catalog-browser notebook-browser" data-current-book="<?php echo $current; ?>" data-current-collection="<?php echo $collection; ?>"><div class="notebook-browser-controls"><form id="<?php echo esc_attr($GLOBALS['cor_catalog_form']); ?>" class="notebook-metadata-search" role="search" action="<?php echo esc_url(home_url('/urusvati/')); ?>"><label class="search cor-search-field"><?php echo cor_icon('search'); ?><input type="search" name="catalog_q" value="<?php echo esc_attr($q); ?>" placeholder="<?= $tab === 'books' ? 'Номер, год или тема' : 'Название или тема' ?>" aria-label="Поиск по каталогу тетрадей и подборок"></label><input type="hidden" name="tab" value="<?php echo $tab; ?>"></form><nav class="notebook-browser-tabs" aria-label="Материалы каталога"><?php foreach(['collections'=>'Подборки','books'=>'Тетради'] as $value=>$label): ?><button type="button" data-catalog-tab="<?php echo $value; ?>" aria-pressed="<?php echo $tab===$value?'true':'false'; ?>"><?php echo $label; ?></button><?php endforeach; ?></nav><div class="notebook-browser-filters"><?php if($tab==='books'): ?><div class="notebook-filter-bar"><?php $years=[''=>'Год'];for($i=1920;$i<=1955;$i++)$years[$i]=$i.' г.';$years['uncertain']='Неточная датировка';cor_filter('year','Год записей',$years,$year);$opts=[''=>'Раздел'];foreach($sections as $k=>$label)if($k)$opts[$k]=['label'=>$label,'count'=>$counts[$k]];cor_filter('section','Раздел',$opts,$section);cor_filter('sort','Порядок тетрадей',['number'=>'по номеру','date'=>'по дате'],$sort); ?></div><?php endif; ?></div><div class="notebook-browser-status"><span role="status"><?php $topic_count=array_sum(array_map(fn($g)=>count($g['topics']),$topics));echo $tab==='books'?cor_count(count($visible),'тетрадь','тетради','тетрадей'):cor_count($topic_count,'тематическая подборка','тематические подборки','тематических подборок'); ?></span></div></div><div class="notebook-browser-results">
<?php if($tab==='books'):foreach($visible as $book)cor_book_card($book,$current);if(!$visible)echo '<p class="muted">Тетради не найдены.</p>';endif;if($tab==='collections'):if(!$topics)echo '<p class="muted">Подборки не найдены.</p>';foreach($order as $gid=>$ids):if(empty($topics[$gid]))continue;$group=$topics[$gid];usort($group['topics'],fn($a,$b)=>array_search(get_post_meta($a->ID,'_ayl_key',true),$ids)<=>array_search(get_post_meta($b->ID,'_ayl_key',true),$ids)); ?><details class="collection-group" <?php if($q||(string)$gid===(string)$selected_group)echo 'open'; ?>><summary><span><?php echo esc_html($group['name']); ?></span><small><?php echo count($group['topics']); ?></small><?php echo cor_icon('down'); ?></summary><div><?php foreach($group['topics'] as $c): ?><a class="collection-topic-link" <?php if($collection===$c->ID)echo 'aria-current="page"'; ?> href="<?php echo esc_url(get_permalink($c)); ?>"><span><?php echo esc_html($c->post_title); ?></span><small><?php echo count(ayl_collection_items($c->ID,get_post_meta($c->ID,'_ayl_refs',true)?:[])); ?></small></a><?php endforeach; ?></div></details><?php endforeach;endif; ?></div></section>
<?php return ob_get_clean(); }
add_shortcode('ayl_catalog',function($attrs){$section=$attrs['section']??'urusvati';if($section==='urusvati')return cor_catalog();ob_start();$books=array_filter(cor_books(),fn($b)=>cor_section($b->ID)===$section); ?><div class="catalog <?php echo $section==='grani'?'years':''; ?>"><?php foreach($books as $book): ?><a class="book" href="<?php echo esc_url(cor_first_url($book)); ?>"><?php echo esc_html($book->post_title); ?></a><?php endforeach; ?></div><?php return ob_get_clean();});
function cor_catalog_drawer($current=0,$section='urusvati'){ $collection=is_singular('ayl_collection')?get_queried_object_id():0; ?>
<dialog id="library-catalog" class="side-drawer notebook-panel" aria-labelledby="catalog-title"><div class="notebook-panel-header drawer-stage"><h2 id="catalog-title"><?php echo esc_html(cor_section_title($section)); ?></h2><button class="notebook-panel-close" data-close-drawer aria-label="Закрыть каталог"><?php echo cor_icon('close'); ?></button></div><div class="notebook-panel-content drawer-stage reader-panel-lazy" data-panel-url="<?php echo esc_url(add_query_arg(['book'=>$current,'collection'=>$collection],rest_url('agni/v1/catalog-panel'))); ?>"><p role="status">Загрузка каталога…</p></div><a class="information-button drawer-stage" href="<?php echo esc_url(home_url('/urusvati/')); ?>">Поиск по тетрадям Урусвати <?php echo cor_icon('arrow'); ?></a></dialog>
<?php }
function cor_toc_entry_labels($number, string $title, bool $stack_long_label=true): string {
    $number = trim((string)$number);
    if ($stack_long_label && mb_strlen($number) > 3) {
        return '<span class="toc-number" aria-hidden="true"></span>'
            .'<span class="cor-toc-stacked"><span class="cor-toc-label-above">'.esc_html($number).'</span>'
            .'<span class="cor-toc-preview">'.esc_html($title).'</span></span>';
    }
    return '<span class="toc-number">'.esc_html($number).'</span><span>'.esc_html($title).'</span>';
}
function cor_toc_drawer($book_id, $pages, $defer=false) {
    $current = $GLOBALS['cor_toc_current'] ?? get_queried_object_id();
    $volume_slug = (string)get_post_field('post_name', $book_id);
    $slug = $defer ? '' : $volume_slug;
    $temple = in_array($slug,['uchenie-hrama-1','uchenie-hrama-2'],true);
    $doctrine = preg_match('~^taynaya-doktrina-[12]-[123]$~D',$slug);
    $doctrine_contents = $doctrine ? (json_decode(file_get_contents(__DIR__.'/parts/doctrine-contents.json'),true)[$slug] ?? []) : [];
    $doctrine_topic_file = __DIR__.'/parts/doctrine-subsections.json';
    $doctrine_topics = $doctrine && is_file($doctrine_topic_file)
        ? (json_decode(file_get_contents($doctrine_topic_file),true)[$slug] ?? []) : [];
    if ($temple) require_once __DIR__.'/parts/reader-presentation.php';
    $cryptograms = $slug === 'kriptogrammy-vostoka';
    $chapters_only = in_array($slug, ['filosofiya-yogi', 'filosofskie-aforizmy-mahatm'], true) || $cryptograms;
    $letter_book = $slug === 'pisma-zhivogo-usopshego';
    $textual_labels = !$defer && !$chapters_only && !$letter_book && !in_array(cor_section($book_id), ['urusvati', 'legacy'], true);
    $chapter_id = null;
    if ($chapters_only) {
        $chapter_start = null;
        foreach($pages as $page) {
            if (!preg_match('~\s*\(продолжение\)\s*$~iu', $page->post_title)) $chapter_start = $page->ID;
            if ($page->ID === $current) {
                $chapter_id = $chapter_start;
                break;
            }
        }
    }
    ?>
<dialog id="reader-contents" class="side-drawer toc section-contents<?= ($volume_slug==='filosofskie-aforizmy-mahatm' || str_starts_with((string)$volume_slug, 'uchenie-hrama-')) ? ' cor-toc-compact' : '' ?>" aria-labelledby="toc-title">
<div class="toc-heading drawer-stage"><h2 id="toc-title"><?= esc_html(get_the_title($book_id)) ?></h2><button data-close-drawer class="toc-close" aria-label="Закрыть содержание"><?= cor_icon('close') ?></button></div>
<?php if ($defer): ?>
<div class="reader-panel-lazy" data-panel-url="<?= esc_url(add_query_arg(['book'=>$book_id,'current'=>$current],rest_url('agni/v1/reader-panel'))) ?>"><p role="status">Загрузка содержания…</p></div>
<?php else: ?>
<p class="muted drawer-stage"><?= count($pages) ?> страниц чтения</p>
<form class="notebook-jump-form page-jump drawer-stage"><input placeholder="Перейти к странице…" aria-label="Перейти к странице" required><button type="submit">Перейти</button><span role="status"></span></form>
<?php if ($doctrine_contents && $doctrine_topics): ?>
<p class="cor-doctrine-topic-hint drawer-stage">Пункты без номера ведут к строке в оглавлении издания.</p>
<?php endif; ?>
<ul class="toc-items drawer-stage">
<?php if ($doctrine_contents):
    $destinations = [];
    $current_number = null;
    foreach ($pages as $page) {
        $number = (string)get_post_meta($page->ID,'_ayl_label',true);
        if ($number==='') continue;
        $destinations[$number] = get_permalink($page);
        if ($page->ID===$current) $current_number=$number;
        // Keep direct page-number navigation, including continuation pages.
        ?>
        <li hidden><a data-page-label="<?= esc_attr($number) ?>" href="<?= esc_url($destinations[$number]) ?>"><?= esc_html($number) ?></a></li>
        <?php
    }
    $active = null;
    foreach ($doctrine_contents as $i=>$entry) {
        if ($current_number!==null && (int)$entry[0]<=(int)$current_number && isset($destinations[$entry[0]])) $active=$i;
    }
    foreach ($doctrine_contents as $i=>[$number,$anchor,$title,$level]):
        if (!isset($destinations[$number])) continue;
        $url=$destinations[$number].($anchor!==''?'#'.$anchor:'');
        ?>
        <li<?= $level?' class="cor-doctrine-toc-subsection"':'' ?>><a data-doctrine-section<?php if ($active===$i) echo ' aria-current="location"'; ?> href="<?= esc_url($url) ?>"><?= cor_toc_entry_labels($number,$title) ?></a></li>
        <?php foreach ($doctrine_topics[$anchor] ?? [] as [$topic_title,$topic_page,$topic_anchor,$direct]):
            if (!isset($destinations[$topic_page])) continue;
            $href=$destinations[$topic_page].'#'.$topic_anchor;
        ?>
            <li class="cor-doctrine-topic<?= $level?' cor-doctrine-topic-deep':'' ?>"><a data-doctrine-section<?php if (!$direct) echo ' title="Пункт оглавления издания"'; ?> href="<?= esc_url($href) ?>"><?= cor_toc_entry_labels($direct?$topic_page:'',$topic_title) ?></a></li>
        <?php endforeach; ?>
    <?php endforeach; ?>
<?php else: foreach($pages as $page):
    $label = $GLOBALS['cor_toc_labels'][$page->ID] ?? get_post_meta($page->ID, '_ayl_label', true);
    $url = !empty($GLOBALS['cor_toc_paths'][$page->ID]) ? home_url($GLOBALS['cor_toc_paths'][$page->ID]) : get_permalink($page);
    $continuation = $chapters_only && preg_match('~\s*\(продолжение\)\s*$~iu', $page->post_title);
    if ($continuation): ?>
<li hidden><a data-page-label="<?= esc_attr($label) ?>" href="<?= esc_url($url) ?>"><?= esc_html($label) ?></a></li>
    <?php else:
    $number = $label;
    if ($temple) {
        $title = cor_temple_opening($page->post_content,$slug,$label)['label'] ?? $page->post_title;
    } elseif ($chapters_only || $letter_book) {
        $title = $page->post_title;
        if ($cryptograms && $number === $title) $number = '';
        if ($letter_book && preg_match('~^Письмо\s+\d+$~u',$title) && preg_match('~^\s*<p\b[^>]*>(.*?)</p>~is',$page->post_content,$first)) {
            $subtitle = trim(html_entity_decode(wp_strip_all_tags($first[1]), ENT_QUOTES | ENT_HTML5, 'UTF-8'));
            if ($subtitle !== '') {
                $title .= ' · '.$subtitle;
            }
        }
    } elseif ($doctrine) {
        $title = $page->post_title;
    } elseif ($textual_labels && trim((string)$label) !== '' &&
        !preg_match('~^\s*(?:(?:(?:стр\.|с\.|страница|разворот)\h+)?[№§]?\h*\p{Nd}|[IVXLCDM]+\s*$)~u', $label)) {
        // A named preface is already a title, not a page number and excerpt.
        $title = $label;
        $number = '';
    } else {
        $text = wp_strip_all_tags(preg_replace('/<\/(?:p|h[1-6]|div)>/i',' ',preg_replace('/<span class="[^"]*docx-note-ref[^"]*">.*?<\/span>/s','',$page->post_content)));
        $title = wp_html_excerpt($text,180,'…');
    }
    $active = $page->ID === $current ? 'page' : ($page->ID === $chapter_id ? 'location' : '');
    ?>
<li><a <?php if ($active) echo 'aria-current="'.esc_attr($active).'"'; ?> data-page-label="<?= esc_attr($label) ?>" href="<?= esc_url($url) ?>"><?= cor_toc_entry_labels($number,$title,!$cryptograms) ?></a></li>
    <?php endif;
endforeach; endif; ?>
</ul>
<?php endif; ?>
</dialog>
<?php }
function cor_journal_cover($post_id) {
 $image = get_the_post_thumbnail($post_id, 'medium_large', ['loading' => 'lazy']);
 return $image ? '<figure class="journal-visual has-editorial-cover" data-cover-palette>'.$image.'</figure>' : '';
}
function cor_journal_preview_url($post) {
  $src=get_the_post_thumbnail_url($post,'medium');
  if ($src || get_post_meta($post->ID,'_cor_cover_removed',true)) return $src ?: '';
  static $original;
  $original ??= file_get_contents(__DIR__.'/views/journal-content/index.html');
  return preg_match('~href="journal/'.preg_quote($post->post_name,'~').'/">\\s*<figure[^>]*>\\s*<img src="(assets/[^"]+)"~', $original,$m)
    ? get_theme_file_uri($m[1]) : '';
}
function cor_journal_view($html, $limit = -1) {
  // Build the preview from published records only, retaining the original designed cards.
  preg_match_all('~<article>\s*<a class="journal-card-link" href="journal/([^"]+)/">.*?</a>\s*</article>~s', $html, $matches);
  $templates = array_combine($matches[1], $matches[0]);
  $cards = '';
  foreach (get_posts(['post_type'=>'post','post_status'=>'publish','has_password'=>false,'numberposts'=>$limit,
                      'orderby'=>['date'=>'DESC','ID'=>'DESC']]) as $post) {
   $card = $templates[$post->post_name] ?? '';
   $cover = cor_journal_cover($post->ID);
   if (!$cover && !get_post_meta($post->ID,'_cor_cover_removed',true) && preg_match('~<figure\b.*?</figure>~s', $card, $m)) $cover = $m[0];
   $intro = $post->post_excerpt === '' && preg_match('~<p>.*?</p>~s', $card, $m)
     ? $m[0] : '<p>'.esc_html($post->post_excerpt ?: wp_html_excerpt(wp_strip_all_tags($post->post_content),180,'…')).'</p>';
   $cards .= '<article><a class="journal-card-link" href="'.esc_url(get_permalink($post)).'">'
     .$cover.'<h3 class="cor-editorial-heading">'.esc_html($post->post_title).'</h3>'.$intro.'</a></article>';
  }
  return preg_replace_callback('~(<div class="home-journal-grid">).*?(</div>\s*<nav class="journal-actions")~s',
    fn($m)=>$m[1].$cards.$m[2], $html, 1);
}
add_shortcode('cor_saved',function($attrs){$kind=($attrs['kind']??'')==='favorites'?'favorites':'bookmarks';return '<div class="favorites-list" data-saved-list="'.$kind.'"></div>';});

function cor_count($n,$one,$few,$many){$mod=$n%100;return $n.' '.($mod>=11&&$mod<=14?$many:($n%10===1?$one:($n%10>=2&&$n%10<=4?$few:$many)));}
function cor_search_mark($text,$query){
 $terms=ayl_search_tokens($query);$groups=array_map('ayl_search_roots',$terms);
 $parts=preg_split('/([а-яёa-z0-9_]+)/iu',$text,-1,PREG_SPLIT_DELIM_CAPTURE);
 $html='';foreach($parts as $i=>$part){
  $matched=false;
  if($i%2)foreach($terms as $j=>$term)if(ayl_search_word_score($part,$term,$groups[$j])){$matched=true;break;}
  $html.=($matched?'<mark>':'').esc_html($part).($matched?'</mark>':'');
 }
 return $html;
}

function cor_notebook_structure(){static $data;return $data??($data=json_decode(file_get_contents(__DIR__.'/notebook-structure.json'),true));}
add_action('rest_api_init',function(){register_rest_route('agni/v1','/book-info/(?P<id>\d+)',['methods'=>'GET','permission_callback'=>function($r){$post=get_post((int)$r['id']);return $post&&$post->post_type==='ayl_book'&&$post->post_status==='publish';},'callback'=>fn($r)=>['html'=>cor_archive_card(get_post((int)$r['id']))]]);});

function cor_card_archive($book){$a=cor_book_archive($book);$raw=get_post_meta($book->ID,'_ayl_archive',true)?:[];$structure=cor_notebook_structure();$info=$structure[get_post_meta($book->ID,'_ayl_key',true)]??null;if($info){$a['records']=$info['pages'];if(($raw['date']??'')===$info['date'])$a['date']=$info['displayDate'];}return $a;}

// Page navigation reads two neighbouring IDs, not the entire book and its footnotes.
function cor_reader_neighbors($page){
 global $wpdb;$result=[];
 foreach([['<','DESC'],['>','ASC']] as [$op,$order]){
  $id=$wpdb->get_var($wpdb->prepare("SELECT ID FROM $wpdb->posts WHERE post_type='ayl_page' AND post_status='publish' AND post_parent=%d AND (menu_order $op %d OR (menu_order=%d AND ID $op %d)) ORDER BY menu_order $order,ID $order LIMIT 1",$page->post_parent,$page->menu_order,$page->menu_order,$page->ID));$result[]=$id?get_post($id):null;
 }return array_values(array_filter([$result[0],$page,$result[1]]));
}
add_action('rest_api_init',function(){
 register_rest_route('agni/v1','/reader-panel',['methods'=>'GET','permission_callback'=>function($r){$book=get_post((int)$r['book']);return $book&&$book->post_type==='ayl_book'&&$book->post_status==='publish';},'callback'=>function($r){$book=(int)$r['book'];$GLOBALS['cor_toc_current']=(int)$r['current'];global $wpdb;$GLOBALS['cor_toc_labels']=[];$GLOBALS['cor_toc_paths']=[];foreach($wpdb->get_results($wpdb->prepare("SELECT m.post_id,m.meta_key,m.meta_value FROM $wpdb->postmeta m JOIN $wpdb->posts p ON p.ID=m.post_id WHERE p.post_parent=%d AND p.post_type='ayl_page' AND m.meta_key IN ('_ayl_label','_ayl_path')",$book),ARRAY_A) as $meta){$group=$meta['meta_key']==='_ayl_label'?'cor_toc_labels':'cor_toc_paths';$GLOBALS[$group][$meta['post_id']]=$meta['meta_value'];}$pages=get_posts(['post_type'=>'ayl_page','post_parent'=>$book,'post_status'=>'publish','numberposts'=>-1,'orderby'=>'menu_order','order'=>'ASC','update_post_meta_cache'=>false,'update_post_term_cache'=>false]);ob_start();cor_toc_drawer($book,$pages);return ['html'=>ob_get_clean()];}]);
 register_rest_route('agni/v1','/catalog-panel',['methods'=>'GET','permission_callback'=>'__return_true','callback'=>function($r){return ['html'=>cor_catalog(absint($r['book']),absint($r['collection']))];}]);
});

// One numeric pager for searches and sequential reference sections, matching the reader.
function cor_number_paging(int $page,int $pages,callable $url,string $label,string $class=''): void {
    if($pages<2)return;
    $page=max(1,min($pages,$page));
    ?>
    <nav class="paging cor-number-paging <?php echo esc_attr($class); ?>" aria-label="<?php echo esc_attr($label); ?>">
        <?php if($page>1): ?><a rel="prev" aria-label="<?php echo esc_attr('Предыдущая страница, '.($page-1)); ?>" href="<?php echo esc_url($url($page-1)); ?>"><?php echo $page-1; ?></a><?php endif; ?>
        <span aria-current="page" aria-label="<?php echo esc_attr('Страница '.$page.' из '.$pages); ?>"><?php echo $page; ?></span>
        <?php if($page<$pages): ?><a rel="next" aria-label="<?php echo esc_attr('Следующая страница, '.($page+1)); ?>" href="<?php echo esc_url($url($page+1)); ?>"><?php echo $page+1; ?></a><?php endif; ?>
    </nav>
    <?php
}
