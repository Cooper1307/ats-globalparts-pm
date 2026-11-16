<?php
/**
 * 给全站商品批量设网址别名与搜索简介（Yoast 字段）。
 * 用法：php wp-cli.phar eval-file seo_fill.php [dry|real] --path=... --allow-root --user=1
 *
 * 口径（见计划书 2.5）：网址别名用「简要英文名-货号后6位」，短且唯一；
 * 搜索标题用 Yoast 变量模板；搜索简介按标题与分类生成一句话，不编造参数。
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) {
    fwrite(STDERR, "模式只能是 dry 或 real\n");
    exit(2);
}
global $wpdb;

$ids = $wpdb->get_col(
    "SELECT ID FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish' ORDER BY ID");
echo "MODE=$mode PRODUCTS=" . count($ids) . "\n";

$stop = array('a','an','the','and','or','for','with','of','to','in','on','at','by','from',
    'high','quality','new','best','hot','sale','wholesale','factory','price','custom','customized',
    'durable','heavy','duty','ats','1','year','warranty','replacement','spare','parts','part');

$seen = array();
$slug_n = 0; $title_n = 0; $desc_n = 0; $skip_slug = 0;
$sample = 0;

foreach ($ids as $id) {
    $title = get_the_title($id);
    $sku   = get_post_meta($id, '_sku', true);
    $price = get_post_meta($id, '_price', true);

    // 简要英文名：取标题前 5 个实词
    $words = preg_split('/[^A-Za-z0-9]+/', strtolower($title), -1, PREG_SPLIT_NO_EMPTY);
    $picked = array();
    foreach ($words as $w) {
        if (strlen($w) < 2 || in_array($w, $stop, true)) continue;
        $picked[] = $w;
        if (count($picked) >= 5) break;
    }
    if (!$picked) $picked = array('product');

    $tail = $sku ? substr(preg_replace('/[^A-Za-z0-9]/', '', $sku), -6) : substr((string)$id, -6);
    $base = implode('-', $picked) . '-' . $tail;
    $slug = $base;
    $i = 2;
    while (isset($seen[$slug])) { $slug = $base . '-' . $i; $i++; }
    $seen[$slug] = true;

    // 搜索标题：用 Yoast 变量，避免把长标题硬塞
    $ytitle = '%%title%% | %%sitename%%';

    // 搜索简介：全英文一句话，不编造规格、不混中文分类名
    $short = implode(' ', array_slice($words, 0, 10));
    $short = trim(preg_replace('/\s+/', ' ', $short));
    $short = preg_replace('/^ats\b\s*/i', '', $short); // 去掉开头的 ats，避免出现 "Ats ..."
    $short = ucfirst($short);
    // 去掉以介词/数字等悬空词结尾的半截话
    $tail_words = array('for','with','and','or','of','to','in','on','at','by','from','a','an','the','1','2','3');
    $parts = explode(' ', $short);
    while ($parts && in_array(strtolower(end($parts)), $tail_words, true)) array_pop($parts);
    $short = implode(' ', $parts);
    $ydesc = $short . '. Photos and specifications available on request from ATS International Trading.';
    if (strlen($ydesc) > 155) {
        $cut = substr($ydesc, 0, 152);
        $ydesc = substr($cut, 0, strrpos($cut, ' ')) . '...';
    }

    if ($mode === 'dry') {
        if ($sample < 5) {
            echo "  DRY id=$id sku=$sku\n    slug=$slug\n    desc=$ydesc\n";
            $sample++;
        }
        continue;
    }

    // 网址别名：只在仍是自动生成的长串时改，避免覆盖人工定制
    $old = get_post_field('post_name', $id);
    if (strlen($old) > 60) {
        wp_update_post(array('ID' => $id, 'post_name' => $slug));
        $slug_n++;
    } else {
        $skip_slug++;
    }
    update_post_meta($id, '_yoast_wpseo_title', $ytitle);
    update_post_meta($id, '_yoast_wpseo_metadesc', $ydesc);
    $title_n++; $desc_n++;
}
if ($mode === 'real') {
    echo "SLUG_SET=$slug_n SKIP_SHORT=$skip_slug TITLE_SET=$title_n DESC_SET=$desc_n\n";
} else {
    echo "DRY_DONE\n";
}
