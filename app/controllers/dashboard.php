<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$user = $app->auth();

// Get dashboard data with simpler queries
$today = date('Y-m-d');

// Today's Sales (simpler query)
$today_sales_result = $db->query("SELECT SUM(total_amount) as total FROM sales WHERE DATE(sale_date) = '$today'");
$today_sales = $today_sales_result->fetch_assoc();

// Low Stock Alerts (simpler query)
$low_stock_result = $db->query("SELECT name, current_stock, min_stock FROM products WHERE current_stock < min_stock LIMIT 5");
$low_stock = [];
while ($row = $low_stock_result->fetch_assoc()) {
    $low_stock[] = $row;
}

// Recent Sales (simpler query)
$recent_sales_result = $db->query("
    SELECT p.name, s.quantity, s.unit_price, s.total_amount, s.sale_date 
    FROM sales s
    JOIN products p ON s.product_id = p.product_id
    ORDER BY s.sale_date DESC LIMIT 5
");
$recent_sales = [];
while ($row = $recent_sales_result->fetch_assoc()) {
    $recent_sales[] = $row;
}

// System stats (simpler queries)
$product_count_result = $db->query("SELECT COUNT(*) as count FROM products");
$product_count = $product_count_result->fetch_assoc();

$today_transactions_result = $db->query("SELECT COUNT(*) as count FROM sales WHERE DATE(sale_date) = '$today'");
$today_transactions = $today_transactions_result->fetch_assoc();

$user_count_result = $db->query("SELECT COUNT(*) as count FROM users");
$user_count = $user_count_result->fetch_assoc();

// Weekly cement purchases
$week_start = date('Y-m-d', strtotime('monday this week'));
$cement_result = $db->query("
    SELECT SUM(pu.quantity) as bags, SUM(pu.total_cost) as amount
    FROM purchases pu
    WHERE pu.product_id IN (SELECT product_id FROM products WHERE name LIKE '%cement%')
    AND pu.purchase_date >= '$week_start'
");
$cement_purchases = $cement_result->fetch_assoc();

// Prepare data for view
$stats = [
    'today_sales' => $today_sales['total'] ?? 0,
    'today_transactions' => $today_transactions['count'] ?? 0,
    'total_products' => $product_count['count'] ?? 0,
    'total_users' => $user_count['count'] ?? 0
];

require_once APP_PATH . '/views/dashboard.php';
