<?php
use App\Core\App;

$app = App::getInstance();

// Clear session
session_unset();
session_destroy();

// Redirect to login
header('Location: /construction_ms/public/');
exit;
?>