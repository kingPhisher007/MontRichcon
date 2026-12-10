from django.urls import include, path

urlpatterns = [
    path("", include("apps.core.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("lists/", include("apps.masters.urls")),
    path("procurement/", include("apps.procurement.urls")),
    path("expenses/", include("apps.expenses.urls")),
    path("production/", include("apps.production.urls")),
    path("orders/", include("apps.orders.urls")),
    path("deliveries/", include("apps.orders.delivery_urls")),
    path("reports/", include("apps.reports.urls")),
    path("receipts/", include("apps.receipts.urls")),
    path("stock/", include("apps.stock.urls")),
    path("audit/", include("apps.audit.urls")),
]
