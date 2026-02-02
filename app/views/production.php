<?php
$title = 'Production Log - Construction MS';
$products = $products ?? [];
$cement = $cement ?? [];
$error = $error ?? '';
$success = $success ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Production Logging</h2>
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
        <h5 class="mb-0">Record Production</h5>
    </div>
    <div class="card-body">
        <form method="POST">
            <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
            <div class="row">
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Product to Produce</label>
                        <select name="product_id" class="form-select" required>
                            <option value="">-- Select Product --</option>
                            <?php foreach ($products as $product): ?>
                            <option value="<?= $product['product_id'] ?>">
                                <?= htmlspecialchars($product['name']) ?> (Stock: <?= $product['current_stock'] ?>)
                            </option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Quantity Produced</label>
                        <input type="number" name="quantity_produced" class="form-control" min="1" required>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Cement Used (bags)</label>
                        <input type="number" name="cement_used" class="form-control" min="1" required>
                        <?php if (!empty($cement)): ?>
                        <small class="text-muted">
                            Available cement: <?= $cement['current_stock'] ?> bags
                        </small>
                        <?php endif; ?>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Notes (Optional)</label>
                        <textarea name="notes" class="form-control" rows="2"></textarea>
                    </div>
                </div>
            </div>
            <button type="submit" class="btn btn-primary">
                <i class="bi bi-check-circle"></i> Record Production
            </button>
        </form>
    </div>
</div>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
