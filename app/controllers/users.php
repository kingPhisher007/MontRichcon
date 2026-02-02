
<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAdmin();
$db = Database::getInstance();

$message = '';

// Handle password change
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['change_password'])) {
    $user_id = (int)$_POST['user_id'];
    $new_password = $_POST['new_password'];
    $confirm_password = $_POST['confirm_password'];
    
    if ($new_password !== $confirm_password) {
        $message = 'Passwords do not match';
    } elseif (strlen($new_password) < 8) {
        $message = 'Password must be at least 8 characters';
    } else {
        $hashed_password = password_hash($new_password, PASSWORD_DEFAULT);
        $db->query("UPDATE users SET password_hash = ? WHERE user_id = ?", [$hashed_password, $user_id]);
        $message = 'Password updated successfully';
    }
}

// Get all users
$users = $db->fetchAll("
    SELECT user_id, username, role, created_at, last_login 
    FROM users 
    ORDER BY created_at DESC
");

require_once APP_PATH . '/views/users.php';
?>