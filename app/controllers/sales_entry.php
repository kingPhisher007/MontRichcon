<?php
use App\Core\App;
use App\Core\Database;
$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();
$user = $app->auth();
$error = '';
$success = '';
// Check if fulfilled_quantity column exists
$column_check = $db->fetchOne("SHOW COLUMNS FROM orders LIKE 'fulfilled_quantity'");
$has_fulfilled = !empty($column_check);
// Get pending orders with product info
$orders = $db->fetchAll("
    SELECT o.id as order_id, o.customer_id, o.product_id, o.quantity as order_quantity,
    o.status, o.created_at as order_date, c.name as customer_name,
    p.name as product_name, p.price_per_unit, p.current_stock,
    " . ($has_fulfilled ? "o.fulfilled_quantity" : "0 as fulfilled_quantity") . "
    FROM orders o
    JOIN customers c ON o.customer_id = c.id
    JOIN products p ON o.product_id = p.product_id
    WHERE o.status = 'pending'
    ORDER BY o.created_at ASC
");
// Handle sale
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        $order_id = (int)$_POST['order_id'];
        $quantity = (int)$_POST['quantity'];
        if ($quantity <= 0) {
            throw new Exception("Quantity must be positive");
        }
        // Get order details
        $order = $db->fetchOne("
            SELECT o.*, p.price_per_unit, p.current_stock,
            " . ($has_fulfilled ? "o.fulfilled_quantity" : "0 as fulfilled_quantity") . "
            FROM orders o
            JOIN products p ON o.product_id = p.product_id
            WHERE o.id = ?
        ", [$order_id]);
        if (!$order) {
            throw new Exception("Order not found");
        }
        // Check stock
        if ($order['current_stock'] < $quantity) {
            throw new Exception("Insufficient stock. Available: {$order['current_stock']}");
        }
        // Check remaining quantity
        $remaining = $order['order_quantity'] - $order['fulfilled_quantity'];
        if ($quantity > $remaining) {
            throw new Exception("Sale quantity exceeds remaining order quantity. Remaining: $remaining");
        }
        $unit_price = $order['price_per_unit'];
        $total_amount = $unit_price * $quantity;
        // Start transaction
        $db->beginTransaction();
        try {
            // Record sale
            $db->insert('sales', [
                'order_id' => $order_id,
                'product_id' => $order['product_id'],
                'quantity' => $quantity,
                'unit_price' => $unit_price,
                'total_amount' => $total_amount,
                'recorded_by' => $user['id'],
                'sale_date' => date('Y-m-d H:i:s')
            ]);
            // Update inventory
            $db->query("
                UPDATE products
                SET current_stock = current_stock - ?
                WHERE product_id = ?
            ", [$quantity, $order['product_id']]);
            // Update order
            $new_fulfilled = $order['fulfilled_quantity'] + $quantity;
            $new_status = ($new_fulfilled >= $order['order_quantity']) ? 'delivered' : 'pending';
            $update_data = [
                'status' => $new_status,
                'updated_at' => date('Y-m-d H:i:s')
            ];
            if ($has_fulfilled) {
                $update_data['fulfilled_quantity'] = $new_fulfilled;
            }
            $db->update('orders', $update_data, 'id = ?', [$order_id]);
            // Commit
            $db->commit();
            $success = "Sale recorded! Total: GH₵ " . number_format($total_amount, 2);
            if ($new_status === 'delivered') {
                $success .= " - Order #$order_id fully delivered!";
            }
        } catch (Exception $e) {
            $db->rollback();
            throw $e;
        }
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}
require_once APP_PATH . '/views/sales_entry.php';
?>
