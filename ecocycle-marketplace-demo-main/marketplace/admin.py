
from django.contrib import admin
from django import forms
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from .models import PickupRequest


@admin.register(PickupRequest)
class PickupRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "recycler",
        "category",
        "quantity",
        "area",
        "pickup_date",
        "time_slot",
        "status",
    )

    list_filter = ("status", "category", "pickup_date")
    search_fields = ("user__username", "address", "category")
    readonly_fields = (
        "id", "user", "recycler", "category", "quantity", "condition", "image",
        "address", "area", "contact_phone", "pickup_date", "time_slot", "status", "created_at",
    )
    ordering = ("-created_at",)

from .models import RecyclerProfile, PickupReview, EWasteListing, PurchaseRequest


class RecyclerProfileAdminForm(forms.ModelForm):
    class Meta:
        model = RecyclerProfile
        fields = "__all__"
        widgets = {
            "pan_document": forms.FileInput(),
            "cpcb_document": forms.FileInput(),
            "cto_document": forms.FileInput(),
            "authorization_document": forms.FileInput(),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("application_status") == "Approved":
            required_files = ("pan_document", "cpcb_document", "cto_document", "authorization_document")
            if not all(cleaned.get(name) for name in required_files) or not all(
                cleaned.get(name) for name in ("cpcb_registration_number", "pan_number", "service_area")
            ):
                raise forms.ValidationError("Cannot approve until PAN, service area, CPCB registration, PAN proof, CPCB certificate, CTO and authorization are present.")
        return cleaned

@admin.register(RecyclerProfile)
class RecyclerProfileAdmin(admin.ModelAdmin):
    form = RecyclerProfileAdminForm
    list_display = (
        "organization",
        "user",
        "phone",
        "application_status",
        "applied_at",
    )

    list_filter = ("application_status",)
    search_fields = ("organization", "user__username", "phone", "pan_number", "cpcb_registration_number")
    readonly_fields = ("documents_for_review", "applied_at")
    ordering = ("-applied_at",)
    actions = ("approve_complete_applications",)

    fieldsets = (
        ("Account & organization", {"fields": ("user", "organization", "phone", "address", "service_area")} ),
        ("Registration details", {"fields": ("pan_number", "gst_number", "cpcb_registration_number", "processing_capacity")} ),
        ("Uploaded proof", {"fields": ("pan_document", "cpcb_document", "cto_document", "authorization_document", "documents_for_review")} ),
        ("Admin review", {"fields": ("application_status", "approved", "review_notes", "applied_at")} ),
    )

    @admin.display(description="Documents for review")
    def documents_for_review(self, obj):
        if not obj.pk:
            return "Save the application before opening uploaded documents."
        doc_fields = (
            ("PAN proof", "pan_document"), ("CPCB registration", "cpcb_document"),
            ("CTO", "cto_document"), ("SPCB authorization", "authorization_document"),
        )
        links = []
        for label, field_name in doc_fields:
            if getattr(obj, field_name):
                href = reverse("recycler_document", args=(obj.pk, field_name))
                links.append((href, label))
        return format_html_join("<br>", '<a href="{}">{} · open private file</a>', links) if links else "No files uploaded"

    @admin.action(description="Approve selected complete applications")
    def approve_complete_applications(self, request, queryset):
        required_files = ("pan_document", "cpcb_document", "cto_document", "authorization_document")
        approved, skipped = 0, 0
        for profile in queryset:
            complete = all(bool(getattr(profile, name)) for name in required_files)
            complete = complete and bool(profile.cpcb_registration_number and profile.pan_number and profile.service_area)
            if complete:
                profile.approved = True
                profile.application_status = "Approved"
                profile.save(update_fields=("approved", "application_status"))
                approved += 1
            else:
                skipped += 1
        if approved:
            self.message_user(request, f"Approved {approved} complete application(s).")
        if skipped:
            self.message_user(request, f"Skipped {skipped}: required documents or details are missing.", level="WARNING")

    def save_model(self, request, obj, form, change):
        obj.approved = obj.application_status == "Approved"
        super().save_model(request, obj, form, change)


@admin.register(PickupReview)
class PickupReviewAdmin(admin.ModelAdmin):
    list_display = ("pickup", "user", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("user__username", "comment")


@admin.register(EWasteListing)
class EWasteListingAdmin(admin.ModelAdmin):
    list_display = ("title", "seller", "asking_price", "status", "created_at")
    list_filter = ("status", "category", "condition")
    search_fields = ("title", "seller__username", "location")


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ("order_number", "item_title", "buyer", "seller_name", "status", "created_at", "completed_at")
    list_filter = ("status", "created_at")
    search_fields = ("item_title", "listing__title", "buyer__username", "listing__seller__username")
    readonly_fields = ("order_number", "created_at", "updated_at", "completed_at")
    list_select_related = ("listing", "buyer", "listing__seller")

    @admin.display(description="Seller")
    def seller_name(self, obj):
        return obj.listing.seller.get_full_name() or obj.listing.seller.username


from .models import OrderMessage


@admin.register(OrderMessage)
class OrderMessageAdmin(admin.ModelAdmin):
    list_display = ("order", "sender", "created_at")
    list_filter = ("created_at",)
    search_fields = ("order__item_title", "sender__username", "body")
    readonly_fields = ("created_at",)
