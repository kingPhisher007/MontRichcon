<?php
// NO output before session start!

// Define base paths
define('BASE_PATH', dirname(__DIR__));
define('APP_PATH', BASE_PATH . '/app');

// Include autoloader
require_once APP_PATH . '/autoload.php';

// Now we can use App namespace
use App\Core\App;

// Initialize application (starts session)
$app = App::getInstance();

// Simple routing
$request = $_SERVER['REQUEST_URI'];
$request = str_replace('/construction_ms/public', '', $request);
$request = parse_url($request, PHP_URL_PATH);

// Route mapping
$routes = [
    '/' => 'login',
    '/login' => 'login',
    '/logout' => 'logout',
    '/dashboard' => 'dashboard',
    '/inventory' => 'inventory',
    '/orders' => 'orders',
    '/orders/new' => 'order_entry',
    '/orders/manage' => 'order_management',
    '/sales' => 'sales_entry',
    '/customers' => 'customers',
    '/production' => 'production',
    '/purchases' => 'purchases',
    '/reports' => 'reports',
    '/users' => 'users',
    '/inventory/add' => 'add_product',
    '/inventory/edit' => 'edit_product',
    '/inventory/delete' => 'delete_product'
];

// Find route
$page = $routes[$request] ?? '404';

// Verify CSRF for POST requests
if ($_SERVER['REQUEST_METHOD'] === 'POST' && $page !== 'login') {
    $token = $_POST['csrf_token'] ?? '';
    if (!$app->validateCsrf($token)) {
        http_response_code(403);
        die('Invalid CSRF token');
    }
}

// Load the page
$file = APP_PATH . "/controllers/{$page}.php";
if (file_exists($file)) {
    require_once $file;
} else {
    http_response_code(404);
    echo "Page not found: {$page}";
    echo "<br>File: {$file}";
}
?>
