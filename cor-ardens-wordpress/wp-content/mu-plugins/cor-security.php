<?php
/**
 * Plugin Name: Cor Ardens — защита сайта
 * Description: Ограничения редактора файлов и вывода ошибок на публичном сайте.
 */
defined('ABSPATH') || exit;
if (!defined('DISALLOW_FILE_EDIT')) define('DISALLOW_FILE_EDIT', true);
if (wp_get_environment_type() === 'production') {
    ini_set('display_errors', '0');
}
add_action('send_headers', static function () {
    if (headers_sent()) return;
    send_nosniff_header();
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header('X-Frame-Options: SAMEORIGIN');
});
