<?php
$title = 'Inventory Management - Construction MS';
$products = $products ?? [];
$message = $_SESSION['message'] ?? '';
unset($_SESSION['message']);
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>

                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h2>Inventory Management</h2>
                    <a href="/construction_ms/public/inventory/add" class="btn btn-primary">
                        <i class="bi bi-plus-lg"></i> Add Product
                    </a>
                </div>

                <?php if ($message): ?>
                    <div class="alert alert-success"><?= htmlspecialchars($message) ?></div>
                <?php endif; ?>

                <div class="card">
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Product Name</th>
                                        <th>Description</th>
                                        <th>Price (GH₵)</th>
                                        <th>Current Stock</th>
                                        <th>Min Stock</th>
                                        <th>Unit</th>
                                        <th>Status</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <?php if (empty($products)): ?>
                                        <tr>
                                            <td colspan="9" class="text-center text-muted">No products found</td>
                                        </tr>
                                    <?php else: ?>
                                        <?php foreach ($products as $product): 
                                            $stock_status = '';
                                            if ($product['current_stock'] < $product['min_stock']) {
                                                $stock_status = 'low';
                                                $status_class = 'danger';
                                                $status_text = 'Low';
                                            } elseif ($product['current_stock'] <= $product['min_stock'] * 2) {
                                                $stock_status = 'warning';
                                                $status_class = 'warning';
                                                $status_text = 'Warning';
                                            } else {
                                                $stock_status = 'good';
                                                $status_class = 'success';
                                                $status_text = 'Good';
                                            }
                                        ?>
                                        <tr class="<?= $stock_status === 'low' ? 'table-danger' : ($stock_status === 'warning' ? 'table-warning' : '') ?>">
                                            <td><?= $product['product_id'] ?></td>
                                            <td><?= htmlspecialchars($product['name']) ?></td>
                                            <td><?= htmlspecialchars($product['description'] ?? '') ?></td>
                                            <td><?= number_format($product['price_per_unit'], 2) ?></td>
                                            <td><?= $product['current_stock'] ?></td>
                                            <td><?= $product['min_stock'] ?></td>
                                            <td><?= $product['unit'] ?></td>
                                            <td>
                                                <span class="badge bg-<?= $status_class ?>">
                                                    <?= $status_text ?>
                                                </span>
                                            </td>
                                            <td>
                                                <a href="/construction_ms/public/inventory/edit?id=<?= $product['product_id'] ?>" 
                                                   class="btn btn-sm btn-outline-primary">
                                                    <i class="bi bi-pencil"></i>
                                                </a>
                                                <form method="POST" class="d-inline" onsubmit="return confirm('Delete this product?');">
                                                    <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
                                                    <input type="hidden" name="delete_id" value="<?= $product['product_id'] ?>">
                                                    <button type="submit" class="btn btn-sm btn-outline-danger">
                                                        <i class="bi bi-trash"></i>
                                                    </button>
                                                </form>
                                            </td>
                                        </tr>
                                        <?php endforeach; ?>
                                    <?php endif; ?>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

<?php require_once __DIR__ . '/layout/footer.php'; ?>
