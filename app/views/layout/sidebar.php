<!-- Sidebar -->
<div class="col-md-2 sidebar p-0" style="background-color: #2c3e50; min-height: 100vh; color: white;">
    <div class="p-4">
        <h4 class="text-white mb-4">Construction MS</h4>
        <ul class="nav flex-column">
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/dashboard"><i class="bi bi-speedometer2"></i> Dashboard</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/orders/new"><i class="bi bi-cart-plus"></i> New Order</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/orders/manage"><i class="bi bi-list-check"></i> Manage Orders</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/customers"><i class="bi bi-people"></i> Customers</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/sales"><i class="bi bi-cart-plus"></i> Record Sale</a></li>
            <li class="nav-item"><a class="nav-link active" href="/construction_ms/public/inventory"><i class="bi bi-box-seam"></i> Inventory</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/production"><i class="bi bi-gear"></i> Production</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/purchases"><i class="bi bi-truck"></i> Purchases</a></li>
            <?php if (isset($_SESSION['role']) && $_SESSION['role'] === 'admin'): ?>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/reports"><i class="bi bi-graph-up"></i> Reports</a></li>
            <li class="nav-item"><a class="nav-link" href="/construction_ms/public/users"><i class="bi bi-people"></i> Users</a></li>
            <?php endif; ?>
            <li class="nav-item mt-4"><a class="nav-link text-danger" href="/construction_ms/public/logout"><i class="bi bi-box-arrow-left"></i> Logout</a></li>
        </ul>
    </div>
</div>
