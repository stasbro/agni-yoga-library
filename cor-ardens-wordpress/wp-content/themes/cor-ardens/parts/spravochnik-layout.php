<?php
defined('ABSPATH') || exit;
/** Layout the supplied edition without modifying its stored text, index, or anchors. */
function cor_spravochnik_layout(string $html, int $page): string {
    $prefix = 'ayl-spravochnik-agni-yogi-'.$page.'-b';
    $classify = static function(string $h, string $id, string $class): string {
        return str_replace('<p id="'.$id.'">','<p id="'.$id.'" class="'.$class.'">',$h);
    };
    if ($page===1) {
        // Group the cover and title-page material already present in the electronic edition.
        $wrap = static function(string $h, int $first, int $last, string $class, string $tag='div') use($prefix): string {
            $pattern='~(<p id="'.preg_quote($prefix.$first,'~').'">.*?<p id="'.preg_quote($prefix.$last,'~').'">.*?</p>)~s';
            return preg_replace($pattern,'<'.$tag.' class="'.$class.'">$1</'.$tag.'>',$h,1) ?? $h;
        };
        // The web edition already has a book title. Retain only the original
        // bibliographical credits in a compact, unboxed block.
        $titlepattern='~<p id="'.preg_quote($prefix.'1','~').'">.*?<p id="'.preg_quote($prefix.'17','~').'">.*?</p>~s';
        $html=preg_replace($titlepattern,
            '<div class="sprav-edition-credit"><p id="'.$prefix.'13" class="sprav-credit-label">Авторы-составители</p>'
            .'<p id="'.$prefix.'14" class="sprav-credit-names">А. И. Рыженко, Н. Г. Толмачев</p>'
            .'<p id="'.$prefix.'15" class="sprav-credit-publisher">Харьков, <span id="'.$prefix.'16">«Торсинг»</span>, <span id="'.$prefix.'17">2002</span></p></div>',
            $html,1)??$html;
        // Omit print-only epigraph, old contact details and redundant print TOC
        // from the web presentation. Stored edition remains unchanged.
        foreach(array_merge(range(18,20),[21,44],range(48,66)) as $n){
            $html=preg_replace('~<p id="'.preg_quote($prefix.$n,'~').'">.*?</p>\s*~s','',$html,1)??$html;
        }
        $html=$wrap($html,22,39,'sprav-book-numbering');
        $html=$classify($html,$prefix.'22','sprav-list-intro');
        // This enumeration is the book-number key to the dictionary; the source supplies 17 items in order.
        $listpattern='~(<p id="'.preg_quote($prefix.'23','~').'">.*?<p id="'.preg_quote($prefix.'39','~').'">.*?</p>)~s';
        $html=preg_replace_callback($listpattern,static function($m){
            return '<ol class="sprav-numbered-list">'.preg_replace('~<p (.*?)>(.*?)</p>~s','<li><p $1>$2</p></li>',$m[1]).'</ol>';
        },$html,1) ?? $html;
        foreach([45=>'Сведения об авторах',67=>'Предисловие',71=>'Толковый словарь-указатель терминов',82=>'Указатель биологических терминов',86=>'Указатель дополнительных источников'] as $n=>$label){
            $html=preg_replace('~<p id="'.preg_quote($prefix.$n,'~').'">[^<]*</p>~u','<h2 id="'.$prefix.$n.'" class="sprav-section-heading">'.esc_html($label).'</h2>',$html,1) ?? $html;
        }
        $html=preg_replace('~(<p id="'.preg_quote($prefix.'41','~').'">.*?)\s+АННОТАЦИЯ</p>~u','$1</p><h2 class="sprav-section-heading">Аннотация</h2>',$html,1) ?? $html;
        $html=preg_replace('~(<p id="'.preg_quote($prefix.'40','~').'">.*?)</p>\s*<p id="'.preg_quote($prefix.'41','~').'">(.*?)</p>~s','$1 <span id="'.$prefix.'41">$2</span></p>',$html,1)??$html;
    }
    if($page===2){
        // The old contact information was also repeated inside the preface.
        $html=preg_replace('~(<p id="'.preg_quote($prefix.'23','~').'">.*?)\s+Внимательные читатели могут сообщить.*?</p>~us','$1</p>',$html,1)??$html;
        // Merge headings divided across print lines and style them as regular H2s.
        foreach([4=>[5,'Классификатор тем Агни Йоги','и систематизированный перечень фрагментов'],12=>[13,'Приложение 2: соответствие нумерации фрагментов','в различных изданиях книг Агни Йоги и «Писем Елены Рерих»']] as $n=>[$next,$first,$rest]){
            $pattern='~<p id="'.preg_quote($prefix.$n,'~').'">[^<]*</p>\s*<p id="'.preg_quote($prefix.$next,'~').'">[^<]*</p>~u';
            $html=preg_replace($pattern,'<h2 id="'.$prefix.$n.'" class="sprav-section-heading">'.esc_html($first).' <span id="'.$prefix.$next.'">'.esc_html($rest).'</span></h2>',$html,1)??$html;
        }
        foreach([2=>'Указатель географических названий и терминов',10=>'Приложение 1: принципы формирования словарных статей',26=>'Содержание цветной вклейки (номера указаны в нижней части рисунков):'] as $n=>$label){
            $html=preg_replace('~<p id="'.preg_quote($prefix.$n,'~').'">[^<]*</p>~u','<h2 id="'.$prefix.$n.'" class="sprav-section-heading">'.esc_html($label).'</h2>',$html,1)??$html;
        }
    }
    if($page===348){
        foreach([3=>'Правила составления словарных статей',4=>'Словник (включённые в указатели термины)',16=>'Типы и структуры словарных статей',39=>'Правила составления разделов словарной статьи'] as $n=>$label){
            $html=preg_replace('~<p id="'.preg_quote($prefix.$n,'~').'">[^<]*</p>~u','<h2 id="'.$prefix.$n.'" class="sprav-section-heading">'.esc_html($label).'</h2>',$html,1)??$html;
        }
        foreach([1,2] as $n)$html=$classify($html,$prefix.$n,'sprav-source-marker');
    }
    if($page>=350 && $page<=353){
        // The supplied electronic edition has print headings split over many
        // paragraphs. Join known ranges only, retaining every numeric data row.
        $merge=static function(string $input,int $first,int $last,string $tag,string $class,string $label='')use($prefix):string{
            $pattern='~';
            for($i=$first;$i<=$last;$i++)$pattern.='<p id="'.preg_quote($prefix.$i,'~').'">([^<]*)</p>\s*';
            $pattern.='~u';
            return preg_replace_callback($pattern,static function($m)use($prefix,$first,$last,$tag,$class,$label){
                $text=$label!==''?esc_html($label):implode(' ',array_slice($m,1));
                $text=preg_replace('~ново\s+сибирского~ui','новосибирского',$text)??$text;
                $anchors='';for($n=$first+1;$n<=$last;$n++)$anchors.='<span id="'.$prefix.$n.'"></span>';
                return '<'.$tag.' id="'.$prefix.$first.'" class="'.$class.'">'.$anchors.$text.'</'.$tag.'>';
            },$input,1)??$input;
        };
        $headings=[
            350=>[[2,4,'Соответствие нумерации фрагментов в различных изданиях книг Агни Йоги и «Писем Елены Рерих»'],[16,17,'Таблица 1. Соответствие дат и нумерации фрагментов в различных изданиях книги «Листы сада Мории», часть 1 «Зов»'],[32,33,'Таблица 2. Соответствие дат и нумерации фрагментов в различных изданиях книги «Листы сада Мории», часть 2 «Озарение»']],
            352=>[[25,27,'Таблица 5. Соответствие принятой в данном справочнике нумерации фрагментов писем с датами и номерами страниц различных изданий второго тома «Писем Елены Рерих»']],
            353=>[[3,5,'Таблица 6. Соответствие принятой в данном справочнике нумерации фрагментов писем с датами и номерами страниц различных изданий третьего тома «Писем Елены Рерих»'],[23,24,'Таблица 7. Соответствие дат и нумерации фрагментов первого тома «Граней Агни Йоги» и их дат']]
        ];
        foreach($headings[$page]??[] as [$first,$last,$label])$html=$merge($html,$first,$last,'h2','sprav-section-heading',$label);
        // Tables 3 and 4 begin at the tail of the previous data paragraph.
        if($page===351 || $page===352){
            $n=$page===351?3:1;$next=$n+1;$table=$page===351?3:4;
            $pattern='~(<p id="'.preg_quote($prefix.$n,'~').'">.*?)\s+(Таблица '.$table.'\. [^<]+)</p>\s*<p id="'.preg_quote($prefix.$next,'~').'">([^<]+)</p>'.($page===352?'\s*<p id="'.preg_quote($prefix.'3','~').'">([^<]+)</p>':'').'~us';
            $html=preg_replace_callback($pattern,static function($m)use($prefix,$next,$page){
                $label=implode(' ',array_slice($m,2));
                $label=str_replace('БЕСПРЕДЕЛЬНОСТЬ','Беспредельность',$label);
                return $m[1].'</p><h2 id="'.$prefix.$next.'" class="sprav-section-heading">'.($page===352?'<span id="'.$prefix.'3"></span>':'').$label.'</h2>';
            },$html,1)??$html;
        }
        $columns=[350=>[[20,21],[35,39]],351=>[[8,10]],352=>[[6,13],[29,37]],353=>[[7,13],[28,31]]];
        foreach($columns[$page]??[] as [$first,$last])$html=$merge($html,$first,$last,'p','sprav-table-label');
        // Join the last word of the column label with its preceding line, without
        // altering the data or interpreting any ambiguous imported values.
        $suffixes=[350=>[[20,22,'«Сферы» Дата']],351=>[[8,11,'1990/95г']],352=>[[6,14,'абзацев'],[29,38,'абзацев']],353=>[[7,14,'абзацев']]];
        foreach($suffixes[$page]??[] as [$label,$data,$word]){
            $pattern='~(<p id="'.preg_quote($prefix.$label,'~').'" class="sprav-table-label">.*?)</p>\s*(<p id="'.preg_quote($prefix.$data,'~').'">)'.preg_quote($word,'~').'\s*~us';
            $html=preg_replace($pattern,'$1 '.esc_html($word).'</p>$2',$html,1)??$html;
        }
        if($page===350)$html=$classify($html,$prefix.'1','sprav-source-marker');
    }
    // Keep a dictionary article as a compact semantic unit.
    $html=preg_replace_callback('~(<h3 id="sprav-entry-\d+">)(.*?)(</h3>)(.*?)(?=<h[23]\b|$)~s',static function($m){
        $head=$m[2];
        $parts=preg_split('~&(?:#[0-9]+|#x[0-9a-f]+|[a-z][a-z0-9]+);(*SKIP)(*F)|;~i',$head,2);
        if(count($parts)>1 && mb_strlen(trim($parts[0]))>0) {
            $head='<span class="sprav-headword">'.$parts[0].';</span><span class="sprav-aliases"> '.trim($parts[1]).'</span>';
        }
        return '<section class="sprav-entry">'.$m[1].$head.$m[3].$m[4].'</section>';
    },$html) ?? $html;
    $html=preg_replace_callback('~<p id="([^"]+)">(.*?)</p>~s',static function($m)use($page){
        $plain=trim(html_entity_decode(strip_tags($m[2]),ENT_QUOTES|ENT_HTML5,'UTF-8'));
        $class='';
        if(preg_match('~^(?:НАЧАЛО ФАЙЛА|КОНЕЦ ФАЙЛА\.?|ПРОВЕРКУ ОРФОГРАФИИ РЕКОМЕНДУЕТСЯ)~u',$plain))$class='sprav-source-marker';
        elseif(preg_match('~^См\.\s+также\b~u',$plain))$class='sprav-crossref';
        elseif(preg_match('~^\d{1,2}[.*]\d{1,4}[.\d\s;,*–—:/()\-]*$~u',$plain))$class='sprav-citations';
        elseif(preg_match('~^[А-ЯЁ][#/]|^[-—–]\s*[А-ЯЁ]\s*[-—–]$~u',$plain) && mb_strlen($plain)<8)$class='sprav-index-letter';
        elseif($page>=350 && $page<=353 && preg_match_all('~\b\d{1,2}\.\d{2,3}\b~u',$plain)>=12)$class='sprav-table-source';
        elseif($page>=315 && $page<=334 && preg_match('~^(.{2,120}?)\h*[–—]\h*(.+)$~us',$m[2],$match) && mb_strlen($plain)<1000){
            $title=trim(html_entity_decode(strip_tags($match[1]),ENT_QUOTES|ENT_HTML5,'UTF-8'));
            if(mb_strtoupper(mb_substr($title,0,1))===mb_substr($title,0,1))return '<p id="'.$m[1].'" class="sprav-index-row"><strong>'.$match[1].'</strong> — '.$match[2].'</p>';
        }
        elseif(mb_strlen($plain)>=8 && mb_strlen($plain)<=140 && preg_match('~[А-ЯЁ]{3}~u',$plain) && mb_strtoupper($plain)===$plain && !preg_match('~\d{2,}|[.:;!?]$~u',$plain))$class='sprav-subheading';
        return $class?'<p id="'.$m[1].'" class="'.$class.'">'.$m[2].'</p>':$m[0];
    },$html) ?? $html;
    // Numeric source identifiers in the indexes retain their printed form, whether
    // a destination has been verified or the reference is still plain text.
    if($page>=315 && $page<=334){
        $html=preg_replace_callback('~<a\b[^>]*>.*?</a>(*SKIP)(*F)|<[^>]+>(*SKIP)(*F)|(?<![\pL\d.])\d{1,2}[.*]\d{1,4}(?:\.\d{1,3})*(?!\d|\.\d)~us',
            static fn($m)=>'<span class="sprav-index-code">'.$m[0].'</span>',$html) ?? $html;
    }
    return $html;
}
