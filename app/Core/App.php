<?php
namespace App\Core;

class App {
    private static $instance;
    private $config;
    
    public static function getInstance() {
        if (!self::$instance) {
            self::$instance = new self();
        }
        return self::$instance;
    }
    
    private function __construct() {
        // Load configuration
        $this->config = [
            'app' => [
                'name' => 'Construction MS',
                'url' => 'http://localhost/construction_ms',
                'timezone' => 'Africa/Accra',
                'debug' => true
            ],
            'session' => [
                'name' => 'construction_sess',
                'lifetime' => 86400,
                'secure' => false,
                'httponly' => true
            ]
        ];
        
        // Set timezone
        date_default_timezone_set($this->config['app']['timezone']);
        
        // Error reporting
        if ($this->config['app']['debug']) {
            error_reporting(E_ALL);
            ini_set('display_errors', 1);
        } else {
            error_reporting(0);
            ini_set('display_errors', 0);
        }
        
        // Start session if not already started
        $this->startSession();
    }
    
    private function startSession() {
        if (session_status() === PHP_SESSION_NONE) {
            $session = $this->config['session'];
            
            session_name($session['name']);
            session_set_cookie_params([
                'lifetime' => $session['lifetime'],
                'path' => '/',
                'domain' => $_SERVER['HTTP_HOST'] ?? '',
                'secure' => $session['secure'],
                'httponly' => $session['httponly'],
                'samesite' => 'Strict'
            ]);
            
            session_start();
        }
    }
    
    public function getConfig() {
        return $this->config;
    }
    
    public function getDB() {
        return Database::getInstance();
    }
    
    public function auth() {
        if (!isset($_SESSION['user_id'])) {
            return false;
        }
        return [
            'id' => $_SESSION['user_id'],
            'username' => $_SESSION['username'],
            'role' => $_SESSION['role']
        ];
    }
    
    public function requireAuth() {
        if (!$this->auth()) {
            header('Location: /construction_ms/public/');
            exit;
        }
    }
    
    public function requireAdmin() {
        $this->requireAuth();
        if ($_SESSION['role'] !== 'admin') {
            http_response_code(403);
            die('Access denied. Admin privileges required.');
        }
    }
    
    public function csrfToken() {
        if (!isset($_SESSION['csrf_token'])) {
            $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
        }
        return $_SESSION['csrf_token'];
    }
    
    public function validateCsrf($token) {
        if (!isset($_SESSION['csrf_token'])) {
            return false;
        }
        return hash_equals($_SESSION['csrf_token'], $token);
    }
}
?>
