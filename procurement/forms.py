
from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory

from store.models import Product
from suppliers.models import Supplier

from .models import PurchaseOrder, PurchaseOrderItem


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = [
            "order_number",
            "supplier",
            "order_date",
            "expected_delivery_date",
            "notes",
        ]

        widgets = {
            "order_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "expected_delivery_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "notes": forms.Textarea(
                attrs={"rows": 3}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["supplier"].queryset = Supplier.objects.filter(
            status=Supplier.Status.ACTIVE
        )


class PurchaseOrderItemForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrderItem
        fields = [
            "product",
            "quantity_ordered",
            "unit_cost",
        ]

        widgets = {
            "quantity_ordered": forms.NumberInput(
                attrs={"min": 1}
            ),
            "unit_cost": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = Product.objects.order_by(
            "name"
        )

    def clean_quantity_ordered(self):
        quantity = self.cleaned_data["quantity_ordered"]

        if quantity < 1:
            raise ValidationError(
                "Order quantity must be at least 1."
            )

        return quantity

    def clean_unit_cost(self):
        unit_cost = self.cleaned_data["unit_cost"]

        if unit_cost <= 0:
            raise ValidationError(
                "Unit cost must be greater than zero."
            )

        return unit_cost


class BasePurchaseOrderItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        products = []

        for form in self.forms:
            if not form.cleaned_data:
                continue

            if form.cleaned_data.get("DELETE"):
                continue

            product = form.cleaned_data.get("product")

            if product:
                products.append(product.pk)

        if len(products) != len(set(products)):
            raise ValidationError(
                "A product can only appear once in a purchase order."
            )

        if not products:
            raise ValidationError(
                "A purchase order must contain at least one product."
            )


PurchaseOrderItemFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderItem,
    form=PurchaseOrderItemForm,
    formset=BasePurchaseOrderItemFormSet,
    extra=1,
    can_delete=True,
)
