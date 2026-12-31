<?php
defined('ABSPATH') || exit;
function cor_icon($name) {
    $paths = ['search'=>'<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
        'menu'=>'<path d="M3 7h18M3 17h18"/>','close'=>'<path d="m5 5 14 14M5 19 19 5"/>',
        'moon'=>'<path d="M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z"/>',
        'arrow'=>'<path d="M4 12h16m-6-6 6 6-6 6"/>','down'=>'<path d="m6 9 6 6 6-6"/>',
        'copy'=>'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
        'link'=>'<path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
        'bookmark'=>'<path d="M6 3h12v18l-6-4-6 4Z"/>'];
    return '<svg viewBox="0 0 24 24" aria-hidden="true">'.($paths[$name] ?? '').'</svg>';
}
function cor_sections() {
    return json_decode(file_get_contents(get_theme_file_path('sections.json')), true);
}
function cor_books() { return get_posts(['post_type'=>'ayl_book','numberposts'=>-1,'orderby'=>'title','order'=>'ASC']); }
function cor_book_archive($book){
    $archive=get_post_meta($book->ID,'_ayl_archive',true)?:[];
    if(empty($archive['date'])&&preg_match('/\b(19\d{2})\b/u',$book->post_title,$year))$archive['date']=$year[1].' г.';
    if(!empty($archive['date'])){$months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];$archive['date']=preg_replace_callback('/\b(\d{2})\.(\d{2})\.(\d{4})\b/',function($m)use($months){return checkdate((int)$m[2],(int)$m[1],(int)$m[3])?((int)$m[1]).' '.$months[(int)$m[2]-1].' '.$m[3].' г.':$m[0];},$archive['date']);}
    return $archive;
}
