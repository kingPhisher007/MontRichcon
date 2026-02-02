<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

// Handle actions
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (isset($_POST['delete_id'])) {
        $id = (int)$_POST['delete_id'];
        $db->query("DELETE FROM products WHERE product_id = ?", [$id]);
        $_SESSION['message'] = 'Product deleted successfully';
        header('Location: /construction_ms/public/inventory');
        exit;
    }
}

// Get all products
$products = $db->fetchAll("
    SELECT p.*, 
           CASE 
               WHEN p.current_stock < p.min_stock THEN 'low'
               WHEN p.current_stock <= p.min_stock * 2 THEN 'warning'
               ELSE 'good'
           END as stock_status
    FROM products p
    ORDER BY p.name
");

require_once APP_PATH . '/views/inventory.php';
?>