<?php
get_header();the_post();
$wrapper=__DIR__.'/views/journal-content/'.get_post_field('post_name',get_the_ID()).'.html';
$author=get_post_meta(get_the_ID(),'_ayl_publication_author',true)?:get_the_author_meta('display_name');
if(in_array($author,['admin','library_editor'],true))$author='Станислав Барышников';
$months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
$date=get_post_datetime();$publication_date=$date?$date->format('j').' '.$months[(int)$date->format('n')-1].', '.$date->format('Y').' г.':'';
?>
<main id="app" class="figma-pages journal-article-page"><article data-journal-article>
<header class="journal-article-heading"><h1><?php the_title(); ?></h1><p><?php if($date): ?><time data-verbatim datetime="<?php echo esc_attr($date->format(DATE_W3C)); ?>"><?php echo esc_html($publication_date); ?></time><?php endif; ?></p></header>
<?php
// Render the shared actions once, outside imported editorial content.

$content=apply_filters('the_content',get_the_content());
$intro='';
if(preg_match('~^\s*(<div class="journal-article-intro">.*?</div>)~s',$content,$match)){
 $intro=$match[1];$content=substr($content,strlen($match[0]));
}

$content=preg_replace('~<nav\b[^>]*class="[^"]*\bjournal-actions\b[^"]*"[^>]*>.*?</nav>~s','',$content);$leading='';
if(preg_match('~<figure\b.*?</figure>~s',$content,$figure,PREG_OFFSET_CAPTURE)){$first_p=strpos($content,'<p');if($first_p===false||$figure[0][1]<$first_p){$leading=$figure[0][0];$content=substr_replace($content,'',$figure[0][1],strlen($leading));}}
if(!$leading&&is_file($wrapper)){$head=file_get_contents($wrapper);if(preg_match('~<figure\b.*?</figure>~s',$head,$figure)&&preg_match('~src="([^"]+)~',$figure[0],$image)&&strpos($content,$image[1])===false)$leading=cor_local_html($figure[0]);}
echo $intro.$leading;
?>
<div class="journal-text-with-share"><?php cor_article_share(); ?><div class="journal-article-text reading-copy" data-verbatim><?php echo $content; ?></div></div><?php cor_journal_book_card(get_the_ID()); ?></article><?php get_template_part('parts/journal-actions'); ?></main><?php get_footer(); ?>
