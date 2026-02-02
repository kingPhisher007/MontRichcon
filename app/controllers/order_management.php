<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$error = '';
$success = $_GET['success'] ?? '';

// Get data for dropdowns
$products = $db->fetchAll("SELECT product_id, name FROM products ORDER BY name");
$customers = $db->fetchAll("SELECT id, name FROM customers ORDER BY name");

// Handle updates
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['update_order'])) {
    try {
        $order_id = (int)$_POST['order_id'];
        $product_id = (int)$_POST['product_id'];
        $quantity = (int)$_POST['quantity'];
        $customer_id = (int)$_POST['customer_id'];
        $status = $_POST['status'];
        
        if ($quantity <= 0) {
            throw new Exception("Quantity must be positive");
        }
        
        $db->update('orders', [
            'product_id' => $product_id,
            'quantity' => $quantity,
            'customer_id' => $customer_id,
            'status' => $status,
            'updated_at' => date('Y-m-d H:i:s')
        ], 'id = ?', [$order_id]);
        
        $success = 'Order updated successfully';
        
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}

// Get all orders
$orders = $db->fetchAll("
    SELECT o.*, p.name as product_name, c.name as customer_name 
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    JOIN customers c ON o.customer_id = c.id
    ORDER BY o.created_at DESC
");

require_once APP_PATH . '/views/order_management.php';
?>