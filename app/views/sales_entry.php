<?php
$title = 'Record Sale - Construction MS';
$orders = $orders ?? [];
$error = $error ?? '';
$success = $success ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Record Sale</h2>
    <div>
        <a href="/construction_ms/public/orders/manage" class="btn btn-outline-secondary">
            <i class="bi bi-list-check"></i> View Orders
        </a>
    </div>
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
<div class="row">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Pending Orders for Fulfillment</h5>
            </div>
            <div class="card-body">
                <?php if (empty($orders)): ?>
                <div class="alert alert-info">
                    <i class="bi bi-info-circle"></i> No pending orders found.
                </div>
                <?php else: ?>
                <div class="row">
                    <?php foreach ($orders as $order):
                    $remaining = $order['order_quantity'] - $order['fulfilled_quantity'];
                    $can_sell = min($remaining, $order['current_stock']);
                    ?>
                    <div class="col-md-6 mb-3">
                        <div class="card <?= $order['current_stock'] < $remaining ? 'border-danger' : '' ?>">
                            <div class="card-body">
                                <h6 class="card-title">
                                    Order #<?= $order['order_id'] ?> - <?= htmlspecialchars($order['customer_name']) ?>
                                </h6>
                                <p class="card-text">
                                    <strong>Product:</strong> <?= htmlspecialchars($order['product_name']) ?><br>
                                    <strong>Ordered:</strong> <?= $order['order_quantity'] ?> <?= $order['unit'] ?? '' ?><br>
                                    <strong>Fulfilled:</strong> <?= $order['fulfilled_quantity'] ?><br>
                                    <strong>Remaining:</strong> <?= $remaining ?><br>
                                    <strong>Available Stock:</strong> <?= $order['current_stock'] ?><br>
                                    <strong>Price:</strong> GH₵ <?= number_format($order['price_per_unit'], 2) ?>/unit
                                </p>
                                <form method="POST" class="mt-3">
                                    <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
                                    <input type="hidden" name="order_id" value="<?= $order['order_id'] ?>">
                                    <div class="input-group">
                                        <input type="number" name="quantity" class="form-control"
                                               min="1" max="<?= $can_sell ?>"
                                               value="<?= $can_sell > 0 ? min(1, $can_sell) : 0 ?>"
                                               <?= $can_sell <= 0 ? 'disabled' : '' ?>>
                                        <button type="submit" class="btn btn-primary"
                                                <?= $can_sell <= 0 ? 'disabled' : '' ?>>
                                            <i class="bi bi-cart-check"></i> Record Sale
                                        </button>
                                    </div>
                                    <?php if ($can_sell <= 0): ?>
                                    <small class="text-<?= $remaining > 0 ? 'danger' : 'muted' ?>">
                                        <?= $remaining > 0 ? 'Insufficient stock' : 'Order fully fulfilled' ?>
                                    </small>
                                    <?php endif; ?>
                                </form>
                            </div>
                        </div>
                    </div>
                    <?php endforeach; ?>
                </div>
                <?php endif; ?>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Quick Stats</h5>
            </div>
            <div class="card-body">
                <div class="alert alert-info">
                    <h6><i class="bi bi-info-circle"></i> Sales Process:</h6>
                    <ol class="mb-0">
                        <li>Select order from list</li>
                        <li>Enter quantity to sell</li>
                        <li>Click "Record Sale"</li>
                        <li>Stock will be deducted automatically</li>
                        <li>Order status updates automatically</li>
                    </ol>
                </div>
                <?php if (!empty($orders)): ?>
                <div class="mt-3">
                    <p><strong>Pending Orders:</strong> <?= count($orders) ?></p>
                    <p><strong>Total Items Pending:</strong>
                    <?= array_sum(array_map(function($o) {
                        return $o['order_quantity'] - $o['fulfilled_quantity'];
                    }, $orders)) ?>
                    </p>
                </div>
                <?php endif; ?>
            </div>
        </div>
    </div>
</div>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
