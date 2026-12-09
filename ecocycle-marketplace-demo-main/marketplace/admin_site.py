from django.contrib.admin import AdminSite
from django.shortcuts import redirect
from django.urls import reverse
from urllib.parse import urlencode

from .models import EWasteListing, PickupRequest, PurchaseRequest, RecyclerProfile


class EcoCycleAdminSite(AdminSite):
    site_header = "EcoCycle Control Center"
    site_title = "EcoCycle Admin"
    index_title = "Operations overview"
    index_template = "marketplace/admin/index.html"

    def login(self, request, extra_context=None):
        if request.user.is_authenticated and request.user.is_staff:
            return super().login(request, extra_context)
        target = request.GET.get("next", "/admin/")
        return redirect(f"{reverse('login')}?{urlencode({'role': 'admin', 'next': target})}")

    def index(self, request, extra_context=None):
        stats = [
            {
                "label": "Pending pickups",
                "value": PickupRequest.objects.filter(status="Pending").count(),
                "hint": "Recycling requests to review",
                "tone": "amber",
                "url_name": "admin:marketplace_pickuprequest_changelist",
            },
            {
                "label": "Available listings",
                "value": EWasteListing.objects.filter(status="Available").count(),
                "hint": "Devices listed for reuse",
                "tone": "green",
                "url_name": "admin:marketplace_ewastelisting_changelist",
            },
            {
                "label": "Open buyer requests",
                "value": PurchaseRequest.objects.filter(
                    status__in=["Pending", "Accepted", "Handover Scheduled", "Awaiting Buyer Confirmation"]
                ).count(),
                "hint": "Orders still in progress",
                "tone": "blue",
                "url_name": "admin:marketplace_purchaserequest_changelist",
            },
            {
                "label": "Recycler approvals",
                "value": RecyclerProfile.objects.filter(application_status="Pending").count(),
                "hint": "Documents awaiting review",
                "tone": "purple",
                "url_name": "admin:marketplace_recyclerprofile_changelist",
            },
        ]
        context = {**(extra_context or {}), "ecocycle_stats": stats}
        return super().index(request, extra_context=context)
