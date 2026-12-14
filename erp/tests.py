
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from store.models import Product


User = get_user_model()


class ErpDashboardTests(TestCase):

    def setUp(self):
        self.dashboard_url = reverse("erp:dashboard")

        self.product = Product.objects.create(
            name="Test Product",
            description="ERP dashboard test product",
            price="100.00",
            stock=20,
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            reverse("customers:customer_login"),
            response.url,
        )

    def test_normal_customer_cannot_access_dashboard(self):
        customer = User.objects.create_user(
            username="testcustomer",
            password="TestPassword123!",
        )

        self.client.force_login(customer)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 403)

    def test_staff_user_can_access_dashboard(self):
        staff = User.objects.create_user(
            username="teststaff",
            password="TestPassword123!",
            is_staff=True,
        )

        self.client.force_login(staff)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "erp/dashboard.html")
        self.assertEqual(response.context["total_products"], 1)
        self.assertEqual(response.context["total_stock"], 20)
