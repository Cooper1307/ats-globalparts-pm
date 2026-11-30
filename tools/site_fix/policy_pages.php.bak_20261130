<?php
/**
 * 建五份对外政策页（英文，面向海外 B 端买家）。
 * 用法：php wp-cli.phar eval-file policy_pages.php [dry|real] --path=... --allow-root --user=1
 *
 * 口径来自 公司主体信息_脱敏版.md：品牌名、官方邮箱、WhatsApp、英文地址。
 * 涉及商业承诺（期限、费用、责任归属）一律标 [TO BE CONFIRMED]，不代客户决定。
 * 禁用绝对化表述（100% compatible / guaranteed / zero risk / fully tested）。
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) { fwrite(STDERR, "模式只能是 dry 或 real\n"); exit(2); }

$TODO = '<p style="color:#b00"><strong>[TO BE CONFIRMED BY ATS — fill in before going live]</strong></p>';
$contact = '<p><strong>Contact</strong><br>Email: <a href="mailto:maxtan@atstrading.cn">maxtan@atstrading.cn</a><br>'
    . 'WhatsApp: +86 152 8265 1307<br>'
    . 'Address: Room 2, 9th Floor, Building 5, Plot B, Shimao Shili Xinghe, No.27 Zuoling Avenue, '
    . 'East Lake High-tech Development Zone, Wuhan City, Hubei Province, P.R.China</p>';
$foot = '<p><em>Last updated: 10 November 2026. This page is a draft pending ATS review of the marked items.</em></p>';

$pages = array(
    'terms-conditions' => array(
        'title' => 'Terms & Conditions',
        'body' => '<h2>1. About us</h2><p>ATS INTERNATIONAL TRADING supplies forklift trucks, pallet trucks and replacement parts to business customers. '
            . 'Product information on this site is provided for reference; please confirm fitment and specifications with us before placing an order.</p>'
            . '<h2>2. Quotations and orders</h2><p>Prices shown are indicative. A formal quotation, including unit price, quantity, incoterms and validity period, '
            . 'will be issued for each enquiry. An order is accepted only after we confirm it in writing.</p>'
            . $TODO . '<p><em>To confirm: quotation validity, minimum order quantity, accepted payment methods, order cancellation terms.</em></p>'
            . '<h2>3. Product fitment</h2><p>Compatibility information is based on the data available to us. Please check part numbers, dimensions and photos '
            . 'against your equipment before ordering. We are happy to provide additional measurements or photos on request.</p>'
            . '<h2>4. Liability</h2>' . $TODO
            . '<p><em>To confirm: scope and limit of liability, force majeure, governing law and dispute resolution.</em></p>'
            . '<h2>5. Contact</h2>' . $contact . $foot,
    ),
    'shipping-delivery' => array(
        'title' => 'Shipping & Delivery',
        'body' => '<h2>Lead time</h2><p>Lead time depends on stock availability, order quantity and destination. '
            . 'We will state the estimated production and dispatch time in your quotation.</p>'
            . $TODO . '<p><em>To confirm: standard lead time, in-stock vs made-to-order split, cut-off times.</em></p>'
            . '<h2>Shipping methods and cost</h2><p>We ship by sea, air or express courier. Freight, insurance, duties and destination charges are quoted separately '
            . 'based on incoterms agreed for each order.</p>'
            . $TODO . '<p><em>To confirm: default incoterms, who pays duties, whether insurance is included.</em></p>'
            . '<h2>Tracking and receiving</h2><p>A tracking number or bill of lading is provided once the goods are dispatched. '
            . 'Please inspect packages on arrival and report any visible damage to the carrier and to us promptly.</p>'
            . '<h2>Contact</h2>' . $contact . $foot,
    ),
    'returns-warranty' => array(
        'title' => 'Returns & Warranty',
        'body' => '<h2>Returns</h2><p>Please contact us before returning any goods so we can confirm the process and issue a return authorisation. '
            . 'Custom-made and special-order items may not be returnable.</p>'
            . $TODO . '<p><em>To confirm: return window (days), condition requirements, who pays return freight, refund timing.</em></p>'
            . '<h2>Warranty</h2><p>Warranty terms are stated in the quotation for each product category. '
            . 'Claims should include the order number, part number, photos and a description of the issue.</p>'
            . $TODO . '<p><em>To confirm: warranty period, coverage exclusions, remedy (replacement / credit / repair).</em></p>'
            . '<h2>Damaged or incorrect goods</h2><p>If goods arrive damaged or do not match the order, contact us with photos and we will review the case with you.</p>'
            . '<h2>Contact</h2>' . $contact . $foot,
    ),
    'privacy-policy' => array(
        'title' => 'Privacy Policy',
        'body' => '<h2>What we collect</h2><p>When you enquire or place an order we collect the business contact details and delivery information you provide, '
            . 'such as company name, name, email, phone, address and order details.</p>'
            . '<h2>How we use it</h2><p>We use this information to reply to enquiries, prepare quotations, process orders, arrange shipping and provide after-sales support. '
            . 'We do not sell your information.</p>'
            . '<h2>Cookies and analytics</h2><p>This site may use cookies to keep the shop working and to understand how the site is used.</p>'
            . $TODO . '<p><em>To confirm: cookie consent banner, analytics provider, retention period, data subject rights contact.</em></p>'
            . '<h2>Data retention and your rights</h2><p>You may ask us to access, correct or delete your personal information by emailing us.</p>'
            . '<h2>Contact</h2>' . $contact . $foot,
    ),
    'contact-us' => array(
        'title' => 'Contact Us',
        'body' => '<h2>Request a quote</h2><p>Send us the part number, quantity and a photo or drawing of the part you need. '
            . 'We will reply with availability, price and lead time.</p>'
            . $contact
            . '<h2>Business hours</h2>' . $TODO
            . '<p><em>To confirm: office hours, time zone, expected reply time.</em></p>'
            . '<h2>Company</h2><p>ATS INTERNATIONAL TRADING<br>Wuhan, Hubei, P.R.China<br>'
            . 'Company website: <a href="https://www.atstrading.cn">www.atstrading.cn</a></p>' . $foot,
    ),
);

foreach ($pages as $slug => $p) {
    $existing = get_page_by_path($slug, OBJECT, 'page');
    if ($mode === 'dry') {
        echo "DRY $slug : " . ($existing ? "EXISTS id={$existing->ID} status={$existing->post_status}" : 'NEW') . "\n";
        continue;
    }
    $data = array(
        'post_title'   => $p['title'],
        'post_name'    => $slug,
        'post_content' => $p['body'],
        'post_type'    => 'page',
        'post_status'  => 'draft',
        'post_author'  => 1,
    );
    if ($existing) {
        $data['ID'] = $existing->ID;
        // 原联系页是已发布且挂在菜单上，保留发布状态；其余保留草稿
        $data['post_status'] = ($slug === 'contact-us' && $existing->post_status === 'publish')
            ? 'publish' : 'draft';
        wp_update_post($data);
        echo "UPDATED $slug id={$existing->ID} status={$data['post_status']}\n";
    } else {
        $id = wp_insert_post($data);
        echo "CREATED $slug id=$id (草稿)\n";
    }
}
if ($mode === 'real') echo "DONE — 联系页已发布、其余保持草稿，待 Max 确认 [TO BE CONFIRMED] 项后再发布\n";
