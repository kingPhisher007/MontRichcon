<?php
use App\Core\App;
use App\Core\Database;

$app = App::getInstance();
$app->requireAuth();
$db = Database::getInstance();

$report_data = [];
$start_date = date('Y-m-01');
$end_date = date('Y-m-d');
$report_type = 'sales';
$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $start_date = $_POST['start_date'] ?? $start_date;
    $end_date = $_POST['end_date'] ?? $end_date;
    $report_type = $_POST['report_type'] ?? 'sales';
    
    if (strtotime($start_date) > strtotime($end_date)) {
        $error = "End date cannot be before start date";
    } else {
        $end_date_full = date('Y-m-d 23:59:59', strtotime($end_date));
        
        switch ($report_type) {
            case 'sales':
                $report_data = $db->fetchAll("
                    SELECT 'sale' as type, s.sale_date as date, p.name as item,
                           s.quantity, s.unit_price, s.total_amount as amount,
                           u.username as recorded_by
                    FROM sales s
                    JOIN products p ON s.product_id = p.product_id
                    JOIN users u ON s.recorded_by = u.user_id
                    WHERE s.sale_date BETWEEN ? AND ?
                    ORDER BY s.sale_date DESC
                ", [$start_date, $end_date_full]);
                break;
                
            case 'production':
                $report_data = $db->fetchAll("
                    SELECT 'production' as type, pr.production_date as date, p.name as item,
                           pr.quantity_produced as quantity, NULL as unit_price, NULL as amount,
                           CONCAT('Cement: ', pr.cement_used, ' bags') as recorded_by
                    FROM production pr
                    JOIN products p ON pr.product_id = p.product_id
                    WHERE pr.production_date BETWEEN ? AND ?
                    ORDER BY pr.production_date DESC
                ", [$start_date, $end_date_full]);
                break;
                
            case 'purchases':
                $report_data = $db->fetchAll("
                    SELECT 'purchase' as type, pu.purchase_date as date, p.name as item,
                           pu.quantity, pu.unit_price, pu.total_cost as amount,
                           s.name as recorded_by
                    FROM purchases pu
                    JOIN products p ON pu.product_id = p.product_id
                    LEFT JOIN suppliers s ON pu.supplier_id = s.supplier_id
                    WHERE pu.purchase_date BETWEEN ? AND ?
                    ORDER BY pu.purchase_date DESC
                ", [$start_date, $end_date_full]);
                break;
        }
    }
}

require_once APP_PATH . '/views/reports.php';
?>