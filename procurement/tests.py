
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from django.urls import reverse
from inventory.models import StockMovement

from store.models import Product
from suppliers.models import Supplier

from .models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
)
from .services import (
    approve_purchase_order,
    cancel_purchase_order,
    receive_purchase_order_goods,
    submit_purchase_order,
)


User = get_user_model()


class ProcurementServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="procurement_test_user",
            password="test-password-123",
            is_staff=True,
        )

        self.supplier = Supplier.objects.create(
            business_name="Test Supplies Ltd",
            contact_person="John Supplier",
            email="supplier@example.com",
            phone="0712345678",
        )

        self.product = Product.objects.create(
            name="Test Product",
            description="Product used for procurement tests",
            price="1500.00",
            stock=10,
        )

        self.purchase_order = PurchaseOrder.objects.create(
            order_number="PO-TEST-001",
            supplier=self.supplier,
            created_by=self.user,
        )

        self.order_item = PurchaseOrderItem.objects.create(
            purchase_order=self.purchase_order,
            product=self.product,
            quantity_ordered=100,
            unit_cost="1000.00",
        )

    def submit_and_approve_order(self):
        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        return approve_purchase_order(
            purchase_order_id=self.purchase_order.pk,
            approved_by=self.user,
        )

    def receive(self, receipt_number, quantity):
        return receive_purchase_order_goods(
            purchase_order_id=self.purchase_order.pk,
            receipt_number=receipt_number,
            received_by=self.user,
            items=[
                {
                    "purchase_order_item_id": self.order_item.pk,
                    "quantity_received": quantity,
                }
            ],
        )

    def test_submit_purchase_order(self):
        result = submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        self.assertEqual(
            result.status,
            PurchaseOrder.Status.SUBMITTED,
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_cannot_submit_order_without_items(self):
        empty_order = PurchaseOrder.objects.create(
            order_number="PO-EMPTY-001",
            supplier=self.supplier,
            created_by=self.user,
        )

        with self.assertRaises(ValidationError):
            submit_purchase_order(
                purchase_order_id=empty_order.pk,
            )

    def test_cannot_submit_order_twice(self):
        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        with self.assertRaises(ValidationError):
            submit_purchase_order(
                purchase_order_id=self.purchase_order.pk,
            )

    def test_approve_purchase_order(self):
        result = self.submit_and_approve_order()

        self.assertEqual(
            result.status,
            PurchaseOrder.Status.APPROVED,
        )
        self.assertEqual(result.approved_by, self.user)
        self.assertIsNotNone(result.approved_at)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_cannot_approve_draft_order(self):
        with self.assertRaises(ValidationError):
            approve_purchase_order(
                purchase_order_id=self.purchase_order.pk,
                approved_by=self.user,
            )

    def test_receive_goods_increases_stock(self):
        self.submit_and_approve_order()

        receipt = self.receive("GRN-TEST-001", 20)

        self.product.refresh_from_db()
        self.order_item.refresh_from_db()
        self.purchase_order.refresh_from_db()

        self.assertEqual(self.product.stock, 30)
        self.assertEqual(self.order_item.quantity_received, 20)
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.PARTIALLY_RECEIVED,
        )

        self.assertEqual(receipt.receipt_number, "GRN-TEST-001")
        self.assertEqual(receipt.received_by, self.user)

        self.assertTrue(
            GoodsReceiptItem.objects.filter(
                goods_receipt=receipt,
                purchase_order_item=self.order_item,
                quantity_received=20,
            ).exists()
        )

    def test_multiple_partial_deliveries_complete_order(self):
        self.submit_and_approve_order()

        self.receive("GRN-TEST-002", 60)

        self.purchase_order.refresh_from_db()
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.PARTIALLY_RECEIVED,
        )

        self.receive("GRN-TEST-003", 40)

        self.product.refresh_from_db()
        self.order_item.refresh_from_db()
        self.purchase_order.refresh_from_db()

        self.assertEqual(self.product.stock, 110)
        self.assertEqual(self.order_item.quantity_received, 100)
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.RECEIVED,
        )

    def test_cannot_receive_more_than_ordered_quantity(self):
        self.submit_and_approve_order()

        with self.assertRaises(ValidationError):
            self.receive("GRN-TEST-004", 101)

        self.product.refresh_from_db()
        self.order_item.refresh_from_db()

        self.assertEqual(self.product.stock, 10)
        self.assertEqual(self.order_item.quantity_received, 0)
        self.assertFalse(
            GoodsReceipt.objects.filter(
                receipt_number="GRN-TEST-004"
            ).exists()
        )

    def test_cannot_receive_goods_before_approval(self):
        with self.assertRaises(ValidationError):
            self.receive("GRN-TEST-005", 10)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_cannot_receive_zero_quantity(self):
        self.submit_and_approve_order()

        with self.assertRaises(ValidationError):
            self.receive("GRN-TEST-006", 0)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_cannot_receive_same_order_item_twice_in_one_receipt(self):
        self.submit_and_approve_order()

        with self.assertRaises(ValidationError):
            receive_purchase_order_goods(
                purchase_order_id=self.purchase_order.pk,
                receipt_number="GRN-TEST-007",
                received_by=self.user,
                items=[
                    {
                        "purchase_order_item_id": self.order_item.pk,
                        "quantity_received": 10,
                    },
                    {
                        "purchase_order_item_id": self.order_item.pk,
                        "quantity_received": 10,
                    },
                ],
            )

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_receipt_number_must_be_unique(self):
        self.submit_and_approve_order()

        self.receive("GRN-TEST-008", 10)

        with self.assertRaises(ValidationError):
            self.receive("GRN-TEST-008", 10)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 20)

    def test_receiving_creates_inventory_stock_movement(self):
        self.submit_and_approve_order()

        self.receive("GRN-TEST-009", 15)

        movement = StockMovement.objects.get(
            product=self.product,
            movement_type=StockMovement.MovementType.IN,
            note__contains="GRN-TEST-009",
        )

        self.assertEqual(movement.quantity, 15)
        self.assertEqual(movement.created_by, self.user)
        self.assertIn(
            self.purchase_order.order_number,
            movement.note,
        )

    def test_cancel_draft_purchase_order(self):
        result = cancel_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        self.assertEqual(
            result.status,
            PurchaseOrder.Status.CANCELLED,
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_cannot_cancel_order_after_receiving_goods(self):
        self.submit_and_approve_order()
        self.receive("GRN-TEST-010", 10)

        with self.assertRaises(ValidationError):
            cancel_purchase_order(
                purchase_order_id=self.purchase_order.pk,
            )

    def test_receipt_requires_receiving_employee(self):
        self.submit_and_approve_order()

        with self.assertRaises(ValidationError):
            receive_purchase_order_goods(
                purchase_order_id=self.purchase_order.pk,
                receipt_number="GRN-TEST-011",
                received_by=None,
                items=[
                    {
                        "purchase_order_item_id": self.order_item.pk,
                        "quantity_received": 10,
                    }
                ],
            )

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)


class ProcurementViewTests(TestCase):

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="procurement_staff",
            password="test-password-123",
            is_staff=True,
        )

        self.customer_user = User.objects.create_user(
            username="procurement_customer",
            password="test-password-123",
            is_staff=False,
        )

        self.supplier = Supplier.objects.create(
            business_name="View Test Supplies",
            contact_person="Jane Supplier",
            email="viewtest@example.com",
            phone="0712345678",
        )

        self.product = Product.objects.create(
            name="View Test Product",
            description="Product for procurement view tests",
            price="1500.00",
            stock=10,
        )

        self.purchase_order = PurchaseOrder.objects.create(
            order_number="PO-VIEW-001",
            supplier=self.supplier,
            created_by=self.staff_user,
        )

        PurchaseOrderItem.objects.create(
            purchase_order=self.purchase_order,
            product=self.product,
            quantity_ordered=10,
            unit_cost="100.00",
        )

        self.client.force_login(self.staff_user)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()

        response = self.client.get(
            reverse("procurement:purchase_order_list")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_non_staff_user_cannot_access_purchase_order_list(self):
        self.client.force_login(self.customer_user)

        response = self.client.get(
            reverse("procurement:purchase_order_list")
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_user_can_view_purchase_order_list(self):
        response = self.client.get(
            reverse("procurement:purchase_order_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PO-VIEW-001")

    def test_staff_user_can_view_purchase_order_detail(self):
        response = self.client.get(
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PO-VIEW-001")

    def test_non_staff_user_cannot_view_purchase_order_detail(self):
        self.client.force_login(self.customer_user)

        response = self.client.get(
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_user_can_open_purchase_order_creation_page(self):
        response = self.client.get(
            reverse("procurement:purchase_order_create")
        )

        self.assertEqual(response.status_code, 200)

    def test_non_staff_user_cannot_open_purchase_order_creation_page(self):
        self.client.force_login(self.customer_user)

        response = self.client.get(
            reverse("procurement:purchase_order_create")
        )

        self.assertEqual(response.status_code, 403)

    def test_submit_action_requires_post(self):
        response = self.client.get(
            reverse(
                "procurement:purchase_order_submit",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertEqual(response.status_code, 405)

        self.purchase_order.refresh_from_db()
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.DRAFT,
        )

    def test_approve_action_requires_post(self):
        response = self.client.get(
            reverse(
                "procurement:purchase_order_approve",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertEqual(response.status_code, 405)

        self.purchase_order.refresh_from_db()
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.DRAFT,
        )

    def test_cancel_action_requires_post(self):
        response = self.client.get(
            reverse(
                "procurement:purchase_order_cancel",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertEqual(response.status_code, 405)

        self.purchase_order.refresh_from_db()
        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.DRAFT,
        )


    def test_staff_can_search_purchase_orders(self):
        response = self.client.get(
            reverse("procurement:purchase_order_list"),
            {"q": "PO-VIEW-001"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PO-VIEW-001")

    def test_staff_can_filter_purchase_orders_by_status(self):
        response = self.client.get(
            reverse("procurement:purchase_order_list"),
            {"status": PurchaseOrder.Status.DRAFT},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PO-VIEW-001")

    def test_staff_can_create_purchase_order(self):
        response = self.client.post(
            reverse("procurement:purchase_order_create"),
            {
                "order_number": "PO-VIEW-002",
                "supplier": self.supplier.pk,
                "order_date": "2026-12-17",
                "expected_delivery_date": "2026-12-24",
                "notes": "View creation test",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-product": self.product.pk,
                "items-0-quantity_ordered": "5",
                "items-0-unit_cost": "50.00",
            },
        )

        purchase_order = PurchaseOrder.objects.get(
            order_number="PO-VIEW-002"
        )

        self.assertRedirects(
            response,
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": purchase_order.pk},
            ),
        )

        self.assertEqual(purchase_order.created_by, self.staff_user)
        self.assertEqual(purchase_order.status, PurchaseOrder.Status.DRAFT)
        self.assertEqual(purchase_order.items.count(), 1)

    def test_staff_can_submit_purchase_order_through_view(self):
        response = self.client.post(
            reverse(
                "procurement:purchase_order_submit",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": self.purchase_order.pk},
            ),
        )

        self.purchase_order.refresh_from_db()

        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.SUBMITTED,
        )

    def test_staff_can_approve_purchase_order_through_view(self):
        from .services import submit_purchase_order

        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        response = self.client.post(
            reverse(
                "procurement:purchase_order_approve",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": self.purchase_order.pk},
            ),
        )

        self.purchase_order.refresh_from_db()

        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.APPROVED,
        )
        self.assertEqual(
            self.purchase_order.approved_by,
            self.staff_user,
        )

    def test_staff_can_cancel_purchase_order_through_view(self):
        response = self.client.post(
            reverse(
                "procurement:purchase_order_cancel",
                kwargs={"pk": self.purchase_order.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse(
                "procurement:purchase_order_detail",
                kwargs={"pk": self.purchase_order.pk},
            ),
        )

        self.purchase_order.refresh_from_db()

        self.assertEqual(
            self.purchase_order.status,
            PurchaseOrder.Status.CANCELLED,
        )

    def test_staff_can_record_goods_receipt_through_view(self):
        from .services import approve_purchase_order, submit_purchase_order

        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        approve_purchase_order(
            purchase_order_id=self.purchase_order.pk,
            approved_by=self.staff_user,
        )

        item = self.purchase_order.items.get()

        response = self.client.post(
            reverse(
                "procurement:goods_receipt_create",
                kwargs={"pk": self.purchase_order.pk},
            ),
            {
                "receipt_number": "GRN-VIEW-001",
                "received_date": "2026-12-17",
                "notes": "View receipt test",
                f"quantity_{item.pk}": "4",
            },
        )

        receipt = GoodsReceipt.objects.get(
            receipt_number="GRN-VIEW-001"
        )

        self.assertRedirects(
            response,
            reverse(
                "procurement:goods_receipt_detail",
                kwargs={"pk": receipt.pk},
            ),
        )

        self.product.refresh_from_db()
        item.refresh_from_db()

        self.assertEqual(self.product.stock, 14)
        self.assertEqual(item.quantity_received, 4)
        self.assertEqual(receipt.received_by, self.staff_user)

    def test_staff_can_view_goods_receipt_detail(self):
        from .services import approve_purchase_order, submit_purchase_order

        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        approve_purchase_order(
            purchase_order_id=self.purchase_order.pk,
            approved_by=self.staff_user,
        )

        item = self.purchase_order.items.get()

        from .services import receive_purchase_order_goods

        receipt = receive_purchase_order_goods(
            purchase_order_id=self.purchase_order.pk,
            receipt_number="GRN-VIEW-002",
            received_by=self.staff_user,
            items=[
                {
                    "purchase_order_item_id": item.pk,
                    "quantity_received": 2,
                }
            ],
        )

        response = self.client.get(
            reverse(
                "procurement:goods_receipt_detail",
                kwargs={"pk": receipt.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "GRN-VIEW-002")

    def test_non_staff_cannot_view_goods_receipt_detail(self):
        from .services import approve_purchase_order, receive_purchase_order_goods, submit_purchase_order

        submit_purchase_order(
            purchase_order_id=self.purchase_order.pk,
        )

        approve_purchase_order(
            purchase_order_id=self.purchase_order.pk,
            approved_by=self.staff_user,
        )

        item = self.purchase_order.items.get()

        receipt = receive_purchase_order_goods(
            purchase_order_id=self.purchase_order.pk,
            receipt_number="GRN-VIEW-003",
            received_by=self.staff_user,
            items=[
                {
                    "purchase_order_item_id": item.pk,
                    "quantity_received": 2,
                }
            ],
        )

        self.client.force_login(self.customer_user)

        response = self.client.get(
            reverse(
                "procurement:goods_receipt_detail",
                kwargs={"pk": receipt.pk},
            )
        )

        self.assertEqual(response.status_code, 403)
