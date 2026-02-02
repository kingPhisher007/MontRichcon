<?php
$title = 'Dashboard - Construction MS';
$stats = $stats ?? [];
$low_stock = $low_stock ?? [];
$recent_sales = $recent_sales ?? [];
$cement_purchases = $cement_purchases ?? [];
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>

                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h2>Dashboard</h2>
                    <div class="text-muted"><i class="bi bi-calendar"></i> <?= date('l, F j, Y') ?></div>
                </div>

                <!-- Stats Cards -->
                <div class="row mb-4">
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-primary h-100">
                            <div class="card-body">
                                <h5 class="card-title">Today's Sales</h5>
                                <h2>GH₵ <?= number_format($stats['today_sales'] ?? 0, 2) ?></h2>
                                <p class="mb-0"><small><?= $stats['today_transactions'] ?? 0 ?> transactions</small></p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-success h-100">
                            <div class="card-body">
                                <h5 class="card-title">Total Products</h5>
                                <h2><?= $stats['total_products'] ?? 0 ?></h2>
                                <p class="mb-0"><small>In inventory</small></p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-info h-100">
                            <div class="card-body">
                                <h5 class="card-title">Cement This Week</h5>
                                <h2><?= $cement_purchases['bags'] ?? 0 ?> Bags</h2>
                                <p class="mb-0"><small>GH₵ <?= number_format($cement_purchases['amount'] ?? 0, 2) ?></small></p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-warning h-100">
                            <div class="card-body">
                                <h5 class="card-title">System Users</h5>
                                <h2><?= $stats['total_users'] ?? 0 ?></h2>
                                <p class="mb-0"><small>Active accounts</small></p>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="row">
                    <div class="col-md-6">
                        <div class="card mb-4">
                            <div class="card-header">
                                <h5 class="mb-0">Low Stock Alerts</h5>
                            </div>
                            <div class="card-body">
                                <?php if (empty($low_stock)): ?>
                                    <div class="text-success"><i class="bi bi-check-circle"></i> All stock levels OK</div>
                                <?php else: ?>
                                    <div class="table-responsive">
                                        <table class="table table-sm">
                                            <thead>
                                                <tr><th>Product</th><th>Current</th><th>Min</th><th>Status</th></tr>
                                            </thead>
                                            <tbody>
                                                <?php foreach ($low_stock as $item): ?>
                                                <tr class="<?= $item['current_stock'] < $item['min_stock'] ? 'table-danger' : 'table-warning' ?>">
                                                    <td><?= htmlspecialchars($item['name']) ?></td>
                                                    <td><?= $item['current_stock'] ?></td>
                                                    <td><?= $item['min_stock'] ?></td>
                                                    <td><span class="badge bg-<?= $item['current_stock'] < $item['min_stock'] ? 'danger' : 'warning' ?>">
                                                        <?= $item['current_stock'] < $item['min_stock'] ? 'Low' : 'Warning' ?>
                                                    </span></td>
                                                </tr>
                                                <?php endforeach; ?>
                                            </tbody>
                                        </table>
                                    </div>
                                <?php endif; ?>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5 class="mb-0">Recent Sales</h5>
                            </div>
                            <div class="card-body">
                                <?php if (empty($recent_sales)): ?>
                                    <div class="text-muted">No recent sales</div>
                                <?php else: ?>
                                    <div class="table-responsive">
                                        <table class="table table-sm">
                                            <thead>
                                                <tr><th>Product</th><th>Qty</th><th>Amount</th><th>Time</th></tr>
                                            </thead>
                                            <tbody>
                                                <?php foreach ($recent_sales as $sale): ?>
                                                <tr>
                                                    <td><?= htmlspecialchars($sale['name']) ?></td>
                                                    <td><?= $sale['quantity'] ?></td>
                                                    <td>GH₵ <?= number_format($sale['total_amount'], 2) ?></td>
                                                    <td><?= date('H:i', strtotime($sale['sale_date'])) ?></td>
                                                </tr>
                                                <?php endforeach; ?>
                                            </tbody>
                                        </table>
                                    </div>
                                <?php endif; ?>
                            </div>
                        </div>
                    </div>
                </div>

<?php require_once __DIR__ . '/layout/footer.php'; ?>
