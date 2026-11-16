<?php
declare(strict_types=1);
if(realpath($_SERVER['SCRIPT_FILENAME']??'')===__FILE__){http_response_code(404);exit;}

// Shared-hosting /tmp is not a trust boundary: use this site's private parent directory.
function public_cache_directory(string $kind): ?string {
 if(!in_array($kind,['search','text'],true))return null;
 $root=dirname(__DIR__,3).'/.ay-public-cache';$directory=$root.'/'.$kind;
 if(is_link($root)||is_link($directory))return null;
 if(!is_dir($directory)&&!@mkdir($directory,0700,true)&&!is_dir($directory))return null;
 @chmod($root,0700);@chmod($directory,0700);return $directory;
}

function write_public_cache(?string $directory,string $file,string $payload): void {
 if(!$directory||strlen($payload)>2097152||is_link($file))return;
 $temp=$directory.'/'.bin2hex(random_bytes(16)).'.tmp';
 if(file_put_contents($temp,$payload,LOCK_EX)!==strlen($payload)){@unlink($temp);return;}
 @chmod($temp,0600);if(!@rename($temp,$file)){@unlink($temp);return;}
 $files=array_values(array_filter(glob($directory.'/*.json')?:[],fn($path)=>!is_link($path)&&preg_match('/^[a-f0-9]{64}\.json$/D',basename($path))));
 usort($files,fn($a,$b)=>(@filemtime($b)?:0)<=>(@filemtime($a)?:0));
 foreach(array_slice($files,64) as $path)@unlink($path);
}
