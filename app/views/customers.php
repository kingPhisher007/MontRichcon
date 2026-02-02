<?php
$title = 'Customer Management - Construction MS';
$customers = $customers ?? [];
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Customer Management</h2>
    <button type="button" class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#addCustomerModal">
        <i class="bi bi-plus-lg"></i> Add Customer
    </button>
</div>
<div class="row">
    <?php if (empty($customers)): ?>
    <div class="col-12">
        <div class="alert alert-info">No customers found.</div>
    </div>
    <?php else: ?>
    <?php foreach ($customers as $customer): ?>
    <div class="col-md-4 mb-3">
        <div class="card h-100">
            <div class="card-body">
                <h5 class="card-title">
                    <?= htmlspecialchars($customer['name']) ?>
                    <?php if (!empty($customer['order_count'])): ?>
                    <span class="badge bg-primary float-end"><?= $customer['order_count'] ?> orders</span>
                    <?php endif; ?>
                </h5>
                <p class="card-text">
                    <i class="bi bi-telephone"></i> <?= htmlspecialchars($customer['telephone']) ?><br>
                    <?php if (!empty($customer['email'])): ?>
                    <i class="bi bi-envelope"></i> <?= htmlspecialchars($customer['email']) ?><br>
                    <?php endif; ?>
                    <?php if (!empty($customer['last_order_date'])): ?>
                    <small class="text-muted">Last order: <?= date('M d, Y', strtotime($customer['last_order_date'])) ?></small>
                    <?php endif; ?>
                </p>
            </div>
            <div class="card-footer bg-transparent">
                <a href="/construction_ms/public/orders/new?customer_id=<?= $customer['id'] ?>" 
                   class="btn btn-sm btn-outline-primary">
                    <i class="bi bi-cart-plus"></i> New Order
                </a>
            </div>
        </div>
    </div>
    <?php endforeach; ?>
    <?php endif; ?>
</div>

<!-- Add Customer Modal -->
<div class="modal fade" id="addCustomerModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Add New Customer</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <form method="POST" action="/construction_ms/public/customers/add">
                <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
                <div class="modal-body">
                    <div class="mb-3">
                        <label class="form-label">Full Name *</label>
                        <input type="text" name="name" class="form-control" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Telephone *</label>
                        <input type="tel" name="telephone" class="form-control" required pattern="[0-9]{10,15}">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Email Address</label>
                        <input type="email" name="email" class="form-control">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Address</label>
                        <textarea name="address" class="form-control" rows="2"></textarea>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                    <button type="submit" class="btn btn-primary">Add Customer</button>
                </div>
            </form>
        </div>
    </div>
</div>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
