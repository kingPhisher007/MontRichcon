<?php
// Simple working autoloader for Linux/XAMPP
spl_autoload_register(function ($class) {
    // Convert namespace to file path
    // App\Core\App -> app/Core/App.php
    
    // Remove App\ prefix
    if (strpos($class, 'App\\') === 0) {
        $class = substr($class, 4); // Remove "App\"
    }
    
    // Convert to file path
    $file = __DIR__ . '/' . str_replace('\\', '/', $class) . '.php';
    
    // For debugging
    if (isset($_GET['debug'])) {
        error_log("Autoloader: Class: $class, File: $file");
    }
    
    if (file_exists($file)) {
        require $file;
        return;
    }
    
    // Try with Core capitalized
    $file2 = str_replace('/core/', '/Core/', $file);
    if (file_exists($file2)) {
        require $file2;
        return;
    }
    
    // Last try: all lowercase
    $file3 = strtolower($file);
    if (file_exists($file3)) {
        require $file3;
        return;
    }
    
    // Log error
    error_log("Autoloader failed for: $class");
    error_log("Tried: $file");
    error_log("Tried: $file2");
    error_log("Tried: $file3");
});
?>
