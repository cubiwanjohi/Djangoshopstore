
from django.db import models

class Supplier(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    business_name = models.CharField(max_length=200)

    contact_person = models.CharField(max_length=150)

    email = models.EmailField(blank=True)

    phone = models.CharField(max_length=30)

    address = models.TextField(blank=True)

    kra_pin = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="KRA PIN",
    )

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["business_name"]

    def __str__(self):
        return self.business_name
