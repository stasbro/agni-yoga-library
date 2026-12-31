<div class="article-grid"><?php $articles=new WP_Query(['post_type'=>'post','posts_per_page'=>12]); while($articles->have_posts()):$articles->the_post(); ?>
<article><h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3><p><?php echo esc_html(wp_html_excerpt(wp_strip_all_tags(get_the_content()),260,'…')); ?></p></article>
<?php endwhile; wp_reset_postdata(); ?></div>
