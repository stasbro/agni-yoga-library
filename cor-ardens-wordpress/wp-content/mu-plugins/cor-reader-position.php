<?php
/** Local evaluation of the reader improvements, independent of the stage 3 demo. */
defined('ABSPATH') || exit;
add_action('wp_enqueue_scripts', static function () {
    if (!in_array(wp_parse_url(home_url('/'), PHP_URL_HOST), ['127.0.0.1','localhost'], true) ||
        ($_GET['reading-preview'] ?? '') === '1') return;
    $dir = __DIR__ . '/cor-reader-position/';
    wp_enqueue_style('cor-reader-position', plugins_url('cor-reader-position/reader.css', __FILE__), ['cor-reader-ui'], substr(md5_file($dir.'reader.css'),0,10));
    wp_enqueue_script('cor-reader-position', plugins_url('cor-reader-position/reader.js', __FILE__), ['cor-ardens'], substr(md5_file($dir.'reader.js'),0,10), true);
});
