<?php
/**
 * Plugin Name: Jollibee Order Complaints
 * Description: Lets a signed-in customer complain about an item in their own WooCommerce order.
 * Version: 0.1.1
 * Requires Plugins: woocommerce
 */

defined('ABSPATH') || exit;

add_action('wp_enqueue_scripts', function () {
    wp_enqueue_style(
        'jollibee-complaints',
        plugins_url('assets/complaints.css', __FILE__),
        [],
        '0.1.1'
    );
});

add_action('admin_menu', function () {
    add_options_page('Jollibee Complaints', 'Jollibee Complaints', 'manage_options', 'jollibee-complaints', function () {
        if (!current_user_can('manage_options')) {
            return;
        }
        echo '<div class="wrap"><h1>Jollibee Complaints</h1><form method="post" action="options.php">';
        settings_fields('jollibee_complaints');
        echo '<p><label for="jollibee_complaints_webhook">n8n production webhook URL</label></p>';
        echo '<input id="jollibee_complaints_webhook" name="jollibee_complaints_webhook" type="url" class="regular-text" value="' . esc_attr(get_option('jollibee_complaints_webhook', '')) . '" />';
        submit_button();
        echo '</form></div>';
    });
});

add_action('admin_init', function () {
    register_setting('jollibee_complaints', 'jollibee_complaints_webhook', [
        'type' => 'string',
        'sanitize_callback' => 'esc_url_raw',
        'default' => '',
    ]);
});

add_action('woocommerce_order_details_after_order_table', function ($order) {
    if (!is_user_logged_in() || !$order instanceof WC_Order || (int) $order->get_customer_id() !== get_current_user_id()) {
        return;
    }
    if (!in_array($order->get_status(), ['processing', 'completed'], true)) {
        return;
    }

    $result = isset($_GET['jollibee_complaint']) ? sanitize_key(wp_unslash($_GET['jollibee_complaint'])) : '';
    if ($result === 'sent') {
        wc_print_notice('Khiếu nại đã được gửi tới bộ phận chăm sóc khách hàng.', 'success');
    } elseif ($result === 'error') {
        wc_print_notice('Chưa gửi được khiếu nại. Vui lòng thử lại.', 'error');
    }

    echo '<section class="jollibee-complaint" aria-labelledby="jollibee-complaint-title">';
    echo '<div class="jollibee-complaint__intro"><h2 id="jollibee-complaint-title">Khiếu nại đơn hàng</h2>';
    echo '<p>Chọn món trong đơn và mô tả vấn đề để bộ phận chăm sóc khách hàng hỗ trợ.</p></div>';
    echo '<form class="jollibee-complaint__form" method="post" action="' . esc_url(admin_url('admin-post.php')) . '">';
    echo '<input type="hidden" name="action" value="jollibee_submit_complaint" />';
    echo '<input type="hidden" name="order_id" value="' . esc_attr($order->get_id()) . '" />';
    wp_nonce_field('jollibee_complaint_' . $order->get_id());
    echo '<div class="jollibee-complaint__field"><label for="jollibee-complaint-item">Món cần phản ánh</label>';
    echo '<select id="jollibee-complaint-item" name="order_item_id" required><option value="">Chọn món trong đơn</option>';
    foreach ($order->get_items('line_item') as $item_id => $item) {
        echo '<option value="' . esc_attr($item_id) . '">' . esc_html($item->get_name()) . '</option>';
    }
    echo '</select></div>';
    echo '<div class="jollibee-complaint__field"><label for="jollibee-complaint-type">Vấn đề</label>';
    echo '<select id="jollibee-complaint-type" name="issue_type" required>';
    foreach (['missing' => 'Thiếu món', 'wrong' => 'Sai món', 'quality' => 'Chất lượng món', 'delivery' => 'Giao hàng', 'other' => 'Khác'] as $value => $label) {
        echo '<option value="' . esc_attr($value) . '">' . esc_html($label) . '</option>';
    }
    echo '</select></div>';
    echo '<div class="jollibee-complaint__field jollibee-complaint__field--wide">';
    echo '<label for="jollibee-complaint-description">Nội dung khiếu nại</label>';
    echo '<textarea id="jollibee-complaint-description" name="description" rows="5" required maxlength="2000" placeholder="Ví dụ: Đơn hàng thiếu một phần gà..."></textarea>';
    echo '<small>Mô tả cụ thể để nhân viên hỗ trợ nhanh hơn.</small></div>';
    echo '<div class="jollibee-complaint__actions"><button type="submit" class="button alt jollibee-complaint__submit">Gửi khiếu nại</button></div>';
    echo '</form></section>';
}, 20);

add_action('admin_post_jollibee_submit_complaint', function () {
    $order_id = isset($_POST['order_id']) ? absint($_POST['order_id']) : 0;
    $order = wc_get_order($order_id);
    if (!$order || !is_user_logged_in() || (int) $order->get_customer_id() !== get_current_user_id()) {
        wp_die('Bạn không có quyền gửi khiếu nại cho đơn này.', 'Forbidden', ['response' => 403]);
    }
    check_admin_referer('jollibee_complaint_' . $order_id);
    $return_url = $order->get_view_order_url();
    $item_id = isset($_POST['order_item_id']) ? absint($_POST['order_item_id']) : 0;
    $item = $order->get_item($item_id);
    $type = isset($_POST['issue_type']) ? sanitize_key(wp_unslash($_POST['issue_type'])) : '';
    $description = isset($_POST['description']) ? trim(sanitize_textarea_field(wp_unslash($_POST['description']))) : '';
    $allowed_types = ['missing', 'wrong', 'quality', 'delivery', 'other'];
    $url = get_option('jollibee_complaints_webhook', '');

    if (!in_array($order->get_status(), ['processing', 'completed'], true)
        || !($item instanceof WC_Order_Item_Product) || !in_array($type, $allowed_types, true)
        || $description === '' || !$url) {
        wp_safe_redirect(add_query_arg('jollibee_complaint', 'error', $return_url));
        exit;
    }

    $product = $item->get_product();
    $body = [
        'request_id' => wp_generate_uuid4(),
        'order_id' => $order->get_id(),
        'order_number' => $order->get_order_number(),
        'billing_email' => $order->get_billing_email(),
        'order_item_id' => $item_id,
        'sku' => $product ? $product->get_sku() : '',
        'issue_type' => $type,
        'description' => $description,
    ];
    $response = wp_remote_post($url, [
        'headers' => ['Content-Type' => 'application/json'],
        'body' => wp_json_encode($body),
        'timeout' => 15,
    ]);
    $sent = !is_wp_error($response) && wp_remote_retrieve_response_code($response) >= 200
        && wp_remote_retrieve_response_code($response) < 300;
    wp_safe_redirect(add_query_arg('jollibee_complaint', $sent ? 'sent' : 'error', $return_url));
    exit;
});
