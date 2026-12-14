
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponseForbidden
from django.shortcuts import render

from inventory.models import InventorySettings, StockMovement
from store.models import Order, Payment, Product


@login_required
def dashboard(request):
    # Only staff members can access the internal ERP dashboard.
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "You do not have permission to access the ERP dashboard."
        )

    # Read the inventory threshold without creating settings during a page visit.
    inventory_settings = InventorySettings.objects.filter(pk=1).first()
    low_stock_threshold = (
        inventory_settings.low_stock_threshold
        if inventory_settings
        else 5
    )

    context = {
        # Inventory overview
        "total_products": Product.objects.count(),
        "total_stock": (
            Product.objects.aggregate(total=Sum("stock"))["total"] or 0
        ),
        "low_stock_count": Product.objects.filter(
            stock__lte=low_stock_threshold
        ).count(),
        "low_stock_threshold": low_stock_threshold,

        # Sales and orders overview
        "total_orders": Order.objects.count(),
        "pending_orders": Order.objects.filter(status="pending").count(),
        "paid_orders": Order.objects.filter(status="paid").count(),

        # Payment overview
        "pending_payments": Payment.objects.filter(status="pending").count(),
        "completed_payments": Payment.objects.filter(status="completed").count(),

        # Recent activity
        "recent_orders": Order.objects.order_by("-created_at")[:5],
        "recent_stock_movements": (
            StockMovement.objects
            .select_related("product", "created_by")
            .order_by("-created_at")[:5]
        ),
    }

    return render(request, "erp/dashboard.html", context)
