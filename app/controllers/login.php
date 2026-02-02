<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$db = Database::getInstance();

// If already logged in, redirect to dashboard
if ($app->auth()) {
    header('Location: /construction_ms/public/dashboard');
    exit;
}

$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $username = trim($_POST['username'] ?? '');
    $password = $_POST['password'] ?? '';
    
    // DEBUG - log what we received
    error_log("LOGIN ATTEMPT: username='$username', password='$password'");
    
    if (empty($username) || empty($password)) {
        $error = 'Username and password are required';
    } else {
        // Fetch user with prepared statement
        try {
            $user = $db->fetchOne("SELECT * FROM users WHERE username = ?", [$username]);
            
            if ($user) {
                error_log("USER FOUND: " . print_r($user, true));
                error_log("DB HASH: " . $user['password_hash']);
                
                $verify = password_verify($password, $user['password_hash']);
                error_log("PASSWORD VERIFY RESULT: " . ($verify ? 'TRUE' : 'FALSE'));
                
                if ($verify) {
                    // Set session
                    $_SESSION['user_id'] = $user['user_id'];
                    $_SESSION['username'] = $user['username'];
                    $_SESSION['role'] = $user['role'];
                    $_SESSION['logged_in'] = true;
                    
                    // Update last login
                    $db->query("UPDATE users SET last_login = NOW() WHERE user_id = ?", [$user['user_id']]);
                    
                    error_log("LOGIN SUCCESS for user: $username");
                    
                    // Redirect
                    header('Location: /construction_ms/public/dashboard');
                    exit;
                } else {
                    $error = 'Invalid username or password';
                    error_log("LOGIN FAILED: Wrong password for user: $username");
                    sleep(1);
                }
            } else {
                $error = 'Invalid username or password';
                error_log("LOGIN FAILED: User not found: $username");
                sleep(1);
            }
        } catch (Exception $e) {
            $error = 'Login error: ' . $e->getMessage();
            error_log("LOGIN ERROR: " . $e->getMessage());
        }
    }
}

// Show login page with helpful info
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login - Construction MS</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background: #f8f9fa; min-height: 100vh; display: flex; align-items: center; }
        .login-container { max-width: 400px; margin: 0 auto; }
        .debug-info { font-size: 0.8rem; color: #666; margin-top: 20px; padding: 10px; background: #f0f0f0; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container login-container">
        <div class="card shadow">
            <div class="card-body">
                <h2 class="text-center mb-4">Construction MS</h2>
                
                <div class="alert alert-info">
                    <strong>Test Credentials:</strong><br>
                    Username: <code>admin</code> | Password: <code>password</code><br>
                    Username: <code>test</code> | Password: <code>test123</code>
                </div>
                
                <?php if ($error): ?>
                    <div class="alert alert-danger">
                        <strong>Error:</strong> <?= htmlspecialchars($error) ?>
                    </div>
                <?php endif; ?>
                
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" value="admin" required>
                    </div>
                    
                    <div class="mb-3">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" value="password" required>
                    </div>
                    
                    <button type="submit" class="btn btn-primary w-100">Login</button>
                </form>
                
                <div class="debug-info">
                    <small>Check error logs at: <code>/opt/lampp/logs/php_error_log</code></small>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
