<?php
/**
 * 用 WooCommerce 核心自带的 CSV 导入器导入商品（命令行，不点后台）。
 *
 * 用法（wp eval-file 调用，额外参数在 $args）：
 *   php wp-cli.phar eval-file wc_csv_import.php <csv路径> <模式> --path=... --allow-root --user=1
 *   模式：dry  只解析不写入
 *        real  正式写入
 *
 * 关键点：
 *  1. 必须显式传 mapping，否则列名对不上、字段全落空
 *  2. 必须切管理员身份，否则分类建不上、图片附件受限
 *  3. 自定义自查列映射成空字符串，让导入器跳过
 *  4. update_existing = false，撞上现有 SKU 只跳过、绝不覆盖
 */

$csv = '';
if ( isset( $args[0] ) ) { $csv = $args[0]; }
elseif ( isset( $argv[1] ) ) { $csv = $argv[1]; }
$mode = isset( $args[1] ) ? $args[1] : 'dry';

if ( $csv === '' || ! file_exists( $csv ) ) {
    fwrite( STDERR, "CSV 参数缺失或文件不存在: [$csv]\n" );
    exit( 2 );
}
if ( ! in_array( $mode, array( 'dry', 'real' ), true ) ) {
    fwrite( STDERR, "模式只能是 dry 或 real，收到: $mode\n" );
    exit( 2 );
}

// 分类与附件需要管理员权限
wp_set_current_user( 1 );

// 本机代理软件把外网域名全解析到 198.18.0.168（保留网段），
// WordPress 的 wp_http_validate_url() 会判定为内网地址并拒绝远程图片下载。
// 只对本次命令行导入放行外部主机；不改站点配置、不写进主题或 wp-config。
add_filter( 'http_request_host_is_external', '__return_true' );

// 导入器类在后台流程里才自动加载，命令行要自己引入父类与子类
if ( ! class_exists( 'WC_Product_Importer' ) ) {
    include_once WC_ABSPATH . 'includes/import/abstract-wc-product-importer.php';
}
if ( ! class_exists( 'WC_Product_CSV_Importer' ) ) {
    include_once WC_ABSPATH . 'includes/import/class-wc-product-csv-importer.php';
}
if ( ! class_exists( 'WC_Product_CSV_Importer' ) ) {
    fwrite( STDERR, "WC_Product_CSV_Importer 加载失败\n" );
    exit( 3 );
}

// 官方列名 -> 导入器内部键。三个自查列映射为空，让 set_parsed_data 跳过。
$mapping = array(
    'Type'                    => 'type',
    'SKU'                     => 'sku',
    'Name'                    => 'name',
    'Published'               => 'published',
    'Is featured?'            => 'featured',
    'Visibility in catalog'   => 'catalog_visibility',
    'Short description'       => 'short_description',
    'Description'             => 'description',
    'Regular price'           => 'regular_price',
    'Sale price'              => 'sale_price',
    'Categories'              => 'category_ids',
    'Tags'                    => 'tag_ids',
    'Images'                  => 'images',
    'Position'                => 'menu_order',
    'In stock?'               => 'stock_status',
    'Stock'                   => 'stock_quantity',
    'Backorders allowed?'     => 'backorders',
    'Attribute 1 name'        => 'attributes:name1',
    'Attribute 1 value(s)'    => 'attributes:value1',
    'Attribute 1 visible'     => 'attributes:visible1',
    'Attribute 1 global'      => 'attributes:taxonomy1',
    'Attribute 2 name'        => 'attributes:name2',
    'Attribute 2 value(s)'    => 'attributes:value2',
    'Attribute 2 visible'     => 'attributes:visible2',
    'Attribute 2 global'      => 'attributes:taxonomy2',
    'Attribute 3 name'        => 'attributes:name3',
    'Attribute 3 value(s)'    => 'attributes:value3',
    'Attribute 3 visible'     => 'attributes:visible3',
    'Attribute 3 global'      => 'attributes:taxonomy3',
    // 自查列全部映射为空，让 set_parsed_data 的 empty($mapped_keys[$id]) 跳过
    '来源商品ID'               => '',
    '原始标题'                 => '',
    '批发首档价'               => '',
    '零售系数'                 => '',
    '所属批次'                 => '',
    '缺失项'                   => '',
);

$params = array(
    'mapping'         => $mapping,
    'parse'           => true,
    'update_existing' => false,
    'delimiter'       => ',',
    'lines'           => -1,
    'prevent_timeouts' => false,
);

$importer = new WC_Product_CSV_Importer( $csv, $params );
$parsed   = $importer->get_parsed_data();

echo "MODE\t" . $mode . "\n";
echo "PARSED_ROWS\t" . count( $parsed ) . "\n";

if ( $mode === 'dry' ) {
    echo "--- 解析抽样（前 3 行）---\n";
    foreach ( array_slice( $parsed, 0, 3 ) as $i => $row ) {
        // 解析后图片键是 raw_image_id / raw_gallery_image_ids，不是 images
        $img_main = isset( $row['raw_image_id'] ) ? $row['raw_image_id'] : '';
        $img_gal  = isset( $row['raw_gallery_image_ids'] ) ? $row['raw_gallery_image_ids'] : '';
        $gal_n    = is_array( $img_gal ) ? count( $img_gal ) : ( $img_gal ? count( explode( ',', (string) $img_gal ) ) : 0 );
        $cats = isset( $row['category_ids'] ) ? ( is_array( $row['category_ids'] ) ? implode( '|', $row['category_ids'] ) : $row['category_ids'] ) : '';
        echo "ROW\t" . ( $i + 1 )
            . "\tSKU=" . ( isset( $row['sku'] ) ? $row['sku'] : '' )
            . "\tNAME=" . mb_substr( isset( $row['name'] ) ? $row['name'] : '', 0, 40 )
            . "\tPRICE=" . ( isset( $row['regular_price'] ) ? $row['regular_price'] : '' )
            . "\tMAINIMG=" . ( $img_main ? 'yes' : 'NO' )
            . "\tGALLERY=" . $gal_n
            . "\tCATS=" . $cats
            . "\tTYPE=" . ( isset( $row['type'] ) ? $row['type'] : 'MISSING' )
            . "\tSTOCK=" . ( isset( $row['stock_status'] ) ? $row['stock_status'] : 'MISSING' )
            . "\n";
    }
    echo "RAW_KEYS\t" . implode( ',', $importer->get_raw_keys() ) . "\n";
    // 检查自查列有没有漏进商品数据
    $leaked = 0;
    foreach ( $parsed as $row ) {
        foreach ( array( '来源商品ID', '原始标题', '批发首档价', '零售系数', '所属批次', '缺失项' ) as $bad ) {
            if ( array_key_exists( $bad, $row ) ) { $leaked++; }
        }
    }
    echo "CUSTOM_COL_LEAKED\t" . $leaked . "\n";
    $bad_type = 0;
    $bad_stock = 0;
    foreach ( $parsed as $row ) {
        if ( ! isset( $row['type'] ) || $row['type'] !== 'simple' ) { $bad_type++; }
        if ( ! isset( $row['stock_status'] ) || ! $row['stock_status'] ) { $bad_stock++; }
    }
    echo "TYPE_NOT_SIMPLE\t" . $bad_type . "\n";
    echo "STOCK_NOT_INSTOCK\t" . $bad_stock . "\n";
    exit( 0 );
}

// 正式写入：重新构造，parse=false 让 import() 自己解析并写库
$importer = new WC_Product_CSV_Importer( $csv, array_merge( $params, array( 'parse' => true ) ) );
$result   = $importer->import();

echo "IMPORTED\t" . count( $result['imported'] ) . "\n";
echo "UPDATED\t" . count( $result['updated'] ) . "\n";
echo "SKIPPED\t" . count( $result['skipped'] ) . "\n";
echo "FAILED\t" . count( $result['failed'] ) . "\n";

foreach ( $result['imported'] as $item ) {
    $pid = is_object( $item ) && method_exists( $item, 'get_id' ) ? $item->get_id() : 0;
    $sku = is_object( $item ) && method_exists( $item, 'get_sku' ) ? $item->get_sku() : '';
    $img = 0;
    $gal = 0;
    if ( $pid ) {
        $img = (int) get_post_meta( $pid, '_thumbnail_id', true ) ? 1 : 0;
        $g   = get_post_meta( $pid, '_product_image_gallery', true );
        $gal = $g ? count( explode( ',', $g ) ) : 0;
    }
    echo "OK\t$pid\t$sku\tmain=$img\tgallery=$gal\n";
}
foreach ( $result['failed'] as $e ) {
    echo "FAIL\t" . ( is_wp_error( $e ) ? $e->get_error_message() : print_r( $e, true ) ) . "\n";
}
foreach ( $result['skipped'] as $e ) {
    echo "SKIP\t" . ( is_wp_error( $e ) ? $e->get_error_message() : print_r( $e, true ) ) . "\n";
}
