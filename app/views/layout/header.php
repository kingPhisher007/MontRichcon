<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?= $title ?? 'Construction MS' ?></title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
    <style>
        :root { --primary: #2c3e50; --secondary: #3498db; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8f9fa; }
        .sidebar { background-color: var(--primary); min-height: 100vh; color: white; }
        .sidebar .nav-link { color: rgba(255,255,255,.8); margin-bottom: 5px; padding: 10px 20px; }
        .sidebar .nav-link:hover, .sidebar .nav-link.active { color: white; background-color: rgba(255,255,255,.1); }
        .sidebar .nav-link i { margin-right: 10px; width: 20px; text-align: center; }
        .card { border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border: none; }
        .form-control:focus, .form-select:focus { border-color: var(--secondary); box-shadow: 0 0 0 0.25rem rgba(52, 152, 219, 0.25); }
        .table th { background-color: #f8f9fa; border-bottom: 2px solid #dee2e6; }
    </style>
</head>
<body>
    <div class="container-fluid">
        <div class="row">
            <!-- Sidebar -->
            <div class="col-md-2 sidebar p-0">
                <div class="p-4">
                    <h4 class="text-white mb-4">Construction MS</h4>
                    <ul class="nav flex-column">
                        <li class="nav-item">
                            <a class="nav-link <?= ($_SERVER['REQUEST_URI'] == '/construction_ms/public/dashboard' || $_SERVER['REQUEST_URI'] == '/construction_ms/public/') ? 'active' : '' ?>" 
                               href="/construction_ms/public/dashboard">
                                <i class="bi bi-speedometer2"></i> Dashboard
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/orders/new') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/orders/new">
                                <i class="bi bi-cart-plus"></i> New Order
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/orders/manage') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/orders/manage">
                                <i class="bi bi-list-check"></i> Manage Orders
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/customers') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/customers">
                                <i class="bi bi-people"></i> Customers
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/sales') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/sales">
                                <i class="bi bi-cart-check"></i> Record Sale
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/inventory') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/inventory">
                                <i class="bi bi-box-seam"></i> Inventory
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/production') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/production">
                                <i class="bi bi-gear"></i> Production
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/purchases') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/purchases">
                                <i class="bi bi-truck"></i> Purchases
                            </a>
                        </li>
                        <?php if (isset($_SESSION['role']) && $_SESSION['role'] === 'admin'): ?>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/reports') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/reports">
                                <i class="bi bi-graph-up"></i> Reports
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link <?= strpos($_SERVER['REQUEST_URI'], '/users') !== false ? 'active' : '' ?>" 
                               href="/construction_ms/public/users">
                                <i class="bi bi-people-fill"></i> Users
                            </a>
                        </li>
                        <?php endif; ?>
                        <li class="nav-item mt-4">
                            <a class="nav-link text-danger" href="/construction_ms/public/logout">
                                <i class="bi bi-box-arrow-left"></i> Logout
                            </a>
                        </li>
                    </ul>
                </div>
            </div>

            <!-- Main Content -->
            <div class="col-md-10 p-4">
