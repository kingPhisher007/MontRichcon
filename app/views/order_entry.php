<?php
$title = 'New Order Entry - Construction MS';
$products = $products ?? [];
$error = $error ?? '';
$success = $success ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>New Order Entry</h2>
    <a href="/construction_ms/public/orders/manage" class="btn btn-outline-secondary">
        <i class="bi bi-list-check"></i> View All Orders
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
<div class="row">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Order Details</h5>
            </div>
            <div class="card-body">
                <form method="POST">
                    <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
                    <div class="row mb-3">
                        <div class="col-md-6">
                            <label class="form-label">Select Product</label>
                            <select name="product_id" class="form-select" required>
                                <option value="">-- Choose Product --</option>
                                <?php foreach ($products as $product): ?>
                                <option value="<?= $product['product_id'] ?>">
                                    <?= htmlspecialchars($product['name']) ?>
                                    (Stock: <?= $product['current_stock'] ?> <?= $product['unit'] ?>,
                                    Price: GH₵ <?= number_format($product['price_per_unit'], 2) ?>)
                                </option>
                                <?php endforeach; ?>
                            </select>
                        </div>
                        <div class="col-md-6">
                            <label class="form-label">Quantity</label>
                            <input type="number" name="quantity" class="form-control" min="1" required placeholder="Enter quantity">
                        </div>
                    </div>
                    <div class="row mb-3">
                        <div class="col-md-6">
                            <label class="form-label">Customer Name</label>
                            <input type="text" name="customer_name" class="form-control" required placeholder="Full name">
                        </div>
                        <div class="col-md-6">
                            <label class="form-label">Telephone</label>
                            <input type="tel" name="telephone" class="form-control" required placeholder="0551234567" pattern="[0-9]{10,15}">
                        </div>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Delivery Destination (Optional)</label>
                        <input type="text" name="destination" class="form-control" placeholder="Address or location">
                    </div>
                    <div class="d-grid">
                        <button type="submit" class="btn btn-primary btn-lg">
                            <i class="bi bi-check-circle"></i> Create Order
                        </button>
                    </div>
                </form>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Product Information</h5>
            </div>
            <div class="card-body">
                <div class="alert alert-info">
                    <h6><i class="bi bi-info-circle"></i> Instructions:</h6>
                    <ol class="mb-0">
                        <li>Select product from list</li>
                        <li>Enter quantity needed</li>
                        <li>Provide customer details</li>
                        <li>Click "Create Order"</li>
                    </ol>
                </div>
                <div class="alert alert-warning">
                    <h6><i class="bi bi-exclamation-triangle"></i> Notes:</h6>
                    <ul class="mb-0">
                        <li>Orders will be marked as "pending"</li>
                        <li>Sales can be processed against orders</li>
                        <li>Customer info will be saved for future orders</li>
                        <li>Check stock levels before ordering</li>
                    </ul>
                </div>
            </div>
        </div>
        <div class="card mt-3">
            <div class="card-header">
                <h5 class="mb-0">Quick Stats</h5>
            </div>
            <div class="card-body">
                <?php if (!empty($products)): ?>
                <p><strong>Available Products:</strong> <?= count($products) ?></p>
                <p><strong>Sample Products:</strong></p>
                <ul class="list-group list-group-flush">
                    <?php foreach (array_slice($products, 0, 3) as $product): ?>
                    <li class="list-group-item">
                        <?= htmlspecialchars($product['name']) ?>
                        <span class="badge bg-secondary"><?= $product['current_stock'] ?> in stock</span>
                    </li>
                    <?php endforeach; ?>
                </ul>
                <?php else: ?>
                <p class="text-muted">No products available</p>
                <?php endif; ?>
            </div>
        </div>
    </div>
</div>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
