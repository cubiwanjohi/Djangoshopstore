
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django import forms

from .models import Supplier


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            "business_name",
            "contact_person",
            "email",
            "phone",
            "address",
            "kra_pin",
            "notes",
            "status",
        ]


def staff_required(view_func):
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden(
                "You do not have permission to access supplier management."
            )
        return view_func(request, *args, **kwargs)
    return wrapper


@staff_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    search_query = request.GET.get("q", "").strip()

    if search_query:
        suppliers = suppliers.filter(
            business_name__icontains=search_query
        ) | suppliers.filter(
            contact_person__icontains=search_query
        ) | suppliers.filter(
            phone__icontains=search_query
        )

    context = {
        "suppliers": suppliers.distinct(),
        "search_query": search_query,
        "total_suppliers": Supplier.objects.count(),
        "active_suppliers": Supplier.objects.filter(
            status=Supplier.Status.ACTIVE
        ).count(),
        "inactive_suppliers": Supplier.objects.filter(
            status=Supplier.Status.INACTIVE
        ).count(),
    }
    return render(request, "suppliers/supplier_list.html", context)


@staff_required
def supplier_create(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("suppliers:list")
    else:
        form = SupplierForm()

    return render(
        request,
        "suppliers/supplier_form.html",
        {"form": form, "page_title": "Add Supplier"},
    )


@staff_required
def supplier_update(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == "POST":
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            return redirect("suppliers:list")
    else:
        form = SupplierForm(instance=supplier)

    return render(
        request,
        "suppliers/supplier_form.html",
        {
            "form": form,
            "supplier": supplier,
            "page_title": "Edit Supplier",
        },
    )
