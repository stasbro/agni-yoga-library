<?php
defined('ABSPATH') || exit;

function cor_arrivals(){
    static $items;
    if(isset($items))return $items;
    $items=[
        'vivekananda'=>[
            'title'=>'Философия йоги','cover'=>'vivekananda.jpg','caption'=>'Свами Вивекананда. Издательство «Амрита»',
            'intro'=>'В лекциях и беседах Свами Вивекананда рассказывает о четырёх путях духовной жизни — труде, любви, познании и сосредоточении.',
            'body'=>'Как поступки формируют характер? Можно ли трудиться, не привязываясь к результату? С этих вопросов начинаются беседы о карма-йоге. В других главах речь идёт о свободе, об учителе и ученике, о наблюдении за собственными мыслями.',
            'parts'=>['filosofiya-yogi'=>'Философия йоги']
        ],
        'doctrine'=>[
            'title'=>'Тайная доктрина','cover'=>'doctrine-blue.png','caption'=>'Е. П. Блаватская. Тайная доктрина',
            'intro'=>'Два тома «Тайной доктрины» Елены Блаватской вышли в Лондоне в 1888 году. «Космогенезис» посвящён происхождению Вселенной, «Антропогенезис» — происхождению человека.',
            'body'=>'Блаватская разбирает станцы «Книги Дзиан», сопоставляя их образы с мифами и религиозными текстами разных народов. В каждом томе отдельные части посвящены символам и научным представлениям XIX века. Перевод Елены Ивановны Рерих.',
            'parts'=>[]
        ],
        'letters'=>[
            'title'=>'Письма Е. И. Рерих','cover'=>'letters.jpg','caption'=>'Письма Елены Ивановны Рерих. 1919–1955',
            'intro'=>'В девяти томах собраны письма Елены Ивановны Рерих к родным, друзьям, сотрудникам музея Николая Рериха и участникам рериховских обществ.',
            'body'=>'В первых письмах к сыну Юрию Елена Ивановна делится впечатлениями от книг, расспрашивает о занятиях и планах. Позднее в ответах читателям она поясняет фрагменты Живой Этики, обсуждает тонкости перевода и подготовку первых изданий.',
            'parts'=>[]
        ],
        'lives'=>[
            'title'=>'Две жизни','cover'=>'lives-blue.png','caption'=>'Конкордия Антарова. Две жизни',
            'intro'=>'В романе Конкордии Антаровой Лёвушка отправляется в долгое путешествие. В дороге он знакомится с людьми, которых позднее назовёт Учителями.',
            'body'=>'Лёвушка наблюдает, как его спутники разрешают споры и помогают больным. Вскоре ему самому приходится решать, кому доверять, когда вмешаться и чем рискнуть ради другого человека.',
            'parts'=>['dve-zhizni-1'=>'Часть I. Том 1','dve-zhizni-2'=>'Часть I. Том 2','dve-zhizni-3'=>'Часть II. Том 1','dve-zhizni-4'=>'Часть II. Том 2','dve-zhizni-5'=>'Часть III','dve-zhizni-6'=>'Часть IV']
        ],
        'haich'=>[
            'title'=>'Посвящение','cover'=>'haich.jpg','caption'=>'Элизабет Хейч. Посвящение',
            'intro'=>'В мистическом романе Элизабет Хейч героиня узнаёт в видениях свою другую жизнь в Древнем Египте, где она готовится к посвящению.',
            'body'=>'В беседах с наставником героиня учится распознавать свои страхи и желания. Что изменится для неё сегодня, если она вспомнит своё прошлое?',
            'parts'=>['posvyashchenie'=>'Посвящение']
        ],
        'symphony'=>[
            'title'=>'Симфония Агни Йоги','cover'=>'symphony.png','caption'=>'Симфония Агни Йоги. Три тома',
            'intro'=>'Словарь-путеводитель по книгам Живой Этики объединяет имена, названия, понятия и образы Учения. У каждой книги свой указатель.',
            'body'=>'В словаре можно уточнить значение слова, а в указателе найти все параграфы, где оно встречается, и проследить, как одна мысль раскрывается в разных записях.',
            'parts'=>['simfoniya-agni-yogi-1'=>'Том I','simfoniya-agni-yogi-2'=>'Том II','simfoniya-agni-yogi-3'=>'Том III']
        ]
    ];
    foreach(['I','II'] as $v=>$volume)foreach(['I','II','III'] as $n=>$part)
        $items['doctrine']['parts']['taynaya-doktrina-'.($v+1).'-'.($n+1)]="Том $volume. Часть $part";
    foreach(['I','II','III','IV','V','VI','VII','VIII','IX'] as $v=>$volume)
        $items['letters']['parts']['pisma-ei-rerikh-'.($v+1)]="Том $volume";
    return $items;
}

function cor_arrival_links(){
    $links='';
    foreach(cor_arrivals() as $entry){
        $links.='<a href="books/'.esc_attr(array_key_first($entry['parts'])).'/1/">'.esc_html($entry['title']).'</a>';
    }
    return $links;
}

function cor_recent_library($html,$books){
    $dates=[];
    foreach($books as $book){
        $section=cor_section($book->ID);
        $key=$section==='shelf'?$book->post_name:$section;
        $dates[$key]=max($dates[$key]??[],[$book->post_date_gmt,$book->ID]);
    }
    $cards=[];
    $labels=['home-mahatma'=>'mahatma','home-notebooks-section'=>'urusvati','home-grani'=>'grani','home-teaching'=>'agni-yoga',
        'home-cryptograms'=>'kriptogrammy-vostoka','home-buddhism'=>'osnovy-buddizma','home-leader'=>'naputstvie-vozhdyu',
        'home-temple'=>'uchenie-hrama-1','home-barker'=>'pisma-zhivogo-usopshego'];
    $html=preg_replace_callback('~<section class="home-section (?!home-journal)([^"]*)"[^>]*>.*?</section>~s',function($m)use(&$cards,$labels,$dates){
        foreach(explode(' ',$m[1]) as $class)if(isset($labels[$class])){
            $cards[]=['date'=>$dates[$labels[$class]]??[],'html'=>$m[0]];
            return '';
        }
        return $m[0];
    },$html);
    foreach(cor_arrivals() as $entry){
        $slug=array_key_first($entry['parts']);
        if(!isset($dates[$slug]))continue;
        $title=esc_html($entry['title']);
        $date=max(array_intersect_key($dates,$entry['parts']));
        $cards[]=['date'=>$date,'html'=>'<section class="home-section home-extra home-arrival"><a class="home-card-link" href="books/'.$slug.'/1/"><h2>'.$title.'</h2><p class="home-section-intro">'.esc_html($entry['intro']).'</p><figure class="home-figure"><img src="assets/arrivals/'.esc_attr($entry['cover']).'" alt="Обложка книги «'.$title.'»" loading="lazy"><figcaption>'.esc_html($entry['caption']).'</figcaption></figure><div class="home-copy"><p>'.esc_html($entry['body']).'</p></div></a></section>'];
    }
    usort($cards,static fn($a,$b)=>$b['date']<=>$a['date']);
    $grid='<div class="home-library-grid">';
    $previews=array_column(array_slice($cards,0,8),'html');
    $html=str_replace($grid,$grid.implode('',array_slice($previews,0,4)),$html);
    $remaining=implode('',array_slice($previews,4));
    return str_replace('<!-- remaining-books -->',$remaining ? $grid.$remaining.'</div>' : '',$html);
}
