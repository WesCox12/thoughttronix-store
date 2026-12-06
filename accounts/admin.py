from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Address, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Staff account recovery happens here: fix a customer's email or mark
    it verified. The model's constraints turn a clash with another
    account's verified address into a form error."""

    fieldsets = (
        *DjangoUserAdmin.fieldsets,
        (
            "Email verification",
            {"fields": ("email_verified", "pending_email", "email_claim_cleared")},
        ),
        ("ThoughtTronix", {"fields": ("job_title",)}),
    )
    list_display = ("username", "email", "email_verified", "job_title", "is_staff")
    list_filter = (*DjangoUserAdmin.list_filter, "email_verified")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    """Inspection only — saved addresses have no back-office tab."""

    list_display = ("user", "label", "street", "city", "state", "is_default")
    list_select_related = ("user",)
    search_fields = ("user__username", "street", "city")
