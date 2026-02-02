<?php
// Use simple database class
require_once __DIR__ . '/../Core/DatabaseSimple.php';
use App\Core\DatabaseSimple;

// Start session if not started
if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

// Check if logged in
if (!isset($_SESSION['logged_in']) || !$_SESSION['logged_in']) {
    header('Location: /construction_ms/public/');
    exit;
}

$db = DatabaseSimple::getInstance();
$user = $_SESSION['username'];

// Get dashboard data
$today = date('Y-m-d');

// Today's Sales
$today_sales = $db->getRow("SELECT SUM(total_amount) as total FROM sales WHERE DATE(sale_date) = '$today'");

// Low Stock Alerts
$low_stock = $db->getAll("SELECT name, current_stock, min_stock FROM products WHERE current_stock < min_stock LIMIT 5");

// Recent Sales
$recent_sales = $db->getAll("
    SELECT p.name, s.quantity, s.unit_price, s.total_amount, s.sale_date 
    FROM sales s
    JOIN products p ON s.product_id = p.product_id
    ORDER BY s.sale_date DESC LIMIT 5
");

// Stats
$product_count = $db->getRow("SELECT COUNT(*) as count FROM products");
$today_transactions = $db->getRow("SELECT COUNT(*) as count FROM sales WHERE DATE(sale_date) = '$today'");
$user_count = $db->getRow("SELECT COUNT(*) as count FROM users");

// Prepare data
$stats = [
    'today_sales' => $today_sales['total'] ?? 0,
    'today_transactions' => $today_transactions['count'] ?? 0,
    'total_products' => $product_count['count'] ?? 0,
    'total_users' => $user_count['count'] ?? 0
];

// Include view
require_once __DIR__ . '/../../app/views/dashboard.php';
