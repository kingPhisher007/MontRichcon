<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$error = '';
$success = '';

// Get products
$products = $db->fetchAll("SELECT product_id, name, current_stock, unit FROM products ORDER BY name");

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        $product_id = (int)$_POST['product_id'];
        $quantity = (int)$_POST['quantity'];
        $unit_price = (float)$_POST['unit_price'];
        
        if ($quantity <= 0) throw new Exception("Quantity must be positive");
        if ($unit_price <= 0) throw new Exception("Unit price must be positive");
        
        // Get or create default supplier
        $supplier = $db->fetchOne("SELECT supplier_id FROM suppliers WHERE name = 'General Supplier'");
        if (!$supplier) {
            $supplier_id = $db->insert('suppliers', [
                'name' => 'General Supplier',
                'contact' => 'N/A',
                'email' => 'N/A'
            ]);
        } else {
            $supplier_id = $supplier['supplier_id'];
        }
        
        $total_cost = $unit_price * $quantity;
        
        // Transaction
        $db->beginTransaction();
        
        try {
            // Record purchase
            $db->insert('purchases', [
                'supplier_id' => $supplier_id,
                'product_id' => $product_id,
                'quantity' => $quantity,
                'unit_price' => $unit_price,
                'total_cost' => $total_cost
            ]);
            
            // Update inventory
            $db->query("
                UPDATE products 
                SET current_stock = current_stock + ? 
                WHERE product_id = ?
            ", [$quantity, $product_id]);
            
            $db->commit();
            
            $success = "Purchase recorded! Added $quantity units. Total: GH₵ " . number_format($total_cost, 2);
            
        } catch (Exception $e) {
            $db->rollback();
            throw $e;
        }
        
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}

require_once APP_PATH . '/views/purchases.php';
?>