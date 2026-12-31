<?php
/**
 * Plugin Name: Cor Ardens — PHP memory
 * Description: Raises the WordPress PHP memory limit to 256 MB when the host allows it.
 */
if (!defined('ABSPATH')) {
    exit;
}
$current_limit = wp_convert_hr_to_bytes(ini_get('memory_limit'));
if ($current_limit > 0 && $current_limit < 256 * 1024 * 1024) {
    @ini_set('memory_limit', '256M');
}
unset($current_limit);
