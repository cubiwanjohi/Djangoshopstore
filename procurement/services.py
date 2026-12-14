
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from inventory.models import StockMovement
from inventory.services import adjust_stock

from .models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
)


@transaction.atomic
def submit_purchase_order(*, purchase_order_id):
    """Submit a draft purchase order for approval."""

    purchase_order = PurchaseOrder.objects.select_for_update().get(
        pk=purchase_order_id
    )

    if purchase_order.status != PurchaseOrder.Status.DRAFT:
        raise ValidationError(
            "Only draft purchase orders can be submitted."
        )

    if not purchase_order.items.exists():
        raise ValidationError(
            "Add at least one product before submitting."
        )

    purchase_order.status = PurchaseOrder.Status.SUBMITTED
    purchase_order.save(update_fields=["status", "updated_at"])

    return purchase_order


@transaction.atomic
def approve_purchase_order(*, purchase_order_id, approved_by):
    """Approve a submitted purchase order."""

    purchase_order = PurchaseOrder.objects.select_for_update().get(
        pk=purchase_order_id
    )

    if purchase_order.status != PurchaseOrder.Status.SUBMITTED:
        raise ValidationError(
            "Only submitted purchase orders can be approved."
        )

    if not purchase_order.items.exists():
        raise ValidationError(
            "A purchase order must contain items."
        )

    purchase_order.status = PurchaseOrder.Status.APPROVED
    purchase_order.approved_by = approved_by
    purchase_order.approved_at = timezone.now()

    purchase_order.save(
        update_fields=[
            "status",
            "approved_by",
            "approved_at",
            "updated_at",
        ]
    )

    return purchase_order


@transaction.atomic
def cancel_purchase_order(*, purchase_order_id):
    """Cancel a purchase order that has not received any goods."""

    purchase_order = PurchaseOrder.objects.select_for_update().get(
        pk=purchase_order_id
    )

    allowed_statuses = (
        PurchaseOrder.Status.DRAFT,
        PurchaseOrder.Status.SUBMITTED,
        PurchaseOrder.Status.APPROVED,
    )

    if purchase_order.status not in allowed_statuses:
        raise ValidationError(
            "This purchase order cannot be cancelled."
        )

    if purchase_order.items.filter(
        quantity_received__gt=0
    ).exists():
        raise ValidationError(
            "A purchase order with received goods cannot be cancelled."
        )

    purchase_order.status = PurchaseOrder.Status.CANCELLED
    purchase_order.save(update_fields=["status", "updated_at"])

    return purchase_order


@transaction.atomic
def receive_purchase_order_goods(
    *,
    purchase_order_id,
    receipt_number,
    received_by,
    items,
    notes="",
    received_date=None,
):
    """
    Receive goods against an approved purchase order.

    Expected items format:

    [
        {
            "purchase_order_item_id": 1,
            "quantity_received": 10,
        },
        {
            "purchase_order_item_id": 2,
            "quantity_received": 5,
        },
    ]

    Stock updates, receipt records and purchase order quantities
    are committed together or rolled back together.
    """

    # Lock the purchase order to prevent simultaneous receipts
    # from exceeding the ordered quantities.
    purchase_order = PurchaseOrder.objects.select_for_update().get(
        pk=purchase_order_id
    )

    allowed_statuses = (
        PurchaseOrder.Status.APPROVED,
        PurchaseOrder.Status.PARTIALLY_RECEIVED,
    )

    if purchase_order.status not in allowed_statuses:
        raise ValidationError(
            "Goods can only be received against an approved "
            "purchase order."
        )

    if received_by is None:
        raise ValidationError(
            "The employee receiving the goods must be specified."
        )

    if not receipt_number or not receipt_number.strip():
        raise ValidationError(
            "A receipt number is required."
        )

    if not items:
        raise ValidationError(
            "At least one receipt item is required."
        )

    if GoodsReceipt.objects.filter(
        receipt_number=receipt_number
    ).exists():
        raise ValidationError(
            "This receipt number already exists."
        )

    # Validate input and prevent duplicate purchase order items.
    seen_item_ids = set()
    requested_quantities = []

    for item_data in items:
        if not isinstance(item_data, dict):
            raise ValidationError(
                "Each receipt item must be a dictionary."
            )

        item_id = item_data.get("purchase_order_item_id")
        quantity = item_data.get("quantity_received")

        if (
            not isinstance(item_id, int)
            or isinstance(item_id, bool)
            or item_id < 1
        ):
            raise ValidationError(
                "Invalid purchase order item ID."
            )

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity < 1
        ):
            raise ValidationError(
                "Received quantity must be a positive whole number."
            )

        if item_id in seen_item_ids:
            raise ValidationError(
                "A purchase order item cannot appear twice "
                "in one receipt."
            )

        seen_item_ids.add(item_id)
        requested_quantities.append((item_id, quantity))

    # Lock all requested order items in a consistent order.
    item_ids = sorted(seen_item_ids)

    order_items = list(
        PurchaseOrderItem.objects.select_for_update()
        .select_related("product")
        .filter(
            purchase_order=purchase_order,
            pk__in=item_ids,
        )
        .order_by("pk")
    )

    order_items_by_id = {
        order_item.pk: order_item
        for order_item in order_items
    }

    if len(order_items_by_id) != len(item_ids):
        raise ValidationError(
            "One or more receipt items do not belong "
            "to this purchase order."
        )

    # Validate all quantities before creating records or updating stock.
    validated_items = []

    for item_id, quantity in requested_quantities:
        order_item = order_items_by_id[item_id]

        outstanding_quantity = (
            order_item.quantity_ordered
            - order_item.quantity_received
        )

        if quantity > outstanding_quantity:
            raise ValidationError(
                f"Cannot receive {quantity} units of "
                f"{order_item.product.name}. "
                f"Only {outstanding_quantity} units remain outstanding."
            )

        validated_items.append((order_item, quantity))

    # Create the goods receipt.
    receipt_fields = {
        "purchase_order": purchase_order,
        "receipt_number": receipt_number.strip(),
        "received_by": received_by,
        "notes": notes,
    }

    if received_date is not None:
        receipt_fields["received_date"] = received_date

    receipt = GoodsReceipt.objects.create(**receipt_fields)

    # Record received quantities and increase inventory.
    for order_item, quantity in validated_items:

        GoodsReceiptItem.objects.create(
            goods_receipt=receipt,
            purchase_order_item=order_item,
            quantity_received=quantity,
        )

        order_item.quantity_received += quantity

        order_item.save(
            update_fields=["quantity_received"]
        )

        # Use the existing inventory service.
        adjust_stock(
            product_id=order_item.product_id,
            movement_type=StockMovement.MovementType.IN,
            quantity=quantity,
            note=(
                f"Purchase Order: {purchase_order.order_number}; "
                f"Goods Receipt: {receipt.receipt_number}"
            ),
            created_by=received_by,
        )

    # Determine whether the purchase order is fully received.
    outstanding_items_exist = purchase_order.items.filter(
        quantity_received__lt=F("quantity_ordered")
    ).exists()

    if outstanding_items_exist:
        purchase_order.status = (
            PurchaseOrder.Status.PARTIALLY_RECEIVED
        )
    else:
        purchase_order.status = PurchaseOrder.Status.RECEIVED

    purchase_order.save(
        update_fields=["status", "updated_at"]
    )

    return receipt
