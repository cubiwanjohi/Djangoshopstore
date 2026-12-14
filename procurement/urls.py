
from django.urls import path

from . import views

app_name = "procurement"

urlpatterns = [
    path(
        "",
        views.purchase_order_list,
        name="purchase_order_list",
    ),
    path(
        "create/",
        views.purchase_order_create,
        name="purchase_order_create",
    ),
    path(
        "<int:pk>/",
        views.purchase_order_detail,
        name="purchase_order_detail",
    ),
    path(
        "<int:pk>/edit/",
        views.purchase_order_update,
        name="purchase_order_update",
    ),
    path(
        "<int:pk>/submit/",
        views.purchase_order_submit,
        name="purchase_order_submit",
    ),
    path(
        "<int:pk>/approve/",
        views.purchase_order_approve,
        name="purchase_order_approve",
    ),
    path(
        "<int:pk>/cancel/",
        views.purchase_order_cancel,
        name="purchase_order_cancel",
    ),
    path(
        "<int:pk>/receive/",
        views.goods_receipt_create,
        name="goods_receipt_create",
    ),
    path(
        "receipts/<int:pk>/",
        views.goods_receipt_detail,
        name="goods_receipt_detail",
    ),
]
