<?php
declare(strict_types=1);
require __DIR__.'/../dist/api/public-cache.php';
function check_cache($condition,string $message): void {if(!$condition)throw new RuntimeException($message);}
$directory=sys_get_temp_dir().'/ay-cache-test-'.bin2hex(random_bytes(8));mkdir($directory,0700,true);
for($i=0;$i<70;$i++)write_public_cache($directory,$directory.'/'.hash('sha256',(string)$i).'.json','{"public":true}');
check_cache(count(glob($directory.'/*.json'))===64,'Cache entry bound');
$file=$directory.'/'.hash('sha256','oversized').'.json';write_public_cache($directory,$file,str_repeat('a',2097153));check_cache(!is_file($file),'Cache payload bound');
check_cache(public_cache_directory('unexpected')===null,'Cache namespace allowlist');
echo "PASS: private public-cache namespaces and bounded cache storage\n";
