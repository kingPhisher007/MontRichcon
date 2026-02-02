<?php
$title = 'Order Management - Construction MS';
$orders = $orders ?? [];
$products = $products ?? [];
$customers = $customers ?? [];
$error = $error ?? '';
$success = $success ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Order Management</h2>
    <a href="/construction_ms/public/orders/new" class="btn btn-primary">
        <i class="bi bi-plus-lg"></i> New Order
    </a>
</div>
<?php if ($success): ?>
<div class="alert alert-success alert-dismissible fade show">
    <?= htmlspecialchars($success) ?>
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
</div>
<?php endif; ?>
<?php if ($error): ?>
<div class="alert alert-danger alert-dismissible fade show">
    <?= htmlspecialchars($error) ?>
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
</div>
<?php endif; ?>
<div class="card">
    <div class="card-header">
        <h5 class="mb-0">All Orders</h5>
    </div>
    <div class="card-body">
        <?php if (empty($orders)): ?>
        <div class="alert alert-info">No orders found.</div>
        <?php else: ?>
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>Order ID</th>
                        <th>Product</th>
                        <th>Customer</th>
                        <th>Quantity</th>
                        <th>Status</th>
                        <th>Date</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    <?php foreach ($orders as $order):
                    $status_class = [
                        'pending' => 'warning',
                        'partial' => 'info',
                        'delivered' => 'success',
                        'cancelled' => 'danger'
                    ][$order['status']] ?? 'secondary';
                    ?>
                    <tr>
                        <td>#<?= $order['id'] ?></td>
                        <td><?= htmlspecialchars($order['product_name']) ?></td>
                        <td><?= htmlspecialchars($order['customer_name']) ?></td>
                        <td><?= $order['quantity'] ?></td>
                        <td>
                            <span class="badge bg-<?= $status_class ?>">
                                <?= ucfirst($order['status']) ?>
                            </span>
                        </td>
                        <td><?= date('M d, Y', strtotime($order['created_at'])) ?></td>
                        <td>
                            <a href="/construction_ms/public/sales?order_id=<?= $order['id'] ?>"
                               class="btn btn-sm btn-outline-success">
                                <i class="bi bi-cart-check"></i> Sell
                            </a>
                        </td>
                    </tr>
                    <?php endforeach; ?>
                </tbody>
            </table>
        </div>
        <?php endif; ?>
    </div>
</div>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
