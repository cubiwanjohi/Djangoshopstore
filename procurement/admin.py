
from django.contrib import admin

from .models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
)


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1
    readonly_fields = ("quantity_received",)
    fields = (
        "product",
        "quantity_ordered",
        "unit_cost",
        "quantity_received",
    )

    def has_add_permission(self, request, obj=None):
        if obj and obj.status != PurchaseOrder.Status.DRAFT:
            return False
        return super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if obj and obj.status != PurchaseOrder.Status.DRAFT:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and obj.status != PurchaseOrder.Status.DRAFT:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "supplier",
        "status",
        "order_date",
        "expected_delivery_date",
        "created_by",
    )

    list_filter = (
        "status",
        "order_date",
    )

    search_fields = (
        "order_number",
        "supplier__business_name",
    )

    readonly_fields = (
        "status",
        "approved_by",
        "approved_at",
        "created_at",
        "updated_at",
    )

    fields = (
        "order_number",
        "supplier",
        "status",
        "order_date",
        "expected_delivery_date",
        "notes",
        "created_by",
        "approved_by",
        "approved_at",
        "created_at",
        "updated_at",
    )

    inlines = [PurchaseOrderItemInline]

    def has_delete_permission(self, request, obj=None):
        # Preserve purchase-order history.
        return False


class GoodsReceiptItemInline(admin.TabularInline):
    model = GoodsReceiptItem
    extra = 0
    can_delete = False
    readonly_fields = (
        "purchase_order_item",
        "quantity_received",
    )

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(GoodsReceipt)
class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "receipt_number",
        "purchase_order",
        "received_date",
        "received_by",
    )

    list_filter = ("received_date",)

    search_fields = (
        "receipt_number",
        "purchase_order__order_number",
    )

    readonly_fields = (
        "purchase_order",
        "receipt_number",
        "received_by",
        "received_date",
        "notes",
        "created_at",
    )

    fields = (
        "purchase_order",
        "receipt_number",
        "received_by",
        "received_date",
        "notes",
        "created_at",
    )

    inlines = [GoodsReceiptItemInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        # Receipts are inspection-only in Admin.
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PurchaseOrderItem)
class PurchaseOrderItemAdmin(admin.ModelAdmin):
    list_display = (
        "purchase_order",
        "product",
        "quantity_ordered",
        "quantity_received",
        "unit_cost",
    )

    list_filter = ("purchase_order__status",)

    search_fields = (
        "purchase_order__order_number",
        "product__name",
    )

    readonly_fields = (
        "purchase_order",
        "product",
        "quantity_ordered",
        "quantity_received",
        "unit_cost",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(GoodsReceiptItem)
class GoodsReceiptItemAdmin(admin.ModelAdmin):
    list_display = (
        "goods_receipt",
        "purchase_order_item",
        "quantity_received",
    )

    readonly_fields = (
        "goods_receipt",
        "purchase_order_item",
        "quantity_received",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
