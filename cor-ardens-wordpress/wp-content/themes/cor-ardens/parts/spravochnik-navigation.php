<?php
defined('ABSPATH') || exit;
function cor_sprav_navigation_data(int $page): array {
    $file=__DIR__.'/spravochnik-glossary/navigation/'.$page.'.json';
    return is_readable($file)?(json_decode(file_get_contents($file),true)?:[]):[];
}
/** Restore headings missed by the first electronic-edition parser without
 * touching the database or replacing any existing entry/paragraph ID. */
function cor_sprav_recover_headings(string $html,int $page): string {
    if($page<3||$page>314)return $html;
    static $all=null;
    if($all===null){
        $file=__DIR__.'/spravochnik-glossary/navigation/recovered-headings.json';
        $all=is_readable($file)?(json_decode(file_get_contents($file),true)?:[]):[];
    }
    $rows=$all[$page]??[];
    if(!$rows)return $html;
    return preg_replace_callback('~<p id="([^"]+)">(.*?)</p>~s',static function($m)use($rows){
        $row=$rows[$m[1]]??null;
        if(!$row||html_entity_decode($m[2],ENT_QUOTES|ENT_HTML5,'UTF-8')!==$row['line'])return $m[0];
        if(!preg_match('~^(.*?[\s\x{00a0}\x{202f}][–—])(?:[\s\x{00a0}\x{202f}]+|$)(.*)$~us',$m[2],$parts))return $m[0];
        $head='<h3 id="sprav-entry-'.(int)$row['id'].'">'.$parts[1];
        if($parts[2]==='')return '<h3 id="sprav-entry-'.(int)$row['id'].'"><span id="'.esc_attr($m[1]).'"></span>'.$parts[1].'</h3>';
        return $head.'</h3><p id="'.esc_attr($m[1]).'">'.$parts[2].'</p>';
    },$html)??$html;
}
function cor_sprav_link_paragraphs(string $html, int $page): string {
    $html=cor_sprav_recover_headings($html,$page);
    $data=cor_sprav_navigation_data($page)['paragraphs']??[];
    if (!$data) return $html;
    return preg_replace_callback('~(<p id="([^"]+)">)(.*?)(</p>)~s',static function($m)use($data){
        $item=$data[$m[2]]??null;
        // Never rewrite a paragraph if the stored source changed since compilation.
        if (!$item || html_entity_decode($m[3],ENT_QUOTES|ENT_HTML5,'UTF-8')!==$item['text']) return $m[0];
        $linked=preg_replace('~href="/books/spravochnik-agni-yogi/(\d+)/#sprav-entry-(\d+)"~','href="/books/spravochnik-agni-yogi/$1/?entry=$2"',$item['html'])??$item['html'];
        return $m[1].$linked.$m[4];
    },$html)??$html;
}
function cor_sprav_page_url(int $page, array $args=[]): string {
    $url=home_url('/books/spravochnik-agni-yogi/'.$page.'/');
    return $args?add_query_arg($args,$url):$url;
}
function cor_sprav_directory_url(): string {return cor_sprav_page_url(1);}
function cor_sprav_tabs(string $active): void {
    if(in_array($active,['tables','about-document'],true))$active='about';
    $tabs=['dictionary'=>['Словарь',cor_sprav_directory_url()],'indices'=>['Указатели',cor_sprav_page_url(315)],'classifier'=>['Классификатор',cor_sprav_page_url(335)],'about'=>['Об издании',cor_sprav_page_url(1,['section'=>'about'])]];
    echo '<nav class="sprav-tabs" aria-label="Разделы справочника">';
    foreach($tabs as $key=>[$label,$url])echo '<a'.($key===$active?' aria-current="page"':'').' href="'.esc_url($url).'">'.esc_html($label).'</a>';
    echo '</nav>';
}
function cor_sprav_directory(): void { ?>
    <section class="sprav-directory" aria-label="Поиск по справочнику">
      <h2 class="sprav-section-title">Словарь</h2>
      <p class="sprav-directory-intro">Толковый словарь Агни Йоги · А. И. Рыженко, Н. Г. Толмачев</p>
      <form class="sprav-search" role="search"><label for="sprav-query" class="sr-only">Поиск понятия</label><?php echo cor_icon('search'); ?><input type="search" id="sprav-query" placeholder="Найти понятие или синоним" autocomplete="off"><button type="button" id="sprav-clear" hidden>Очистить</button></form>
      <nav class="sprav-alphabet" aria-label="Алфавит"></nav>
      <div class="sprav-results-header"><p id="sprav-count" role="status">Загрузка словаря…</p></div>
      <div id="sprav-results" aria-label="Статьи словаря"></div>
      <button type="button" id="sprav-more" class="sprav-load-more" hidden>Загрузить ещё</button>
      <noscript><p>Для поиска по понятиям включите JavaScript. <a href="<?php echo esc_url(cor_sprav_page_url(4,['read'=>1])); ?>">Читать оригинальное издание.</a></p></noscript>
    </section>
    <?php
}
function cor_sprav_about(string $html,array $neighbors): void {
    // Reuse the same editorial pipeline for the continuation of the preface.
    foreach($neighbors as $next){
        if((int)get_post_meta($next->ID,'_ayl_label',true)!==2)continue;
        $second=cor_reader_edition_markup($next->post_content,'spravochnik-agni-yogi',false);
        $opening=cor_reader_page_opening($next->post_title,$second,2,'spravochnik-agni-yogi');
        $second=cor_sprav_link_paragraphs($opening['html'],2);
        $second=cor_new_book_typography($second,'spravochnik-agni-yogi');
        $html.=cor_spravochnik_layout($second,2);
        break;
    }
    $items=[[348,'Правила формирования словарных статей','Приложение 1: принципы отбора терминов и составления статей.'],[350,'Таблицы соответствия нумерации','Приложение 2: семь таблиц для сверки фрагментов и страниц в разных изданиях.']];
    ?>
    <section class="sprav-about">
      <h2 class="sprav-section-title">Об издании</h2>
      <article id="content" class="sprav-research-content"><div class="ayl-copy text rich-text editorial-text reading-copy" data-verbatim><?php echo wp_kses_post($html); ?></div></article>
      <h2 class="sprav-section-title sprav-appendices-title">Приложения</h2>
      <div class="sprav-about-list">
      <?php foreach($items as $item): [$page,$title,$description]=$item; $url=cor_sprav_page_url($page,$page===350?[]:['read'=>1]).(isset($item[3])?'#'.$item[3]:''); ?>
      <a href="<?php echo esc_url($url); ?>"><strong><?php echo esc_html($title); ?></strong><span><?php echo esc_html($description); ?></span></a>
      <?php endforeach; ?>
      </div>
    </section>
    <?php
}
function cor_sprav_about_document(string $html,int $page): void {
    $range=$page<=2?[1,2]:($page<=349?[348,349]:[354,354]);
    [$first,$last]=$range;
    ?>
    <section class="sprav-research-section sprav-about-document">
      <?php if($page===2): ?><h2 class="sprav-section-title">Предисловие (продолжение)</h2><?php elseif($page===349): ?><h2 class="sprav-section-title">Правила составления словарных статей (продолжение)</h2><?php endif; ?>
      <article id="content" class="sprav-research-content"><div class="ayl-copy text rich-text editorial-text reading-copy" data-verbatim><?php echo wp_kses_post($html); ?></div></article>
      <?php if($last>$first)cor_number_paging($page-$first+1,$last-$first+1,fn($n)=>cor_sprav_page_url($first+$n-1,['read'=>1]),'Страницы приложения','sprav-section-paging'); ?>
    </section>
    <?php
}
function cor_sprav_extract_entry(string $html,int $id): string {
    if ($id<1) return '';
    if(!preg_match('~<section class="sprav-entry">\s*<h3 id="sprav-entry-'.$id.'">.*?</section>~s',$html,$m))return '';
    // On isolated articles the print semicolon/dash become visual spacing, not a heading suffix.
    $entry=preg_replace('~(<span class="sprav-headword">.*?)\s*;</span>~s','$1</span>',$m[0],1)??$m[0];
    return preg_replace('~(<span class="sprav-aliases">.*?)\s*[–—]\s*</span>~us','$1</span>',$entry,1)??$entry;
}
function cor_sprav_single_entry(string $html, int $page, int $id): void { ?>
    <div class="sprav-entry-toolbar"><a class="sprav-back-to-directory" href="<?php echo esc_url(cor_sprav_directory_url()); ?>">← К словарю</a>
      <div class="actions sprav-entry-actions" aria-label="Действия со статьёй">
        <button type="button" data-copy-text aria-label="Копировать текст" title="Копировать текст"><?php echo cor_icon('copy'); ?></button>
        <button type="button" data-copy-link aria-label="Копировать ссылку" title="Копировать ссылку"><?php echo cor_icon('link'); ?></button>
        <button type="button" data-favorite aria-label="Избранное" title="Избранное" aria-pressed="false" disabled><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 2 3 6.5 7 .8-5.2 5 1.4 7L12 18l-6.2 3.3 1.4-7L2 9.3l7-.8Z"/></svg></button>
      </div></div>
    <article id="content" class="sprav-single-entry" data-sprav-entry-id="<?php echo (int)$id; ?>">
      <div class="ayl-copy text rich-text editorial-text reading-copy" data-verbatim><?php echo wp_kses_post($html); ?></div>
    </article>
<?php }
function cor_sprav_section_view(string $mode,string $html,int $page): void {
    $ranges=['indices'=>[315,334,'Указатели'],'classifier'=>[335,347,'Классификатор тем'],'tables'=>[350,353,'Справочные таблицы']];
    [$first,$last,$title]=$ranges[$mode];
    if($mode==='indices'){
        // The compiled concordance already supplies verified citation labels.
        // Leave unresolved codes untouched, and retain the original code in the tooltip.
        $html=preg_replace_callback('~(<a\b[^>]*\bclass="sprav-source-link"[^>]*\btitle=")([^"]+)("[^>]*>)(\d+(?:[.*]\d+)+)(</a>)~u',
            static function($m){
                $source=html_entity_decode($m[2],ENT_QUOTES|ENT_HTML5,'UTF-8');
                $label=preg_replace('~\s*\(переход к письму\)\s*$~u','',$source)??$source;
                $label=preg_replace('~;\s*в справочнике\b.*$~u','',$label)??$label;
                return $m[1].esc_attr($source.' · Код в справочнике: '.$m[4]).$m[3].esc_html($label).$m[5];
            },$html)??$html;
    }
    $index_intro='';
    if($mode==='indices' && $page===315){
        // Compact the introductory paragraphs in the index view only; keep the
        // original edition and all existing fragment identifiers intact.
        $prefix='ayl-spravochnik-agni-yogi-315-b';
        $pattern='~';
        for($i=1;$i<=8;$i++)$pattern.='<p\b[^>]*\bid="'. $prefix.$i.'"[^>]*>.*?</p>\s*';
        $pattern.='~s';
        $intro='<p class="sprav-directory-intro sprav-index-intro" id="'.$prefix.'6"><span id="'.$prefix.'1"></span>Указатель упоминаемых в книгах Агни Йоги <span id="'.$prefix.'7">названий животных, растений, частей тела,</span> <span id="'.$prefix.'8">заболеваний и биологически активных веществ.</span></p>';
        $html=preg_replace($pattern,
            '<p class="sprav-index-intro-note" id="'.$prefix.'2">Для поиска нужной буквы в указателях используются метки: <span id="'.$prefix.'3">биология — А#;</span> <span id="'.$prefix.'4">география — А/;</span> <span id="'.$prefix.'5">литературные источники — А -.</span></p>',
            $html,1,$intro_replaced)??$html;
        if($intro_replaced)$index_intro=$intro;
    }
    $path=__DIR__.'/spravochnik-glossary/navigation/section-toc.json';
    $toc=is_readable($path)?(json_decode(file_get_contents($path),true)?:[]):[];
    ?>
    <section class="sprav-research-section">
      <h2 class="sprav-section-title"><?php echo esc_html($title); ?></h2>
      <?php echo wp_kses_post($index_intro); ?>
      <?php if($mode==='classifier'): ?><a class="sprav-original-link sprav-raw-back" href="<?php echo esc_url(cor_sprav_page_url(335)); ?>">← К каталогу тем</a><?php endif; ?>
      <?php if($mode==='indices'): ?>
      <form class="sprav-search sprav-index-search" role="search" action="<?php echo esc_url(cor_sprav_page_url($page)); ?>">
        <label for="sprav-index-query" class="sr-only">Поиск по указателям</label><?php echo cor_icon('search'); ?>
        <input type="search" id="sprav-index-query" name="index_q" placeholder="найти термин, имя или название" autocomplete="off" value="<?php echo esc_attr(is_string($_GET['index_q']??null)?sanitize_text_field(wp_unslash($_GET['index_q'])):''); ?>">
        <button type="button" id="sprav-index-clear" hidden>Очистить</button>
      </form>
      <div class="sprav-index-results" hidden><p id="sprav-index-count" role="status"></p><div id="sprav-index-matches"></div><button id="sprav-index-more" type="button" hidden>Загрузить ещё</button></div>
      <?php endif; ?>
      <?php if($mode==='indices' && !empty($toc[$mode])):
        $active=0;
        foreach($toc[$mode] as $i=>[$n,$anchor,$label])if($n<$page)$active=$i;
      ?>
      <nav class="sprav-material-tabs sprav-index-tabs" aria-label="Виды указателей">
        <?php foreach($toc[$mode] as $i=>[$n,$anchor,$label]): ?>
        <a href="<?php echo esc_url(cor_sprav_page_url($n).'#'.$anchor); ?>" data-index-page="<?php echo (int)$n; ?>" data-index-anchor="<?php echo esc_attr($anchor); ?>"<?php if($i===$active)echo ' aria-current="page"'; ?>><?php echo esc_html($label); ?></a>
        <?php endforeach; ?>
      </nav>
      <?php elseif(!empty($toc[$mode])): ?>
      <details class="sprav-section-toc"<?php echo $page===$first?' open':''; ?>><summary>Содержание раздела</summary><div>
        <?php foreach($toc[$mode] as [$n,$anchor,$label]): ?><span><a href="<?php echo esc_url(cor_sprav_page_url($n,$mode==='classifier'?['source'=>1]:[]).'#'.$anchor); ?>"><?php echo esc_html($label); ?></a></span><?php endforeach; ?>
      </div></details>
      <?php endif; ?>
      <?php if($mode!=='indices')cor_sprav_section_paging($page,$first,$last); ?>
      <article id="content" class="sprav-research-content"><div class="ayl-copy text rich-text editorial-text reading-copy" data-verbatim><?php echo wp_kses_post($html); ?></div></article>
      <?php cor_sprav_section_paging($page,$first,$last); ?>
    </section>
    <?php
}
function cor_sprav_section_paging(int $page,int $first,int $last): void {
    cor_number_paging($page-$first+1,$last-$first+1,fn($n)=>cor_sprav_page_url($first+$n-1,$first===335?['source'=>1]:[]),'Страницы раздела','sprav-section-paging');
}
function cor_sprav_dialog(int $page): void { ?>
<dialog class="sprav-dialog" id="sprav-dialog" aria-labelledby="sprav-dialog-title"
  data-base="<?php echo esc_url(home_url('/books/spravochnik-agni-yogi/')); ?>"
  data-data="<?php echo esc_url(get_theme_file_uri('/parts/spravochnik-glossary/')); ?>"
  data-version="<?php echo esc_attr((string)max(array_map(static fn($file)=>is_file($file)?filemtime($file):0,[__DIR__.'/spravochnik-glossary/navigation/index.json',__DIR__.'/spravochnik-glossary/navigation/indices-search.json',__DIR__.'/spravochnik-glossary/navigation/recovered-headings.json']))); ?>"
  data-page="<?php echo $page; ?>" data-mode="<?php echo esc_attr($GLOBALS['cor_sprav_mode']??'original'); ?>">
  <div class="sprav-dialog-top"><button type="button" class="sprav-dialog-back" hidden>← Назад</button><button type="button" class="sprav-dialog-close" aria-label="Закрыть">×</button></div>
  <h2 id="sprav-dialog-title" tabindex="-1"></h2><div class="sprav-dialog-body"></div>
  <a class="sprav-open-full" href="<?php echo esc_url(cor_sprav_directory_url()); ?>">Открыть полную статью →</a><div class="sprav-dialog-related"></div>
</dialog>
<?php }
