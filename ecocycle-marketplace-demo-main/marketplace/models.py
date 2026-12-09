
from django.db import models
from django.contrib.auth.models import User
from .storage import PrivateDocumentStorage


class PickupRequest(models.Model):
    CATEGORY_CHOICES = [
        ("Mobile", "Mobile"),
        ("Laptop", "Laptop"),
        ("Computer", "Computer"),
        ("Battery", "Battery"),
        ("Television", "Television"),
        ("Other", "Other"),
    ]

    CONDITION_CHOICES = [
        ("Working", "Working"),
        ("Damaged", "Damaged"),
        ("Not Working", "Not Working"),
    ]

    STATUS_CHOICES = [
        ("Pending", "Available for recycler"),
        ("Accepted", "Accepted by recycler"),
        ("Processing", "Pickup in progress"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="pickup_requests")
    recycler = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_pickups", limit_choices_to={"recyclerprofile__approved": True},
    )
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    quantity = models.PositiveIntegerField()
    condition = models.CharField(max_length=30, choices=CONDITION_CHOICES)
    image = models.ImageField(upload_to="ewaste/", blank=True, null=True)
    address = models.TextField()
    area = models.CharField(max_length=120, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    pickup_date = models.DateField()
    time_slot = models.CharField(max_length=30)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category} - {self.user.username}"


class RecyclerProfile(models.Model):
    APPLICATION_STATUS = [
        ("Pending", "Pending review"),
        ("Changes Needed", "Changes needed"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )
    phone = models.CharField(max_length=15)
    organization = models.CharField(max_length=150)
    address = models.TextField()
    service_area = models.CharField(max_length=150, blank=True)
    pan_number = models.CharField(max_length=20, blank=True)
    gst_number = models.CharField(max_length=20, blank=True)
    cpcb_registration_number = models.CharField(max_length=80, blank=True)
    processing_capacity = models.CharField(max_length=80, blank=True)
    pan_document = models.FileField(upload_to="recycler_documents/", storage=PrivateDocumentStorage(), blank=True)
    cpcb_document = models.FileField(upload_to="recycler_documents/", storage=PrivateDocumentStorage(), blank=True)
    cto_document = models.FileField(upload_to="recycler_documents/", storage=PrivateDocumentStorage(), blank=True)
    authorization_document = models.FileField(upload_to="recycler_documents/", storage=PrivateDocumentStorage(), blank=True)
    approved = models.BooleanField(default=False)
    application_status = models.CharField(max_length=24, choices=APPLICATION_STATUS, default="Pending")
    review_notes = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.organization} - {self.application_status}"

class PickupReview(models.Model):
    pickup = models.OneToOneField(
        PickupRequest,
        on_delete=models.CASCADE,
        related_name="review"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.rating}/5"


class PickupMessage(models.Model):
    pickup = models.ForeignKey(
        PickupRequest,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.username} - Pickup #{self.pickup_id}"


class EWasteListing(models.Model):
    STATUS_CHOICES = [
        ("Available", "Available"),
        ("Reserved", "Reserved"),
        ("Sold", "Sold"),
    ]

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="ewaste_listings",
    )
    title = models.CharField(max_length=120)
    category = models.CharField(max_length=50, choices=PickupRequest.CATEGORY_CHOICES)
    condition = models.CharField(max_length=30, choices=PickupRequest.CONDITION_CHOICES)
    description = models.TextField()
    asking_price = models.DecimalField(max_digits=10, decimal_places=2)
    location = models.CharField(max_length=120)
    image = models.ImageField(upload_to="listings/")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Available")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.status}"


class PurchaseRequest(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Declined", "Declined"),
        ("Handover Scheduled", "Handover Scheduled"),
        ("Awaiting Buyer Confirmation", "Awaiting Buyer Confirmation"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]
    HANDOVER_CHOICES = [
        ("Meetup", "Meet up in person"),
        ("Delivery", "Seller delivery"),
    ]

    listing = models.ForeignKey(
        EWasteListing,
        on_delete=models.PROTECT,
        related_name="purchase_requests",
    )
    buyer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="purchase_requests",
    )
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="Pending")
    item_title = models.CharField(max_length=120, blank=True)
    agreed_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    handover_method = models.CharField(max_length=20, choices=HANDOVER_CHOICES, blank=True)
    handover_location = models.CharField(max_length=240, blank=True)
    buyer_address = models.TextField(blank=True)
    handover_date = models.DateField(null=True, blank=True)
    handover_time = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    @property
    def order_number(self):
        if self.pk and self.created_at:
            return f"EC-{self.created_at:%Y%m}-{self.pk:06d}"
        return "Pending order"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["listing", "buyer"],
                name="unique_buyer_request_per_listing",
            ),
        ]

    def __str__(self):
        return f"{self.buyer.username} -> {self.item_title or self.listing.title} ({self.status})"


class OrderMessage(models.Model):
    order = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.username} - {self.order.order_number}"
