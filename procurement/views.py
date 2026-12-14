
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import PurchaseOrderForm, PurchaseOrderItemFormSet
from .models import GoodsReceipt, PurchaseOrder
from .services import (
    approve_purchase_order,
    cancel_purchase_order,
    receive_purchase_order_goods,
    submit_purchase_order,
)


def staff_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden(
                "You do not have permission to access Procurement."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


@staff_required
def purchase_order_list(request):
    purchase_orders = PurchaseOrder.objects.select_related(
        "supplier",
        "created_by",
        "approved_by",
    ).order_by("-created_at")

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        purchase_orders = purchase_orders.filter(
            Q(order_number__icontains=search)
            | Q(supplier__business_name__icontains=search)
        )

    valid_statuses = PurchaseOrder.Status.values

    if status in valid_statuses:
        purchase_orders = purchase_orders.filter(status=status)

    context = {
        "purchase_orders": purchase_orders,
        "search": search,
        "selected_status": status,
        "statuses": PurchaseOrder.Status.choices,
    }

    return render(
        request,
        "procurement/purchase_order_list.html",
        context,
    )


@staff_required
def purchase_order_create(request):
    if request.method == "POST":
        form = PurchaseOrderForm(request.POST)
        formset = PurchaseOrderItemFormSet(
            request.POST,
            prefix="items",
        )

        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    purchase_order = form.save(commit=False)
                    purchase_order.created_by = request.user
                    purchase_order.status = PurchaseOrder.Status.DRAFT
                    purchase_order.save()

                    formset.instance = purchase_order
                    formset.save()

                messages.success(
                    request,
                    "Purchase order created successfully.",
                )

                return redirect(
                    "procurement:purchase_order_detail",
                    pk=purchase_order.pk,
                )

            except ValidationError as exc:
                form.add_error(None, exc)

    else:
        form = PurchaseOrderForm()
        formset = PurchaseOrderItemFormSet(prefix="items")

    return render(
        request,
        "procurement/purchase_order_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Create Purchase Order",
        },
    )


@staff_required
def purchase_order_detail(request, pk):
    purchase_order = get_object_or_404(
        PurchaseOrder.objects.select_related(
            "supplier",
            "created_by",
            "approved_by",
        ).prefetch_related(
            "items__product",
            "goods_receipts__items",
        ),
        pk=pk,
    )

    return render(
        request,
        "procurement/purchase_order_detail.html",
        {
            "purchase_order": purchase_order,
            "can_edit": purchase_order.status == PurchaseOrder.Status.DRAFT,
            "receipts": purchase_order.goods_receipts.all(),
        },
    )


@staff_required
def purchase_order_update(request, pk):
    purchase_order = get_object_or_404(
        PurchaseOrder,
        pk=pk,
    )

    if purchase_order.status != PurchaseOrder.Status.DRAFT:
        messages.error(
            request,
            "Only draft purchase orders can be edited.",
        )
        return redirect(
            "procurement:purchase_order_detail",
            pk=purchase_order.pk,
        )

    if request.method == "POST":
        form = PurchaseOrderForm(
            request.POST,
            instance=purchase_order,
        )
        formset = PurchaseOrderItemFormSet(
            request.POST,
            instance=purchase_order,
            prefix="items",
        )

        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    form.save()
                    formset.save()

                messages.success(
                    request,
                    "Purchase order updated successfully.",
                )

                return redirect(
                    "procurement:purchase_order_detail",
                    pk=purchase_order.pk,
                )

            except ValidationError as exc:
                form.add_error(None, exc)

    else:
        form = PurchaseOrderForm(instance=purchase_order)
        formset = PurchaseOrderItemFormSet(
            instance=purchase_order,
            prefix="items",
        )

    return render(
        request,
        "procurement/purchase_order_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Edit Purchase Order",
            "purchase_order": purchase_order,
        },
    )


@staff_required
@require_POST
def purchase_order_submit(request, pk):
    purchase_order = get_object_or_404(PurchaseOrder, pk=pk)

    try:
        submit_purchase_order(
            purchase_order_id=purchase_order.pk,
        )
        messages.success(
            request,
            "Purchase order submitted successfully.",
        )

    except ValidationError as exc:
        messages.error(request, str(exc))

    return redirect(
        "procurement:purchase_order_detail",
        pk=purchase_order.pk,
    )


@staff_required
@require_POST
def purchase_order_approve(request, pk):
    purchase_order = get_object_or_404(PurchaseOrder, pk=pk)

    try:
        approve_purchase_order(
            purchase_order_id=purchase_order.pk,
            approved_by=request.user,
        )
        messages.success(
            request,
            "Purchase order approved successfully.",
        )

    except ValidationError as exc:
        messages.error(request, str(exc))

    return redirect(
        "procurement:purchase_order_detail",
        pk=purchase_order.pk,
    )


@staff_required
@require_POST
def purchase_order_cancel(request, pk):
    purchase_order = get_object_or_404(PurchaseOrder, pk=pk)

    try:
        cancel_purchase_order(
            purchase_order_id=purchase_order.pk,
        )
        messages.success(
            request,
            "Purchase order cancelled successfully.",
        )

    except ValidationError as exc:
        messages.error(request, str(exc))

    return redirect(
        "procurement:purchase_order_detail",
        pk=purchase_order.pk,
    )


@staff_required
def goods_receipt_create(request, pk):
    purchase_order = get_object_or_404(
        PurchaseOrder.objects.prefetch_related(
            "items__product",
        ),
        pk=pk,
    )

    if purchase_order.status not in (
        PurchaseOrder.Status.APPROVED,
        PurchaseOrder.Status.PARTIALLY_RECEIVED,
    ):
        messages.error(
            request,
            "Goods can only be received against an approved purchase order.",
        )
        return redirect(
            "procurement:purchase_order_detail",
            pk=purchase_order.pk,
        )

    outstanding_items = purchase_order.items.filter(
        quantity_received__lt=F("quantity_ordered")
    )

    if request.method == "POST":
        receipt_number = request.POST.get(
            "receipt_number",
            "",
        ).strip()

        received_date = request.POST.get("received_date") or None
        notes = request.POST.get("notes", "").strip()

        receipt_items = []

        for item in outstanding_items:
            quantity_value = request.POST.get(
                f"quantity_{item.pk}",
                "",
            ).strip()

            if not quantity_value:
                continue

            try:
                quantity = int(quantity_value)
            except (TypeError, ValueError):
                messages.error(
                    request,
                    f"Enter a valid quantity for {item.product.name}.",
                )
                return render(
                    request,
                    "procurement/goods_receipt_form.html",
                    {
                        "purchase_order": purchase_order,
                        "outstanding_items": outstanding_items,
                        "receipt_number": receipt_number,
                        "received_date": received_date,
                        "notes": notes,
                    },
                )

            receipt_items.append(
                {
                    "purchase_order_item_id": item.pk,
                    "quantity_received": quantity,
                }
            )

        try:
            receipt = receive_purchase_order_goods(
                purchase_order_id=purchase_order.pk,
                receipt_number=receipt_number,
                received_by=request.user,
                items=receipt_items,
                notes=notes,
                received_date=received_date,
            )

            messages.success(
                request,
                "Goods received successfully. Inventory has been updated.",
            )

            return redirect(
                "procurement:goods_receipt_detail",
                pk=receipt.pk,
            )

        except (ValidationError, ValueError) as exc:
            messages.error(request, str(exc))

        except Exception:
            messages.error(
                request,
                "The receipt could not be processed. No inventory changes were saved.",
            )

    return render(
        request,
        "procurement/goods_receipt_form.html",
        {
            "purchase_order": purchase_order,
            "outstanding_items": outstanding_items,
        },
    )


@staff_required
def goods_receipt_detail(request, pk):
    receipt = get_object_or_404(
        GoodsReceipt.objects.select_related(
            "purchase_order",
            "purchase_order__supplier",
            "received_by",
        ).prefetch_related(
            "items__purchase_order_item__product",
        ),
        pk=pk,
    )

    return render(
        request,
        "procurement/goods_receipt_detail.html",
        {"receipt": receipt},
    )
