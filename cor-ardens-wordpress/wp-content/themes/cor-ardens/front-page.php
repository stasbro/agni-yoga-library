<?php get_header();$html=file_get_contents(__DIR__.'/views/home-content.html');$html=preg_replace('~(<p class="home-intro-lead">)([^<]*?\.)(\s*)~u','$1<span class="home-intro-first">$2</span>$3',$html,1);$books=cor_books();$notebooks=count(array_filter($books,fn($b)=>cor_section($b->ID)==='urusvati'));$count=count(array_filter($books,fn($b)=>!in_array(cor_section($b->ID),['urusvati','legacy'],true)));$book_word=($count%100>=11 && $count%100<=14)?'книг':match($count%10){1=>'книга',2,3,4=>'книги',default=>'книг'};$topics=wp_count_posts('ayl_collection')->publish;$html=preg_replace_callback('~(<p class="home-statistics">).*?(</p>)~s',fn($m)=>$m[1].'<img class="home-statistics-icon" src="'.esc_url(get_theme_file_uri('assets/statistics-book.svg')).'" alt="" width="25" height="20">'.'<span>'.$count.' '.$book_word.', '.$notebooks.' Тетрадей Урусвати и '.$topics.' тематических подборок</span>'.$m[2],$html); ?>
<?php
$html=str_replace('{{notebook_count}}',(string)$notebooks,$html);
$html=cor_recent_library($html,$books);
?>
<main id="app" class="home figma-pages"><?php echo cor_local_html(cor_journal_view($html, 8)); ?></main><?php get_footer(); ?>
