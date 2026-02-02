<?php
$title = 'Purchase Management - Construction MS';
$products = $products ?? [];
$error = $error ?? '';
$success = $success ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Record Purchase</h2>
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
        <h5 class="mb-0">Add New Purchase</h5>
    </div>
    <div class="card-body">
        <form method="POST">
            <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
            <div class="row">
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Product</label>
                        <select name="product_id" class="form-select" required>
                            <option value="">-- Select Product --</option>
                            <?php foreach ($products as $product): ?>
                            <option value="<?= $product['product_id'] ?>">
                                <?= htmlspecialchars($product['name']) ?> (Current: <?= $product['current_stock'] ?> <?= $product['unit'] ?>)
                            </option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Quantity</label>
                        <input type="number" name="quantity" class="form-control" min="1" required>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Unit Price (GH₵)</label>
                        <input type="number" name="unit_price" class="form-control" step="0.01" min="0.01" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Total Cost (Auto-calculated)</label>
                        <input type="text" class="form-control" id="totalCost" readonly>
                    </div>
                </div>
            </div>
            <button type="submit" class="btn btn-primary">
                <i class="bi bi-check-circle"></i> Record Purchase
            </button>
        </form>
    </div>
</div>
<script>
// Auto-calculate total cost
const quantityInput = document.querySelector('input[name="quantity"]');
const priceInput = document.querySelector('input[name="unit_price"]');
const totalInput = document.getElementById('totalCost');

function calculateTotal() {
    const quantity = parseFloat(quantityInput.value) || 0;
    const price = parseFloat(priceInput.value) || 0;
    const total = quantity * price;
    totalInput.value = 'GH₵ ' + total.toFixed(2);
}

quantityInput.addEventListener('input', calculateTotal);
priceInput.addEventListener('input', calculateTotal);
</script>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
