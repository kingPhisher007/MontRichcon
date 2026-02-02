<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$error = '';
$success = '';

// Get products
$products = $db->fetchAll("
    SELECT product_id, name, current_stock, price_per_unit 
    FROM products 
    ORDER BY name
");

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        $product_id = (int)$_POST['product_id'];
        $quantity = (int)$_POST['quantity'];
        $customer_name = trim($_POST['customer_name']);
        $telephone = trim($_POST['telephone']);
        $destination = trim($_POST['destination'] ?? '');
        
        // Validate
        if ($quantity <= 0) throw new Exception("Quantity must be positive");
        if (empty($customer_name)) throw new Exception("Customer name required");
        if (!preg_match('/^[0-9]{10,15}$/', $telephone)) {
            throw new Exception("Invalid phone number");
        }
        
        // Start transaction
        $db->beginTransaction();
        
        try {
            // Find or create customer
            $customer = $db->fetchOne("SELECT id FROM customers WHERE telephone = ?", [$telephone]);
            
            if ($customer) {
                $customer_id = $customer['id'];
                // Update customer info
                $db->update('customers', 
                    ['name' => $customer_name, 'destination' => $destination],
                    'id = ?', 
                    [$customer_id]
                );
            } else {
                $customer_id = $db->insert('customers', [
                    'name' => $customer_name,
                    'telephone' => $telephone,
                    'destination' => $destination
                ]);
            }
            
            // Create order
            $order_id = $db->insert('orders', [
                'product_id' => $product_id,
                'quantity' => $quantity,
                'customer_id' => $customer_id,
                'status' => 'pending'
            ]);
            
            $db->commit();
            $success = "Order #$order_id created successfully!";
            
        } catch (Exception $e) {
            $db->rollback();
            throw $e;
        }
        
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}

require_once APP_PATH . '/views/order_entry.php';
?>