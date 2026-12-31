<?php
defined('ABSPATH')||exit;
// Subscription records are private and are never exposed by the library or search APIs.
add_action('init',function(){register_post_type('ayl_subscriber',['labels'=>['name'=>'Подписчики рассылки','singular_name'=>'Подписчик'],'public'=>false,'show_ui'=>true,'show_in_rest'=>false,'supports'=>['title'],'capabilities'=>['edit_posts'=>'manage_options','edit_post'=>'manage_options','read_post'=>'manage_options','delete_post'=>'manage_options','publish_posts'=>'manage_options','edit_others_posts'=>'manage_options','read_private_posts'=>'manage_options','delete_posts'=>'manage_options','create_posts'=>'manage_options'],'menu_icon'=>'dashicons-email']);});
add_action('rest_api_init',function(){
 // Match the REST user's session even when the HTML was cached or rendered for a logged-in editor.
 register_rest_route('agni/v1','/subscribe-token',['methods'=>'POST','permission_callback'=>function($request){
  return ayl_account_origin($request);
 },'callback'=>function(){
  return new WP_REST_Response(['nonce'=>wp_create_nonce('cor-subscribe')],200,['Cache-Control'=>'private, no-store']);
 }]);
 register_rest_route('agni/v1','/subscribe',['methods'=>'POST','permission_callback'=>'ayl_account_origin','callback'=>function($request){
 if(!wp_verify_nonce((string)$request->get_param('nonce'),'cor-subscribe'))return new WP_Error('nonce','Обновите страницу и попробуйте ещё раз.',['status'=>403]);
 $raw=(string)$request->get_param('email');$email=sanitize_email($raw);if(!$email||!is_email($email)||strlen($email)>254)return new WP_Error('email','Проверьте адрес электронной почты.',['status'=>400]);
 $key='cor_newsletter_'.hash('sha256',($_SERVER['REMOTE_ADDR']??'local'));$count=(int)get_transient($key);if($count>=5)return new WP_Error('rate','Попробуйте немного позже.',['status'=>429]);set_transient($key,$count+1,MINUTE_IN_SECONDS);
 global $wpdb;$hash=hash('sha256',strtolower($email));$id=$wpdb->get_var($wpdb->prepare("SELECT post_id FROM $wpdb->postmeta WHERE meta_key='_cor_email_hash' AND meta_value=%s",$hash));
 if($id&&get_post_status($id)==='trash'){wp_untrash_post($id);wp_update_post(['ID'=>$id,'post_status'=>'private']);}
 if(!$id){$id=wp_insert_post(['post_type'=>'ayl_subscriber','post_status'=>'private','post_title'=>$email],true);if(is_wp_error($id))return new WP_Error('save','Не удалось сохранить адрес.',['status'=>500]);update_post_meta($id,'_cor_email_hash',$hash);update_post_meta($id,'_cor_subscribed_at',gmdate('c'));}return ['ok'=>true];
}]);});
