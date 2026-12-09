
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import (
    PickupRequest,
    PickupMessage,
    RecyclerProfile,
    PickupReview,
    EWasteListing,
    PurchaseRequest,
    OrderMessage,
)


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label="Gmail Address"
    )

    class Meta:
        model = User
        fields = ["email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        email = self.cleaned_data["email"].strip().lower()
        user.email = email
        user.username = email

        if commit:
            user.save()

        return user


class PickupRequestForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["area"].required = True
        self.fields["contact_phone"].required = True
    
    def clean_pickup_date(self):
        from datetime import date

        pickup_date = self.cleaned_data["pickup_date"]

        if pickup_date < date.today():
            raise forms.ValidationError(
                "Pickup date cannot be in the past. Please select today or a future date."
            )

        return pickup_date

    class Meta:
        model = PickupRequest
        fields = [
            "category",
            "quantity",
            "condition",
            "image",
            "address",
            "area",
            "contact_phone",
            "pickup_date",
            "time_slot",
        ]

        widgets = {
            "pickup_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "address": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Enter pickup address"
                }
            ),
            "area": forms.TextInput(attrs={"placeholder": "Area / locality, e.g. Sector 18, Noida"}),
            "contact_phone": forms.TextInput(attrs={"placeholder": "Phone number for pickup coordination", "inputmode": "tel"}),
        }


class RecyclerRegistrationForm(forms.ModelForm):
    email = forms.EmailField(label="Gmail Address")

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        editing = bool(self.instance and self.instance.pk)
        for field_name in ("service_area", "pan_number", "cpcb_registration_number", "processing_capacity"):
            self.fields[field_name].required = True
        self.fields["password"].required = not editing
        for field_name in ("pan_document", "cpcb_document", "cto_document", "authorization_document"):
            self.fields[field_name].required = not (editing and getattr(self.instance, field_name))
            self.fields[field_name].widget.attrs["accept"] = ".pdf,.png,.jpg,.jpeg"

    def clean(self):
        cleaned = super().clean()
        for field_name in ("pan_document", "cpcb_document", "cto_document", "authorization_document"):
            document = cleaned.get(field_name)
            if document and document.size > 10 * 1024 * 1024:
                self.add_error(field_name, "Each document must be 10 MB or smaller.")
            if document and not document.name.lower().endswith((".pdf", ".png", ".jpg", ".jpeg")):
                self.add_error(field_name, "Upload a PDF, PNG, or JPG document.")
        return cleaned

    class Meta:
        model = RecyclerProfile
        fields = [
            "organization", "phone", "address", "service_area", "pan_number",
            "gst_number", "cpcb_registration_number", "processing_capacity",
            "pan_document", "cpcb_document", "cto_document", "authorization_document",
        ]

        widgets = {
            "address": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Enter organization address"
                }
            ),
            "service_area": forms.TextInput(attrs={"placeholder": "Cities / areas your organization serves"}),
            "pan_document": forms.FileInput(),
            "cpcb_document": forms.FileInput(),
            "cto_document": forms.FileInput(),
            "authorization_document": forms.FileInput(),
        }


class PickupReviewForm(forms.ModelForm):
    class Meta:
        model = PickupReview
        fields = ["rating", "comment"]

        widgets = {
            "rating": forms.Select(
                choices=[
                    (5, "5 - Excellent"),
                    (4, "4 - Very Good"),
                    (3, "3 - Good"),
                    (2, "2 - Fair"),
                    (1, "1 - Poor"),
                ]
            ),
            "comment": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Share your experience..."
                }
            ),
        }


class PickupMessageForm(forms.ModelForm):
    class Meta:
        model = PickupMessage
        fields = ["body"]
        labels = {"body": "Message"}
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3, "placeholder": "Coordinate a pickup time or ask a question..."}),
        }


class EWasteListingForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Keep the sale flow for reusable devices. Non-working items belong in recycling pickup.
        self.fields["condition"].choices = [
            choice for choice in self.fields["condition"].choices
            if choice[0] in {"Working", "Damaged"}
        ]

    class Meta:
        model = EWasteListing
        fields = [
            "title",
            "category",
            "condition",
            "description",
            "asking_price",
            "location",
            "image",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "asking_price": forms.NumberInput(attrs={"min": "1", "step": "0.01"}),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_asking_price(self):
        price = self.cleaned_data["asking_price"]
        if price <= 0:
            raise forms.ValidationError("Enter a price greater than zero.")
        return price


class OrderHandoverForm(forms.ModelForm):
    class Meta:
        model = PurchaseRequest
        fields = [
            "handover_method",
            "handover_location",
            "buyer_address",
            "handover_date",
            "handover_time",
        ]
        labels = {
            "handover_location": "Meet-up area or delivery notes",
            "buyer_address": "Private delivery address (only visible to both parties)",
        }
        widgets = {
            "handover_date": forms.DateInput(attrs={"type": "date"}),
            "handover_time": forms.TimeInput(attrs={"type": "time"}),
            "handover_location": forms.TextInput(attrs={"placeholder": "e.g. Sector 18 Metro, Noida"}),
            "buyer_address": forms.Textarea(attrs={"rows": 3, "placeholder": "Only needed if the seller is delivering"}),
        }

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get("handover_method")
        if method == "Meetup" and not cleaned.get("handover_location"):
            self.add_error("handover_location", "Add the agreed public meet-up place or area.")
        if method == "Delivery" and not cleaned.get("buyer_address"):
            self.add_error("buyer_address", "Add the delivery address so the seller knows where to deliver.")
        return cleaned


class OrderMessageForm(forms.ModelForm):
    class Meta:
        model = OrderMessage
        fields = ["body"]
        labels = {"body": "Message"}
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3, "placeholder": "Ask a question or agree on handover details..."}),
        }
