<?php
require_once __DIR__.'/reader-presentation.php';
$post=get_queried_object();$kind=$post->post_type;$world_page=0;$book_id=$kind==='ayl_book'?$post->ID:($kind==='ayl_page'?$post->post_parent:0);$section=$book_id?cor_section($book_id):'urusvati';
$volume_slug=$book_id ? get_post_field('post_name',$book_id) : '';
$series_title='Учение Храма';
$volumes=['uchenie-hrama-1'=>'Часть I','uchenie-hrama-2'=>'Часть II'];
foreach(cor_arrivals() as $entry){
    if(isset($entry['parts'][$volume_slug])){
        $series_title=$entry['title'];
        $volumes=$entry['parts'];
        break;
    }
}
if (preg_match('/^listy-dnevnika-nkr-[123]$/D', $volume_slug)) {
    $series_title = 'Листы дневника';
    $volumes = [];
    foreach ([1 => 'Том I', 2 => 'Том II', 3 => 'Том III'] as $index => $label) {
        if (cor_roerich_diary_book($index)) $volumes['listy-dnevnika-nkr-' . $index] = $label;
    }
}
$in_series=isset($volumes[$volume_slug]) && count($volumes)>1;
$is_notebook=in_array($section,['urusvati','legacy'],true);$pages=$book_id?($kind==='ayl_book'?ayl_pages($book_id):cor_reader_neighbors($post)):[];$refs=$kind==='ayl_collection'?(get_post_meta($post->ID,'_ayl_refs',true)?:[]):[];$items=$kind==='ayl_collection'?ayl_collection_items($post->ID,$refs):[];$item=max(1,min(count($items),absint($_GET['item']??$_GET['page']??1)));if(!empty($_GET['collection-post']))foreach($items as $i=>$candidate)if($candidate['id']===(string)$_GET['collection-post'])$item=$i+1;
$cor_241_view=null;$note_ranges=[];
if($kind==='ayl_page'&&$is_notebook){
    $note_ranges=ayl_source_ranges($post->ID);
    if(get_post_meta($post->ID,'_ayl_key',true)==='262:intro-1'){
        require_once __DIR__.'/notebook-241.php';
        $cor_241_view=cor_241_reader($post,$note_ranges);
    }
}
$reader_html=$cor_241_view['html']??$post->post_content;
$reader_additional_notes=[];
$reader_label=$cor_241_view['label']??$post->post_title;
if($kind==='ayl_page'&&!$is_notebook){
    $first_page=(string)get_post_meta($post->ID,'_ayl_label',true)==='1';
    $reader_html=cor_reader_edition_markup($reader_html,$volume_slug,$first_page);
    $old_label=$reader_label;
    $opening=cor_reader_page_opening($reader_label,$reader_html,get_post_meta($post->ID,'_ayl_label',true),$volume_slug);
    $reader_label=$opening['label'];
    $reader_html=$opening['html'];
    $reader_heading_anchor=$opening['anchor'];
    $reader_heading_copy=$opening['copy'];
    $reader_heading_html=$opening['label_html'];
    $reader_heading_kind=cor_reader_heading_kind($reader_label);
    if ($volume_slug==='filosofskie-aforizmy-mahatm' && $reader_label!=='Словарь') {
        require_once __DIR__.'/serov-glossary.php';
        [$reader_html, $reader_additional_notes] = cor_serov_glossary_notes($reader_html);
    }
    if($reader_label!=='' && $reader_label!==$old_label){
        add_filter('document_title_parts',static function($parts)use($reader_label){$parts['title']=$reader_label;return $parts;});
    }
    if(is_file(__DIR__.'/new-book-typography.php')){
        require_once __DIR__.'/new-book-typography.php';
        if ($volume_slug==='spravochnik-agni-yogi') {
            require_once __DIR__.'/spravochnik-navigation.php';
            $reader_html=cor_sprav_link_paragraphs($reader_html,(int)get_post_meta($post->ID,'_ayl_label',true));
        }
        $reader_html=cor_new_book_typography($reader_html,$volume_slug);
        if ($volume_slug === 'spravochnik-agni-yogi') {
            require_once __DIR__.'/spravochnik-layout.php';
            $reader_html=cor_spravochnik_layout($reader_html,(int)get_post_meta($post->ID,'_ayl_label',true));
        }
    }
}
if($kind==='ayl_page' && $book_id){
    add_filter('body_class',static function($classes){$classes[]='reader-sticky-controls-eligible';return $classes;});
}
$symphony_preview=[];
$spravochnik_preview=[];
$symphony_enabled_for_book=$kind==='ayl_page' && $section==='agni-yoga';
$symphony_trial_heading=$post->post_name==='agni-yoga-144';
if($symphony_enabled_for_book){
    require_once __DIR__.'/symphony-preview.php';
    $symphony_preview=cor_symphony_glossary($post,$volume_slug);
    $spravochnik_preview=cor_spravochnik_glossary($post,$volume_slug);
    if(is_file(get_theme_file_path('symphony-preview.js'))) {
        wp_enqueue_script('cor-symphony-preview',get_theme_file_uri('symphony-preview.js'),['cor-ardens','ayl-notes'],filemtime(get_theme_file_path('symphony-preview.js')),true);
    }
}
$sprav_reader=$volume_slug==='spravochnik-agni-yogi' && $kind==='ayl_page';
$sprav_mode='original'; $sprav_page=0; $sprav_entry_id=0; $sprav_entry_html='';
if($sprav_reader){
    require_once __DIR__.'/spravochnik-navigation.php';
    $sprav_page=(int)get_post_meta($post->ID,'_ayl_label',true);
    $sprav_entry_id=isset($_GET['entry'])&&is_string($_GET['entry'])&&ctype_digit($_GET['entry'])?(int)$_GET['entry']:0;
    $sprav_entry_html=$sprav_entry_id?cor_sprav_extract_entry($reader_html,$sprav_entry_id):'';
    if($sprav_entry_html) $sprav_mode='entry';
    elseif(in_array($sprav_page,[2,348,349,354],true) || ($sprav_page===1 && ($_GET['read']??'')==='1')) $sprav_mode='about-document';
    elseif(isset($_GET['read']) && $_GET['read']==='1') $sprav_mode='original';
    elseif($sprav_page===1 && ($_GET['section']??'')==='about') $sprav_mode='about';
    elseif($sprav_page===1 || ($_GET['dictionary']??'')==='1') $sprav_mode='dictionary';
    elseif($sprav_page>=315 && $sprav_page<=334) $sprav_mode='indices';
    elseif($sprav_page>=335 && $sprav_page<=347) $sprav_mode='classifier';
    elseif($sprav_page>=350 && $sprav_page<=353) $sprav_mode='tables';
    $GLOBALS['cor_sprav_mode']=$sprav_mode;
    $sprav_title=['dictionary'=>'Справочник Агни Йоги','about'=>'Об издании','indices'=>'Указатели','classifier'=>'Классификатор','tables'=>'Справочные таблицы'][$sprav_mode]??'';
    if($sprav_mode==='entry' && preg_match('~<h3[^>]*>(.*?)</h3>~s',$sprav_entry_html,$m)){
        $sprav_title=trim(explode(';',html_entity_decode(wp_strip_all_tags($m[1]),ENT_QUOTES|ENT_HTML5,'UTF-8'))[0]);
    }
    if($sprav_mode==='classifier' && $sprav_page===335 && isset($_GET['topic']) && is_string($_GET['topic'])){
        require_once __DIR__.'/spravochnik-classifier.php';
        $topic_meta=cor_sprav_classifier_data(sanitize_text_field(wp_unslash($_GET['topic'])));
        if(!empty($topic_meta['title']))$sprav_title=$topic_meta['title'];
    }
    if($sprav_title) add_filter('document_title_parts',static function($parts)use($sprav_title){$parts['title']=$sprav_title;return $parts;},99);
    wp_enqueue_style('cor-sprav-navigation',get_theme_file_uri('spravochnik-navigation.css'),['cor-reader-ui'],filemtime(get_theme_file_path('spravochnik-navigation.css')));
    wp_enqueue_script('cor-sprav-navigation',get_theme_file_uri('spravochnik-navigation.js'),['ayl-notes'],filemtime(get_theme_file_path('spravochnik-navigation.js')),true);
}
if ($kind === 'ayl_page' && $book_id && $sprav_mode !== 'dictionary') {
    $reader_book_title = get_the_title($book_id);
    add_filter('document_title_parts', static function ($parts) use ($reader_book_title) {
        $page_title = $parts['title'] ?? '';
        if ($page_title && $reader_book_title && !str_contains($page_title, $reader_book_title)) {
            $parts['title'] = $reader_book_title . ' · ' . $page_title;
        }
        return $parts;
    }, 100);
}
get_header();
?>
<main id="app" data-reader-title="<?php echo esc_attr($book_id ? get_the_title($book_id) : $post->post_title); ?>" data-current-page="<?php echo $post->ID; ?>" data-current-item="<?php echo $kind==='ayl_collection'?$item:0; ?>" data-current-book="<?php echo $book_id; ?>" data-reader-kind="<?php echo esc_attr($section); ?>" class="reader<?php if($volume_slug==='spravochnik-agni-yogi') echo ' cor-spravochnik-reader sprav-mode-'.esc_attr($sprav_mode); if($symphony_enabled_for_book) echo ' cor-symphony-reader'; if($symphony_trial_heading) echo ' cor-symphony-trial'; ?> <?php echo $kind==='ayl_collection'?'collection-reader':($is_notebook?'archive-reader-327':''); ?>"><?php if($symphony_enabled_for_book): ?><script type="application/json" id="cor-symphony-data"><?php echo wp_json_encode(['entries'=>$symphony_preview,'referenceEntries'=>$spravochnik_preview,'refined'=>true],JSON_HEX_TAG|JSON_HEX_AMP|JSON_HEX_APOS|JSON_HEX_QUOT|JSON_UNESCAPED_UNICODE); ?></script><?php endif; ?><div class="book-heading"><h1><a href="<?php echo esc_url($in_series ? home_url('/books/'.array_key_first($volumes).'/1/') : ($section==='shelf' && $book_id ? cor_first_url(get_post($book_id)) : (in_array($section,['nikolai','yuri','svetoslav','contemporaries'],true) ? cor_book_catalog_url(['catalog_section'=>$section]) : home_url('/'.($section==='legacy'?'urusvati':$section).'/')))); ?>"><?php echo esc_html($in_series?$series_title:($section==='shelf'?get_the_title($book_id):cor_section_title($section))); ?></a></h1></div>
<?php if($sprav_reader){
    $active_tab=$sprav_mode==='entry'?'dictionary':$sprav_mode;
    if($sprav_mode==='original')$active_tab=$sprav_page>=3&&$sprav_page<=314?'dictionary':($sprav_page>=315&&$sprav_page<=334?'indices':($sprav_page>=335&&$sprav_page<=347?'classifier':'about'));
    cor_sprav_tabs($active_tab);
} ?>
<?php if($sprav_mode==='dictionary'): cor_sprav_directory();
elseif($sprav_mode==='about'): cor_sprav_about($reader_html,$pages);
elseif($sprav_mode==='about-document'): cor_sprav_about_document($reader_html,$sprav_page);
elseif($sprav_mode==='entry'): cor_sprav_single_entry($sprav_entry_html,$sprav_page,$sprav_entry_id);
elseif($sprav_mode==='classifier' && $sprav_page===335 && ($_GET['source']??'')!=='1'): require_once __DIR__.'/spravochnik-classifier.php'; cor_sprav_classifier();
elseif(in_array($sprav_mode,['indices','classifier','tables'],true)): cor_sprav_section_view($sprav_mode,$reader_html,$sprav_page);
else: ?>
<div class="reader-controls <?php echo $is_notebook?'notebook-reader-controls':''; ?>"><div class="tools"><?php if($in_series || $section!=='shelf'): ?><div class="book-picker"><?php if($is_notebook||$kind==='ayl_collection')cor_drawer_open('library-catalog',$kind==='ayl_collection'?$post->post_title:get_the_title($book_id),'menu','id="book-trigger"');else{ ?><button class="pill" id="book-trigger" aria-haspopup="listbox" aria-expanded="false"><span class="picker-label"><?php echo esc_html($in_series?$volumes[$volume_slug]:get_the_title($book_id)); ?></span><?php echo cor_icon('down'); ?></button><div id="book-options" role="listbox" aria-label="<?= $in_series?'Выбрать часть':'Выбрать книгу' ?>" hidden>
<?php if($in_series): foreach($volumes as $slug=>$part): ?>
<a role="option" aria-selected="<?= $slug===$volume_slug?'true':'false' ?>" class="book-options-link" href="<?= esc_url(home_url('/books/'.$slug.'/1/')) ?>"><?= esc_html($part) ?></a>
<?php endforeach; else: foreach(cor_reader_section_books($section) as $candidate): ?><a role="option" aria-selected="<?php echo $candidate->ID===$book_id?'true':'false'; ?>" class="book-options-link" href="<?php echo esc_url(cor_first_url($candidate)); ?>"><?php echo esc_html($candidate->post_title); ?></a><?php endforeach; endif; ?></div><?php } ?></div><?php endif; ?><?php if($book_id||$kind==='ayl_collection')cor_drawer_open('reader-contents','Содержание','menu','id="toc-button"'); ?><?php if($sprav_reader): ?><a class="pill sprav-directory-link" href="<?php echo esc_url(cor_sprav_directory_url()); ?>">Словарь А–Я</a><?php endif; ?><button id="reader-search-toggle" aria-label="Открыть поиск" type="button"><?php echo cor_icon('search'); ?></button><?php if($symphony_enabled_for_book): ?><div class="cor-dictionary-control" data-dictionary-picker><button type="button" class="site-picker-trigger cor-dictionary-trigger" data-dictionary-trigger aria-expanded="false" aria-controls="cor-dictionary-menu"><span class="picker-label">Словари: выкл.</span><?php echo cor_icon('down'); ?></button><div id="cor-dictionary-menu" class="site-picker-options cor-dictionary-menu" role="group" aria-label="Словари Агни Йоги" hidden>
<label class="cor-dictionary-option"><span class="cor-dictionary-swatch" data-source="symphony" aria-hidden="true"></span><span class="cor-dictionary-option-label">С. Ключникова</span><input type="checkbox" role="switch" data-dictionary-source="symphony" aria-label="С. Ключникова"><span class="cor-dictionary-switch" aria-hidden="true"></span></label>
<label class="cor-dictionary-option"><span class="cor-dictionary-swatch" data-source="reference" aria-hidden="true"></span><span class="cor-dictionary-option-label">А. Рыженко</span><input type="checkbox" role="switch" data-dictionary-source="reference" aria-label="А. Рыженко"><span class="cor-dictionary-switch" aria-hidden="true"></span></label>
<?php $dictionary_guide = get_page_by_path('slovari-agni-yogi', OBJECT, 'page'); ?>
<?php if ($dictionary_guide && $dictionary_guide->post_status === 'publish'): ?>
<a class="cor-dictionary-guide" href="<?= esc_url(get_permalink($dictionary_guide)) ?>">О словарях</a>
<?php endif; ?>
</div></div><span class="sr-only" id="cor-symphony-status" role="status"></span><?php endif; ?></div><form class="reader-search-form" action="<?php echo esc_url(home_url('/search/')); ?>" role="search" inert><label class="search cor-search-field cor-search-field--compact"><?php echo cor_icon('search'); ?><input name="q" type="search" placeholder="<?php echo $kind==='ayl_collection'?'Поиск по подборке':($is_notebook?'Поиск по Тетради':'Поиск по книге'); ?>" aria-label="Поиск по текстам"></label><input type="hidden" name="<?php echo $kind==='ayl_collection'?'collection_id':'book_id'; ?>" value="<?php echo $kind==='ayl_collection'?$post->ID:$book_id; ?>"><button type="button" id="reader-search-close" aria-label="Закрыть поиск"><?php echo cor_icon('close'); ?></button></form><div id="reader-search-results" hidden></div></div>
<?php if($book_id&&$is_notebook): ?><details class="archive-reader-info archive-reader-info-327"><summary><span class="archive-info-toggle" aria-hidden="true"><span class="archive-info-dots"><i></i><i></i><i></i></span><svg class="archive-info-cross" viewBox="0 0 24 24"><path d="m5 5 14 14M5 19 19 5"/></svg></span><span>О тетради</span></summary><?php echo cor_archive_card(get_post($book_id),$cor_241_view?count($cor_241_view['entries']):null); ?></details><?php endif; ?>
<?php if ($book_id && $volume_slug !== 'filosofskie-aforizmy-mahatm' && ($kind === 'ayl_book' || ($kind === 'ayl_page' && get_permalink($post) === cor_first_url(get_post($book_id)) && (!$cor_241_view || $cor_241_view['page'] === 1)))) :
    $cover = get_the_post_thumbnail($book_id, 'medium_large', ['loading' => 'lazy']);
    if ($cover) echo '<figure class="cor-book-cover">'.$cover.'</figure>';
endif; ?>
<?php if($kind==='ayl_book'): ?><ul class="toc-items"><?php foreach($pages as $page): ?><li><a href="<?php echo esc_url(get_permalink($page)); ?>"><?= cor_toc_entry_labels(get_post_meta($page->ID,'_ayl_label',true),wp_html_excerpt(wp_strip_all_tags($page->post_content),180,'…')) ?></a></li><?php endforeach; ?></ul>
<?php else: if($kind==='ayl_collection'): ?><p class="collection-result-count"><?php echo count($items); ?> материалов</p><?php endif; ?>
<article id="content" <?php if($kind==='ayl_collection')echo 'class="collection-post"'; ?>><div class="paragraph-meta<?php echo $reader_label===''&&$kind==='ayl_page'?' paragraph-meta-actions-only':''; ?>"><?php if($reader_label!==''||$kind!=='ayl_page'): ?><h2 class="paragraph-meta-label<?php echo ($reader_heading_kind??'')==='opening'?' cor-opening-heading':''; ?>"<?php if(!empty($reader_heading_anchor)): ?> id="<?php echo esc_attr($reader_heading_anchor); ?>"<?php endif; ?><?php if(!empty($reader_heading_copy)): ?> data-copy-opening="<?php echo esc_attr($reader_heading_copy); ?>"<?php endif; ?>><?php echo $kind==='ayl_collection'?'Материал '.esc_html($items[$item-1]['id']??$item):(!empty($reader_heading_html)?wp_kses($reader_heading_html,['sup'=>[],'sub'=>[],'span'=>['id'=>true,'class'=>true]]):esc_html($reader_label)); ?></h2><?php endif; ?><div class="actions"><button type="button" data-copy-text aria-label="Копировать текст"><?php echo cor_icon('copy'); ?></button><button type="button" data-copy-link aria-label="Копировать ссылку"><?php echo cor_icon('link'); ?></button><button type="button" data-favorite aria-label="Избранное"><?php echo '<svg viewBox="0 0 24 24"><path d="m12 2 3 6.5 7 .8-5.2 5 1.4 7L12 18l-6.2 3.3 1.4-7L2 9.3l7-.8Z"/></svg>'; ?></button><button type="button" data-bookmark aria-label="Закладка на этом устройстве"><?php echo cor_icon('bookmark'); ?></button></div></div>
<?php if($kind==='ayl_page'): ?>
<?php if ($is_notebook && trim($reader_html) === ''):
    $continuations = json_decode(file_get_contents(get_theme_file_path('notebook-continuations.json')), true);
    $source_path = trim(get_post_meta($post->ID, '_ayl_path', true), '/');
    $continuation = $continuations[$source_path] ?? null;
?>
<p class="notebook-transcription-status">
    Текст этой страницы пока недоступен.
    <?php if ($continuation): ?>
        <a href="<?= esc_url(home_url('/' . $continuation . '/')) ?>">Перейти к следующей записи с текстом</a>
    <?php endif; ?>
</p>
<?php endif; ?>
<?php if($world_page=(int)get_query_var('ayl_world_page')):for($n=($world_page-1)*5;$n<min(415,$world_page*5);$n++):$world=get_post(ayl_find('ayl_page','legacy:world-'.$n));if(!$world)continue; ?><h2><?php echo esc_html($world->post_title); ?></h2><div class="ayl-copy text rich-text reading-copy" data-verbatim><?php echo ayl_render_notes(wp_kses_post($world->post_content),$world->ID,'world-'.$n); ?></div><?php endfor;else: ?><div class="ayl-copy text rich-text editorial-text reading-copy" data-verbatim data-source-ranges="<?php echo esc_attr(wp_json_encode($cor_241_view['ranges']??$note_ranges)); ?>"><?php echo ayl_render_notes(wp_kses_post($reader_html),$post->ID,'page-'.$post->ID,$reader_additional_notes); ?></div><?php endif; ?>
<?php else: get_template_part('parts/collection-material',null,['material'=>$items[$item-1]??null,'refs'=>$refs]); endif; ?></article>
<?php if($cor_241_view): $p241=$cor_241_view['page']; ?>
<div class="paging">
<?php if($p241>1): ?><a id="prev" aria-label="Предыдущая страница" href="<?php echo esc_url($cor_241_view['url']($p241-1)); ?>"><?php echo esc_html($p241-1); ?></a><?php endif; ?>
<button id="page-toc" type="button" data-open-drawer="reader-contents"><?php echo esc_html($p241?:'Источник'); ?></button>
<?php if($p241<124): ?><a id="next" aria-label="Следующая страница" href="<?php echo esc_url($cor_241_view['url']($p241+1)); ?>"><?php echo esc_html($p241+1); ?></a><?php endif; ?>
</div>
<?php else: ?>
<div class="paging"><?php if($kind==='ayl_page'){$pos=array_search($post->ID,array_column($pages,'ID'),true);$prev=$pages[$pos-1]??null;$next=$pages[$pos+1]??null;$label=get_post_meta($post->ID,'_ayl_label',true);if($world_page){$prev=$world_page>1?$world_page-1:null;$next=$world_page<83?$world_page+1:null;$label=$world_page;}}else{$prev=$item>1?$item-1:null;$next=$item<count($items)?$item+1:null;$label=$item;}
$temple_part=$in_series?$volume_slug:'';
if(!$prev && $temple_part==='uchenie-hrama-2'): ?><a id="prev" aria-label="Последняя страница первой части" href="<?= esc_url(home_url('/books/uchenie-hrama-1/131/')) ?>">I</a><?php endif;
if($prev): ?><a id="prev" aria-label="Предыдущая страница" href="<?php echo esc_url(is_object($prev)?($sprav_reader?add_query_arg('read',1,get_permalink($prev)):get_permalink($prev)):($world_page?home_url('/worlds/international-politics/page/'.$prev.'/'):add_query_arg('item',$prev,get_permalink($post)))); ?>"><?php echo esc_html(is_object($prev)?get_post_meta($prev->ID,'_ayl_label',true):$prev); ?></a><?php endif; ?><button id="page-toc" type="button" data-open-drawer="reader-contents"><?php echo esc_html($label); ?></button><?php if(!$next && $temple_part==='uchenie-hrama-1'): ?><a id="next" aria-label="Перейти ко второй части" href="<?= esc_url(home_url('/books/uchenie-hrama-2/1/')) ?>">II</a><?php endif; if($next): ?><a id="next" aria-label="Следующая страница" href="<?php echo esc_url(is_object($next)?($sprav_reader?add_query_arg('read',1,get_permalink($next)):get_permalink($next)):($world_page?home_url('/worlds/international-politics/page/'.$next.'/'):add_query_arg('item',$next,get_permalink($post)))); ?>"><?php echo esc_html(is_object($next)?get_post_meta($next->ID,'_ayl_label',true):$next); ?></a><?php endif; ?></div>
<?php endif;endif;if($world_page): ?><div class="figma-pages"><?php get_template_part('parts/journal-actions'); ?></div><?php endif; ?><?php endif; if($sprav_reader)cor_sprav_dialog((int)get_post_meta($post->ID,'_ayl_label',true)); ?></main><?php if($is_notebook||$kind==='ayl_collection')cor_catalog_drawer($book_id,$section);if($kind==='ayl_collection')get_template_part('parts/collection-contents',null,compact('post','items','item','refs'));elseif($cor_241_view)cor_241_drawer($book_id,$cor_241_view);elseif($book_id && (!$sprav_reader || $sprav_mode==='original'))cor_toc_drawer($book_id,[],true); ?><div id="status" role="status" data-action-status></div><?php get_footer(); ?>
