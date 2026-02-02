<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

// Get customers with order counts
$customers = $db->fetchAll("
    SELECT c.*, COUNT(o.id) as order_count,
           MAX(o.created_at) as last_order_date
    FROM customers c
    LEFT JOIN orders o ON c.id = o.customer_id
    GROUP BY c.id
    ORDER BY c.name ASC
");

require_once APP_PATH . '/views/customers.php';
?>