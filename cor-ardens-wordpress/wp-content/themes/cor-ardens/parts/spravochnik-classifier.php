<?php
defined('ABSPATH') || exit;
function cor_sprav_classifier_data(string $key='index'): array {
    if($key!=='index'&&!preg_match('/^\d{1,2}\.\d{1,2}$/D',$key))return [];
    $file=__DIR__.'/spravochnik-glossary/navigation/topics/'.$key.'.json';
    return is_readable($file)?(json_decode(file_get_contents($file),true)?:[]):[];
}
function cor_sprav_classifier_topic_url(string $id, array $args=[]): string {
    return cor_sprav_page_url(335,array_merge(['topic'=>$id],$args));
}
function cor_sprav_classifier_original(int $page=335,string $anchor=''): string{
    return cor_sprav_page_url($page,['source'=>1]).($anchor?'#'.$anchor:'');
}
function cor_sprav_classifier_catalog(array $index,bool $unknown=false): void {
    $query=isset($_GET['topics_q'])&&is_string($_GET['topics_q'])?sanitize_text_field(wp_unslash($_GET['topics_q'])):'';
    $grouped=[];
    foreach($index['topics']??[] as $t)$grouped[$t['group']][]=$t;
    ?>
    <section class="sprav-classifier-catalog" aria-label="Каталог тем">
      <div class="sprav-classifier-heading"><h2 class="sprav-section-title">Классификатор тем</h2></div>
      <p class="sprav-directory-intro">Тематические подборки по книгам Агни Йоги, письмам Е. И. Рерих и «Граням Агни Йоги». Выберите интересующую тему, чтобы читать фрагменты и переходить к источникам.</p>
      <?php if($unknown): ?><p role="status">Тема не найдена. Выберите её из каталога.</p><?php endif; ?>
      <form class="sprav-search" role="search" action="<?php echo esc_url(cor_sprav_page_url(335)); ?>"><label for="sprav-topics-query" class="sr-only">Поиск по темам</label><?php echo cor_icon('search'); ?><input id="sprav-topics-query" name="topics_q" type="search" value="<?php echo esc_attr($query); ?>" placeholder="найти тему" autocomplete="off"><button id="sprav-topics-clear" type="button" hidden>Очистить</button></form>
      <p class="sprav-topics-status" role="status"><?php echo count($index['topics']??[]); ?> тем</p>
      <div class="sprav-topic-groups">
      <?php foreach($index['groups']??[] as $group=>$name): $items=$grouped[$group]??[]; if(!$items)continue; ?>
        <details class="collection-group sprav-topic-group" data-group-name="<?php echo esc_attr($name); ?>"><summary><span><?php echo esc_html($name); ?></span><small><?php echo count($items); ?></small><?php echo cor_icon('down'); ?></summary>
          <div><?php foreach($items as $t): ?><a class="collection-topic-link sprav-topic-link" href="<?php echo esc_url(cor_sprav_classifier_topic_url($t['id'])); ?>" data-topic-title="<?php echo esc_attr($t['id'].' '.$t['title']); ?>"><span><span class="sprav-topic-number"><?php echo esc_html($t['id']); ?>.</span> <?php echo esc_html($t['title']); ?></span><small title="Доступных ссылок из общего числа"><?php echo array_sum($t['available']); ?><?php if(array_sum($t['available'])!==array_sum($t['counts'])): ?><span class="sprav-topic-total"> / <?php echo array_sum($t['counts']); ?></span><?php endif; ?></small></a><?php endforeach; ?></div>
        </details>
      <?php endforeach; ?>
      </div>
      <p id="sprav-topics-empty" hidden>Темы не найдены. Попробуйте другое слово.</p>
    </section>
    <?php
}
function cor_sprav_classifier_material(array $row,int $number): void {
    $path=$row['path'];
    if(!preg_match('~^/books/[a-z0-9-]+/[a-z0-9-]+/$~D',$path))return;
    $id=ayl_route_id($path);$post=$id?get_post($id):null;
    if(!$post||$post->post_type!=='ayl_page'||$post->post_status!=='publish'||get_post_status($post->post_parent)!=='publish'){
        echo '<article class="sprav-material"><p>Источник временно недоступен: '.esc_html(implode('; ',$row['codes'])).'</p></article>';return;
    }
    $book=get_post($post->post_parent);$letter=str_starts_with($book->post_name,'pisma-ei-rerikh-');
    $uri=home_url($path);
    // Keep the existing book text intact. Do not repeat IDs from the original reader in the anthology.
    $text=preg_replace('~\s+id="[^"]*"~i','',$post->post_content)??$post->post_content;
    $text=ayl_render_notes(wp_kses_post($text),$id,'sprav-material-'.$number.'-'.$id);
    ?>
    <article class="sprav-material" data-sprav-material-page="<?php echo (int)$id; ?>" data-sprav-material-book="<?php echo esc_attr($book->post_title); ?>" data-sprav-material-title="<?php echo esc_attr($post->post_title); ?>">
      <div class="sprav-material-header"><span class="sprav-material-number"><?php echo $number; ?></span><div><a class="sprav-material-title" href="<?php echo esc_url($uri); ?>"><?php echo esc_html($row['label']?:$book->post_title.' · '.$post->post_title); ?></a><div class="sprav-material-code">В справочнике: <?php echo esc_html(implode('; ',$row['codes'])); ?><?php if(!empty($row['extra']))echo ' · Дополнительные материалы'; ?></div></div>
      <div class="actions sprav-entry-actions sprav-material-actions" aria-label="Действия с фрагментом">
        <button type="button" data-sprav-copy-text aria-label="Копировать текст" title="Копировать текст"><?php echo cor_icon('copy'); ?></button>
        <button type="button" data-sprav-copy-link aria-label="Копировать ссылку на источник" title="Копировать ссылку на источник"><?php echo cor_icon('link'); ?></button>
        <button type="button" data-sprav-favorite aria-label="Избранное" title="Избранное" aria-pressed="false" disabled><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 2 3 6.5 7 .8-5.2 5 1.4 7L12 18l-6.2 3.3 1.4-7L2 9.3l7-.8Z"/></svg></button>
      </div></div>
      <?php if($letter): ?>
        <p class="sprav-material-note">Найдено соответствующее письмо. Нумерация абзацев в изданиях различается, поэтому приводим письмо целиком.</p>
        <details class="sprav-letter-text"><summary>Читать письмо</summary><div class="sprav-material-text"><?php echo $text; ?></div></details>
      <?php else: ?>
        <div class="sprav-material-text"><?php echo $text; ?></div>
      <?php endif; ?>

    </article>
<?php }
function cor_sprav_classifier_topic(array $topic,array $index):void{
    $labels=['main'=>'Основные материалы','extra'=>'Дополнительные материалы','grani'=>'Грани Агни Йоги'];
    $filter=isset($_GET['materials'])&&is_string($_GET['materials'])?sanitize_key($_GET['materials']):'main';
    if(!isset($labels[$filter]))$filter='main';
    $groups=$topic['materials'];$available=[];$unresolved=[];
    foreach($groups as $key=>$rows){
        $available[$key]=0;$unresolved[$key]=[];
        foreach($rows as $row)if($row['path'])++$available[$key];else $unresolved[$key][]=$row['code'];
    }
    $materials=[];
    foreach($groups[$filter] as $row){
        if(!$row['path'])continue;
        $path=$row['path'];
        if(!isset($materials[$path]))$materials[$path]=array_merge($row,['codes'=>[]]);
        if(!in_array($row['code'],$materials[$path]['codes'],true))$materials[$path]['codes'][]=$row['code'];
        if(empty($row['extra']))$materials[$path]['extra']=false;
    }
    $materials=array_values($materials);$limit=10;$total=count($materials);$pages=max(1,(int)ceil($total/$limit));
    $page=isset($_GET['part'])&&is_string($_GET['part'])?max(1,min($pages,absint($_GET['part']))):1;
    $original=cor_sprav_classifier_original($topic['page'],$topic['anchor']);
    ?>
    <section class="sprav-classifier-topic" aria-label="Тематическая подборка">
      <div class="sprav-topic-toolbar"><a class="sprav-topic-back" href="<?php echo esc_url(cor_sprav_page_url(335)); ?>">← К темам</a></div>
      <p class="sprav-topic-breadcrumb"><?php echo esc_html(($index['groups'][$topic['group']]??'').' · '.$topic['id']); ?></p>
      <h2 class="sprav-topic-heading"><?php echo esc_html($topic['title']); ?></h2>
      <nav class="sprav-material-tabs" aria-label="Материалы темы"><?php foreach($labels as $key=>$label): ?><a href="<?php echo esc_url(cor_sprav_classifier_topic_url($topic['id'],['materials'=>$key])); ?>"<?php if($key===$filter)echo ' aria-current="page"'; ?>><?php echo esc_html($label); ?> <small><?php echo $available[$key]; ?></small></a><?php endforeach; ?>
      </nav>
      <?php $hints=[
        'main'=>'Фрагменты книг Агни Йоги и писем Е. И. Рерих, наиболее полно раскрывающие тему.',
        'extra'=>'Фрагменты из тех же источников, в которых тема затрагивается лишь косвенно.',
        'grani'=>'Отдельный источник. Составители специально дали читателю возможность самостоятельно решать, учитывать его или нет.'
      ]; ?>
      <p class="sprav-material-hint"><?php echo esc_html($hints[$filter]); ?></p>
      <p class="sr-only" data-personal-status role="status"></p>
      <div class="sprav-material-status"><?php echo $available[$filter]; ?> из <?php echo count($groups[$filter]); ?> ссылок сопоставлены<?php if($total!==$available[$filter]): ?> · <?php echo $total.' '.(($total%100>=11&&$total%100<=14)?'материалов':($total%10===1?'материал':($total%10>=2&&$total%10<=4?'материала':'материалов'))); ?><?php endif; ?></div>
      <div class="sprav-material-list" id="sprav-material-list"><?php foreach(array_slice($materials,($page-1)*$limit,$limit) as $i=>$row)cor_sprav_classifier_material($row,($page-1)*$limit+$i+1); ?>
      <?php if(!$total): ?><p>В этом разделе пока нет подтверждённых материалов.</p><?php endif; ?></div>
      <nav class="sprav-material-paging" aria-label="Загрузка материалов"<?php if($page>=$pages)echo ' hidden'; ?>>
        <?php if($page<$pages): ?><a rel="next" class="sprav-load-more sprav-material-next" href="<?php echo esc_url(cor_sprav_classifier_topic_url($topic['id'],['materials'=>$filter,'part'=>$page+1])); ?>">Загрузить ещё</a><?php endif; ?>
      </nav>
      <?php if($unresolved[$filter]): ?><details class="sprav-unresolved"><summary>Не сопоставлено: <?php echo count($unresolved[$filter]); ?></summary><p>Ссылки сохранены по оригиналу. Точное соответствие в библиотеке пока не подтверждено.</p><p><?php echo esc_html(implode('; ',$unresolved[$filter])); ?></p><a href="<?php echo esc_url($original); ?>">Посмотреть оригинальный перечень</a></details><?php endif; ?>
      <?php if(!empty($topic['unparsed'])): ?><details class="sprav-unresolved"><summary>Ссылки особого формата в оригинале</summary><p>Сохранены без сопоставления, поскольку для них требуется проверка по изданию.</p><?php foreach($topic['unparsed'] as $raw): ?><p><?php echo esc_html($raw); ?></p><?php endforeach; ?><a href="<?php echo esc_url($original); ?>">Посмотреть оригинальный перечень</a></details><?php endif; ?>
      <?php if(!empty($topic['related'])): ?><div class="sprav-topic-related"><h3>См. также</h3><?php
      $titles=array_column($index['topics']??[],'title','id');$related=[];
      foreach($topic['related'] as $t){
          preg_match_all('/\d+\.\d+/',$t,$m);
          foreach($m[0] as $ref)if(isset($titles[$ref]))$related[$ref]=$titles[$ref];
          if(preg_match_all('/(\d+)\.(\d+)\s*[–—-]\s*\1\.(\d+)/u',$t,$ranges,PREG_SET_ORDER))
              foreach($ranges as $range)for($i=(int)$range[2];$i<=(int)$range[3]&&$i<=(int)$range[2]+50;$i++){ $ref=$range[1].'.'.$i;if(isset($titles[$ref]))$related[$ref]=$titles[$ref]; }
      }
      foreach($related as $ref=>$title): ?><p><a href="<?php echo esc_url(cor_sprav_classifier_topic_url($ref)); ?>"><?php echo esc_html($ref.'. '.$title); ?></a></p><?php endforeach;
      if(!$related)foreach($topic['related'] as $t): ?><p><?php echo esc_html($t); ?></p><?php endforeach; ?></div><?php endif; ?>
    </section>
<?php }
function cor_sprav_classifier():void{
    $index=cor_sprav_classifier_data();
    $key=isset($_GET['topic'])&&is_string($_GET['topic'])?sanitize_text_field(wp_unslash($_GET['topic'])):'';
    $topic=$key!==''?cor_sprav_classifier_data($key):[];
    if($topic&&isset($topic['materials']))cor_sprav_classifier_topic($topic,$index);
    else cor_sprav_classifier_catalog($index,$key!=='');
}
