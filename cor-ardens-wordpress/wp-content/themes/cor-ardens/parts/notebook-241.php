<?php
defined('ABSPATH') || exit;

/** Present source-numbered pages without replacing the WordPress record or block IDs. */
function cor_241_reader($post, $ranges) {
    if (get_post_meta($post->ID,'_ayl_key',true)!=='262:intro-1') return null;
    $html=(string)$post->post_content;
    // The supplied transcription uses blue standalone «С. 82 (43а)» labels.
    $pattern='~<p\b[^>]*>\s*<span\b[^>]*class="[^"]*\bdocx-color-333399\b[^"]*"[^>]*>\s*[СC]\.\s*(\d{1,3})\s*\((\d{1,2}[аб])\)\s*</span>\s*</p>~u';
    if (!preg_match_all($pattern,$html,$hits,PREG_SET_ORDER|PREG_OFFSET_CAPTURE)
        || array_map(fn($h)=>(int)$h[1][0],$hits)!==range(1,124)) return null;
    $parts=[0=>['label'=>'Сведения об источнике','coordinate'=>'','offset'=>0]];
    foreach($hits as $h) $parts[(int)$h[1][0]]=['label'=>'Страница № '.$h[1][0],'coordinate'=>$h[2][0],'offset'=>$h[0][1]];
    $blockPages=[];$firstBlocks=[];
    preg_match_all('~\bid="(ayl-262-intro-1-b\d+)"~',$html,$blocks,PREG_SET_ORDER|PREG_OFFSET_CAPTURE);
    $p=0;
    foreach($blocks as $b) {
        while(isset($parts[$p+1])&&$b[0][1]>=$parts[$p+1]['offset']) ++$p;
        $blockPages[$b[1][0]]=$p;
        if(!isset($firstBlocks[$p])) $firstBlocks[$p]=(int)substr($b[1][0],strrpos($b[1][0],'-b')+2);
    }
    $explicit=wp_unslash($_GET['notebook-page']??'');
    $requested=is_string($explicit)&&preg_match('/^(?:0|[1-9]\d{0,2})$/D',$explicit)?(int)$explicit:null;
    $firstRange=$ranges[0]['block_id']??'';
    $page=isset($parts[$requested??-1])?$requested:($blockPages[$firstRange]??1);
    $page=max(1,$page);
    unset($parts[0],$firstBlocks[0]);
    $start=$parts[$page]['offset'];$end=$parts[$page+1]['offset']??strlen($html);
    foreach($parts as $n=>&$entry) {

        $body=substr($html,$hits[$n-1][0][1]+strlen($hits[$n-1][0][0]),($parts[$n+1]['offset']??strlen($html))-($hits[$n-1][0][1]+strlen($hits[$n-1][0][0])));
        $body=preg_replace('~<span\b[^>]*class="[^"]*\bdocx-note-ref\b[^"]*"[^>]*>.*?</span>~su','',$body);
        $body=preg_replace('~</(?:p|h[1-6]|div)>~i',' ',$body);
        $body=trim(preg_replace('/\s+/u',' ',html_entity_decode(wp_strip_all_tags($body),ENT_QUOTES,'UTF-8')));
        $entry['summary']=wp_html_excerpt($body,130,'…');
    }
    unset($entry);
    $context=[];
    foreach(['from-collection','collection-page','collection-post','collection-excerpt'] as $name) {
        $v=$_GET[$name]??'';
        if(is_string($v)&&preg_match('/^\d{1,12}$/D',$v))$context[$name]=$v;
    }
    $base=add_query_arg($context,get_permalink($post));
    return ['page'=>$page,'entries'=>$parts,'label'=>$parts[$page]['label'],'html'=>substr($html,$start,$end-$start),
        'ranges'=>array_values(array_filter($ranges,fn($r)=>($blockPages[$r['block_id']??'']??-1)===$page)),
        'url'=>fn($p)=>add_query_arg('notebook-page',$p,$base),'blockStarts'=>$firstBlocks];
}

function cor_241_drawer($book_id,$view){
?>
<dialog id="reader-contents" class="side-drawer toc section-contents" aria-labelledby="toc-title">
<div class="toc-heading drawer-stage"><h2 id="toc-title"><?php echo esc_html(get_the_title($book_id)); ?></h2><button data-close-drawer class="toc-close" aria-label="Закрыть содержание"><?php echo cor_icon('close'); ?></button></div>
<p class="muted drawer-stage">124 страницы чтения</p>
<form class="notebook-jump-form page-jump drawer-stage"><input placeholder="Перейти к странице…" aria-label="Перейти к странице" required><button type="submit">Перейти</button><span role="status"></span></form>
<ul class="toc-items drawer-stage"><?php foreach($view['entries'] as $p=>$entry): ?>
<li><a <?php if($view['page']===$p) echo 'aria-current="page"'; ?> data-page-label="<?php echo esc_attr($p?:'Источник'); ?>" href="<?php echo esc_url($view['url']($p)); ?>"><span class="toc-number"><?php echo esc_html($p?:''); ?></span><span><?php echo esc_html($p?($entry['summary']?:('Разворот '.$entry['coordinate'])):$entry['label']); ?></span></a></li>
<?php endforeach; ?></ul></dialog>
<script type="application/json" id="cor-241-anchor-pages"><?php echo wp_json_encode($view['blockStarts']); ?></script>
<script>
(()=>{function openSourceAnchor(){
 const found=/^#ayl-262-intro-1-b(\d+)$/.exec(location.hash);if(!found||document.getElementById(found[0].slice(1)))return;
 const markers=JSON.parse(document.getElementById('cor-241-anchor-pages').textContent);
 let page=null;for(const [p,first] of Object.entries(markers)){if(first<=Number(found[1]))page=p;else break;}
 if(page!==null){const u=new URL(location.href);if(u.searchParams.get('notebook-page')!==page){u.searchParams.set('notebook-page',page);location.replace(u);}}
}
openSourceAnchor();addEventListener('hashchange',openSourceAnchor);})();
</script>
<?php }
