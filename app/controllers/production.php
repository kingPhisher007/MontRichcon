<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$error = '';
$success = '';

// Get products and cement
$products = $db->fetchAll("SELECT product_id, name, current_stock FROM products ORDER BY name");
$cement = $db->fetchOne("SELECT * FROM products WHERE name LIKE '%cement%' LIMIT 1");

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        $product_id = (int)$_POST['product_id'];
        $quantity_produced = (int)$_POST['quantity_produced'];
        $cement_used = (int)$_POST['cement_used'];
        
        if ($quantity_produced <= 0) throw new Exception("Quantity produced must be positive");
        if ($cement_used <= 0) throw new Exception("Cement used must be positive");
        if (!$cement) throw new Exception("No cement product found");
        
        // Check cement stock
        if ($cement['current_stock'] < $cement_used) {
            throw new Exception("Not enough cement. Available: {$cement['current_stock']} bags");
        }
        
        // Transaction
        $db->beginTransaction();
        
        try {
            // Record production
            $db->insert('production', [
                'product_id' => $product_id,
                'quantity_produced' => $quantity_produced,
                'cement_used' => $cement_used
            ]);
            
            // Update product stock
            $db->query("
                UPDATE products 
                SET current_stock = current_stock + ? 
                WHERE product_id = ?
            ", [$quantity_produced, $product_id]);
            
            // Update cement stock
            $db->query("
                UPDATE products 
                SET current_stock = current_stock - ? 
                WHERE product_id = ?
            ", [$cement_used, $cement['product_id']]);
            
            $db->commit();
            
            $success = "Production recorded! Added $quantity_produced items using $cement_used cement bags.";
            
        } catch (Exception $e) {
            $db->rollback();
            throw $e;
        }
        
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}

require_once APP_PATH . '/views/production.php';
?>