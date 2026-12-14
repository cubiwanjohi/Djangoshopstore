
from django.contrib import admin

from .models import Supplier

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):

    list_display = (
        "business_name",
        "contact_person",
        "phone",
        "email",
        "status",
        "created_at",
    )

    list_filter = ("status", "created_at")

    search_fields = (
        "business_name",
        "contact_person",
        "phone",
        "email",
        "kra_pin",
    )

    readonly_fields = ("created_at", "updated_at")
