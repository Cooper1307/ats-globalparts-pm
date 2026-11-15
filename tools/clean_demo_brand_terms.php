<?php
// 清演示品牌残渣：Woodmart 自带的厨具品牌词（Alessi/Eva Solo/Hay/Vitra 等）。
// 2026-11-16 九项预跑查出：product_brand-sitemap.xml 收了这些词，前台全 404。
// 核实记录：wp_term_relationships 里这些词没有任何商品挂着（count 是导入残留的旧数字），
// 真商品 464 件不受任何影响。只删零引用的 product_brand 词，别的 taxonomy 一律不碰。
// 用法（本地站根目录）：php D:/atslocal/bin/wp-cli.phar --url=http://127.0.0.1:8080 eval-file tools/clean_demo_brand_terms.php
global $wpdb;

$terms = $wpdb->get_results(
    "SELECT t.term_id, t.name, tt.count
     FROM {$wpdb->terms} t
     JOIN {$wpdb->term_taxonomy} tt ON tt.term_id = t.term_id
     WHERE tt.taxonomy = 'product_brand'"
);

$deleted = array();
$skipped = array();
foreach ($terms as $term) {
    $used = (int) $wpdb->get_var( $wpdb->prepare(
        "SELECT COUNT(*) FROM {$wpdb->term_relationships} tr
         JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id
         WHERE tt.taxonomy = 'product_brand' AND tt.term_id = %d",
        $term->term_id
    ) );
    if ($used > 0) {
        $skipped[] = $term->name . "(挂{$used}件商品,保留)";
        continue;
    }
    $result = wp_delete_term( (int) $term->term_id, 'product_brand' );
    if ($result && !is_wp_error($result)) {
        $deleted[] = $term->name;
    } else {
        $skipped[] = $term->name . "(删除失败,保留)";
    }
}

echo "已删零引用演示品牌 " . count($deleted) . " 个: " . implode(', ', $deleted) . "\n";
echo "保留 " . count($skipped) . " 个: " . (implode(', ', $skipped) ?: '无') . "\n";

// 复核：剩余品牌词和它们的关系数
$left = $wpdb->get_results(
    "SELECT t.name FROM {$wpdb->terms} t
     JOIN {$wpdb->term_taxonomy} tt ON tt.term_id = t.term_id
     WHERE tt.taxonomy = 'product_brand'"
);
echo "清理后剩余品牌词: " . (count($left) ? implode(', ', wp_list_pluck($left, 'name')) : '（空）') . "\n";
