/* Run in an isolated browser fixture with reader-ui.js and favorites.js loaded. */
try {
 const checks=[];
 function check(condition,name){if(!condition)throw Error(name);checks.push(name)}
 const clean=safeReadingHTML('<p class="verse" onclick="alert(1)">Текст<script>alert(2)</script><img src="x" onerror="alert(3)"><a href="java&#10;script:alert(4)">читать</a></p>');
 check(clean==='<p class="verse">Текст<a>читать</a></p>','Imported HTML rejects scripts, handlers and active links');
 check(safeReadingHTML('<p class="verse">Строка<br>Строка</p><hr class="notebook-rule">')==='<p class="verse">Строка<br>Строка</p><hr class="notebook-rule">','Line breaks and editorial rules preserved');
 for(const href of ['javascript:alert(1)','data:text/html,x','//example.test','\\\\example.test']){
  check(!safeReadingHTML('<a href="'+href+'">ссылка</a>').includes('href='),'Rejected unsafe URL '+href.split(':')[0]);
 }
 const favorite=favoriteRichContent({formattedHTML:'<p onclick="alert(1)">Текст<svg onload="alert(2)"></svg><strong>выделение</strong></p>'});
 check(!/onclick|svg|onload/.test(favorite.html)&&favorite.html.includes('<strong>'),'Favorite snapshots retain formatting and reject active content');
 document.querySelector('#result').textContent='PASS: '+checks.length+' browser security checks\n'+checks.join('\n');
} catch(error) {
 document.querySelector('#result').textContent='FAIL: '+error.message;
}
