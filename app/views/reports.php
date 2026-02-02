<?php
$title = 'Reports - Construction MS';
$report_data = $report_data ?? [];
$start_date = $start_date ?? date('Y-m-01');
$end_date = $end_date ?? date('Y-m-d');
$report_type = $report_type ?? 'sales';
$error = $error ?? '';
?>
<?php require_once __DIR__ . '/layout/header.php'; ?>
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2>Reports</h2>
</div>
<?php if ($error): ?>
<div class="alert alert-danger alert-dismissible fade show">
    <?= htmlspecialchars($error) ?>
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
</div>
<?php endif; ?>
<div class="card">
    <div class="card-header">
        <h5 class="mb-0">Generate Report</h5>
    </div>
    <div class="card-body">
        <form method="POST">
            <input type="hidden" name="csrf_token" value="<?= $app->csrfToken() ?>">
            <div class="row">
                <div class="col-md-3">
                    <div class="mb-3">
                        <label class="form-label">Report Type</label>
                        <select name="report_type" class="form-select" required>
                            <option value="sales" <?= $report_type === 'sales' ? 'selected' : '' ?>>Sales Report</option>
                            <option value="production" <?= $report_type === 'production' ? 'selected' : '' ?>>Production Report</option>
                            <option value="purchases" <?= $report_type === 'purchases' ? 'selected' : '' ?>>Purchase Report</option>
                        </select>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="mb-3">
                        <label class="form-label">Start Date</label>
                        <input type="date" name="start_date" class="form-control" value="<?= $start_date ?>" required>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="mb-3">
                        <label class="form-label">End Date</label>
                        <input type="date" name="end_date" class="form-control" value="<?= $end_date ?>" required>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="mb-3">
                        <label class="form-label">&nbsp;</label>
                        <button type="submit" class="btn btn-primary w-100">
                            <i class="bi bi-filter"></i> Generate Report
                        </button>
                    </div>
                </div>
            </div>
        </form>
    </div>
</div>
<?php if (!empty($report_data)): ?>
<div class="card mt-4">
    <div class="card-header d-flex justify-content-between align-items-center">
        <h5 class="mb-0">
            <?= ucfirst($report_type) ?> Report
            (<?= date('M d, Y', strtotime($start_date)) ?> - <?= date('M d, Y', strtotime($end_date)) ?>)
        </h5>
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()">
            <i class="bi bi-printer"></i> Print
        </button>
    </div>
    <div class="card-body">
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Type</th>
                        <th>Item</th>
                        <th>Quantity</th>
                        <th>Unit Price</th>
                        <th>Amount</th>
                        <th>Recorded By</th>
                    </tr>
                </thead>
                <tbody>
                    <?php
                    $total_amount = 0;
                    foreach ($report_data as $row):
                    $total_amount += ($row['amount'] ?? 0);
                    ?>
                    <tr>
                        <td><?= date('M d, Y H:i', strtotime($row['date'])) ?></td>
                        <td>
                            <span class="badge bg-<?= $row['type'] === 'sale' ? 'success' : ($row['type'] === 'production' ? 'info' : 'warning') ?>">
                                <?= ucfirst($row['type']) ?>
                            </span>
                        </td>
                        <td><?= htmlspecialchars($row['item']) ?></td>
                        <td><?= $row['quantity'] ?></td>
                        <td><?= $row['unit_price'] ? 'GH₵ ' . number_format($row['unit_price'], 2) : 'N/A' ?></td>
                        <td><?= $row['amount'] ? 'GH₵ ' . number_format($row['amount'], 2) : 'N/A' ?></td>
                        <td><?= htmlspecialchars($row['recorded_by']) ?></td>
                    </tr>
                    <?php endforeach; ?>
                </tbody>
                <tfoot>
                    <tr>
                        <td colspan="5" class="text-end"><strong>Total:</strong></td>
                        <td><strong>GH₵ <?= number_format($total_amount, 2) ?></strong></td>
                        <td></td>
                    </tr>
                </tfoot>
            </table>
        </div>
    </div>
</div>
<?php endif; ?>
<?php require_once __DIR__ . '/layout/footer.php'; ?>
