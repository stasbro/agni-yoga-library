<?php
/** Local-only prototype; never include in the live release. */
defined('ABSPATH') || exit;
add_action('wp_enqueue_scripts', static function () {
    if (($_GET['reading-preview'] ?? '') !== '1' ||
        !in_array(wp_parse_url(home_url('/'), PHP_URL_HOST), ['127.0.0.1','localhost'], true)) return;
    $dir = __DIR__ . '/cor-reading-preview/';
    wp_enqueue_style('cor-reading-preview', plugins_url('cor-reading-preview/preview.css', __FILE__), ['cor-reader-ui'], substr(md5_file($dir.'preview.css'),0,10));
    wp_enqueue_script('cor-reading-preview', plugins_url('cor-reading-preview/preview.js', __FILE__), ['cor-ardens'], substr(md5_file($dir.'preview.js'),0,10), true);
});
