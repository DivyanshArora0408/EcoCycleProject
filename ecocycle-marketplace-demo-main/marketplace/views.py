
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, HttpResponse, HttpResponseForbidden
from django.views.decorators.cache import never_cache
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone

from reportlab.pdfgen import canvas

from .forms import (
    RegisterForm,
    PickupRequestForm,
    RecyclerRegistrationForm,
    PickupReviewForm,
    PickupMessageForm,
    EWasteListingForm,
    OrderHandoverForm,
    OrderMessageForm,
)

from .models import (
    PickupRequest,
    PickupMessage,
    RecyclerProfile,
    PickupReview,
    EWasteListing,
    PurchaseRequest,
    OrderMessage,
)



def home(request):
    return render(request, "marketplace/home.html")



def register_user(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            try:
                form.save()
                messages.success(
                    request,
                    "Registration successful! Please log in."
                )
                return redirect("login")

            except IntegrityError:
                messages.error(
                    request,
                    "This username is already registered. Please use a different username."
                )
                return redirect("register")

    else:
        form = RegisterForm()

    return render(
        request,
        "marketplace/register.html",
        {"form": form}
    )




def login_user(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    role = request.POST.get("role") or request.GET.get("role", "user")
    if role not in {"user", "recycler", "admin"}:
        role = "user"
    if request.user.is_authenticated and request.method != "POST":
        if role == "admin":
            if request.user.is_staff:
                return redirect("admin:index")
            logout(request)
        elif role == "recycler":
            if RecyclerProfile.objects.filter(user=request.user).exists():
                return redirect("recycler_dashboard")
            logout(request)
        else:
            return redirect("dashboard")

    if request.method == "GET" and next_url:
        if next_url.startswith("/listing/"):
            messages.info(request, "Please sign in to view this item's details. After login, we’ll take you back to it.")
        else:
            messages.info(request, "Please sign in to continue. After login, we’ll return you to the page you requested.")

    if request.method == "POST":
        # A shared sign-in page also lets a user switch accounts in this browser.
        if request.user.is_authenticated:
            logout(request)
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        # Older local databases may contain duplicate email addresses.
        # Try each matching account so one duplicate cannot crash login.
        user = None
        user_records = User.objects.filter(email__iexact=email).order_by(
            "-is_superuser",
            "-is_staff",
            "id",
        )
        for user_record in user_records:
            user = authenticate(
                request,
                username=user_record.username,
                password=password,
            )
            if user is not None:
                break

        if user is not None:
            if role == "admin" and not user.is_staff:
                messages.error(request, "This account does not have admin access. Choose User or Recycler, or use an admin account.")
            elif role == "recycler" and not RecyclerProfile.objects.filter(user=user).exists():
                messages.error(request, "No recycler application is linked to this account. Apply as a recycler first.")
            else:
                login(request, user)
                if role == "admin":
                    return redirect("admin:index")
                if role == "recycler":
                    return redirect("recycler_dashboard")
                if (next_url and not next_url.startswith("/admin/")
                        and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})):
                    return redirect(next_url)
                return redirect("dashboard")

        if user is None:
            messages.error(request, "Invalid email or password.")

    return render(request, "marketplace/login.html", {"next": next_url, "selected_role": role})


@login_required
def dashboard(request):
    pickups = PickupRequest.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "marketplace/dashboard.html", {
        "recent_pickups": pickups[:3],
        "pending_count": pickups.filter(status="Pending").count(),
        "processing_count": pickups.filter(status="Processing").count(),
        "completed_count": pickups.filter(status="Completed").count(),
        "recycler_profile": RecyclerProfile.objects.filter(user=request.user).first(),
    })


def logout_user(request):
    if request.method == "POST":
        logout(request)
        return redirect("home")

    return redirect("dashboard")


@login_required
def profile(request):
    return render(request, "marketplace/profile.html")


@login_required
def create_pickup(request):
    if request.method == "POST":
        form = PickupRequestForm(request.POST, request.FILES)

        if form.is_valid():
            pickup = form.save(commit=False)
            pickup.user = request.user
            pickup.save()

            messages.success(
                request,
                "Your e-waste pickup has been scheduled!"
            )
            return redirect("dashboard")
    else:
        form = PickupRequestForm()

    return render(
        request,
        "marketplace/pickup_form.html",
        {"form": form}
    )


@login_required
def my_pickups(request):
    pickups = PickupRequest.objects.filter(
        user=request.user
    ).select_related("recycler", "recycler__recyclerprofile").order_by("-created_at")

    return render(
        request,
        "marketplace/my_pickups.html",
        {"pickups": pickups}
    )



@login_required(login_url="/login/?role=recycler")
def recycler_dashboard(request):
    profile = RecyclerProfile.objects.filter(user=request.user).first()
    if profile and not profile.approved:
        return render(request, "marketplace/recycler_pending.html", {"profile": profile})
    if not profile:
        messages.error(
            request,
            "A recycler application is required to open this page."
        )
        return redirect("dashboard")

    if request.method == "POST":
        pickup_id = request.POST.get("pickup_id")
        action = request.POST.get("action")
        if action == "claim":
            claimed = PickupRequest.objects.filter(
                id=pickup_id, status="Pending", recycler__isnull=True
            ).update(recycler=request.user, status="Accepted")
            if claimed:
                messages.success(request, "Pickup accepted. User contact details are now available in My Pickups for this request.")
                return redirect("pickup_detail", pickup_id=pickup_id)
            else:
                messages.error(request, "This pickup was already claimed or is no longer available.")
        elif action == "release":
            released = PickupRequest.objects.filter(
                id=pickup_id, recycler=request.user, status="Accepted"
            ).update(recycler=None, status="Pending")
            messages.success(request, "Pickup returned to the available board.") if released else messages.error(request, "Only a newly accepted pickup can be released.")
        elif action == "progress":
            new_status = request.POST.get("status")
            allowed = Q(status="Accepted", recycler=request.user) if new_status == "Processing" else Q(status="Processing", recycler=request.user) if new_status == "Completed" else Q(pk__in=[])
            updated = PickupRequest.objects.filter(id=pickup_id).filter(allowed).update(status=new_status)
            messages.success(request, f"Pickup marked {new_status.lower()}.") if updated else messages.error(request, "That status change is not available for this pickup.")
        else:
            messages.error(request, "That pickup action is not available.")
        return redirect("recycler_dashboard")

    available_pickups = PickupRequest.objects.filter(
        status="Pending", recycler__isnull=True
    ).select_related("user").order_by("pickup_date", "created_at")
    my_pickups = PickupRequest.objects.filter(
        recycler=request.user
    ).select_related("user").order_by("pickup_date", "created_at")
    pickup_statuses = PickupRequest.objects.select_related("recycler", "recycler__recyclerprofile").order_by("-created_at")

    return render(
        request,
        "marketplace/recycler_dashboard.html",
        {"profile": profile, "available_pickups": available_pickups, "my_pickups": my_pickups, "pickup_statuses": pickup_statuses}
    )


@login_required
def pickup_detail(request, pickup_id):
    pickup = get_object_or_404(
        PickupRequest.objects.select_related("user", "recycler", "recycler__recyclerprofile"),
        id=pickup_id,
    )
    is_user = pickup.user_id == request.user.id
    is_assigned_recycler = pickup.recycler_id == request.user.id
    if not (is_user or is_assigned_recycler):
        return HttpResponseForbidden("Pickup contact details and chat are private to the user and assigned recycler.")

    chat_open = pickup.status in {"Accepted", "Processing"} and bool(pickup.recycler_id)
    message_form = PickupMessageForm()
    if request.method == "POST":
        if request.POST.get("action") != "send_message" or not chat_open:
            messages.error(request, "Chat is available after a recycler accepts and until the pickup is completed.")
        else:
            message_form = PickupMessageForm(request.POST)
            if message_form.is_valid():
                message = message_form.save(commit=False)
                message.pickup = pickup
                message.sender = request.user
                message.save()
                messages.success(request, "Message sent to the other pickup participant.")
                return redirect("pickup_detail", pickup_id=pickup.id)

    return render(request, "marketplace/pickup_detail.html", {
        "pickup": pickup,
        "is_user": is_user,
        "is_recycler": is_assigned_recycler,
        "chat_open": chat_open,
        "pickup_messages": pickup.messages.select_related("sender").all(),
        "message_form": message_form,
    })



def recycler_register(request):
    if request.method == "POST":
        form = RecyclerRegistrationForm(request.POST, request.FILES)

        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()

            if User.objects.filter(email__iexact=email).exists():
                form.add_error(
                    "email",
                    "This email is already registered."
                )
            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=email,
                        email=email,
                        password=form.cleaned_data["password"],
                    )

                    profile = form.save(commit=False)
                    profile.user = user
                    profile.approved = False
                    profile.application_status = "Pending"
                    profile.save()

                messages.success(
                    request,
                    "Application submitted. Log in as Recycler to track document review."
                )
                return redirect("login")
    else:
        form = RecyclerRegistrationForm()

    return render(
        request,
        "marketplace/recycler_register.html",
        {"form": form}
    )


@login_required
def recycler_application(request):
    profile = get_object_or_404(RecyclerProfile, user=request.user)
    if profile.approved:
        return redirect("recycler_dashboard")
    if request.method == "POST":
        form = RecyclerRegistrationForm(request.POST, request.FILES, instance=profile, initial={"email": request.user.email})
        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            if User.objects.filter(email__iexact=email).exclude(pk=request.user.pk).exists():
                form.add_error("email", "This email is already used by another account.")
            else:
                with transaction.atomic():
                    profile = form.save(commit=False)
                    profile.approved = False
                    profile.application_status = "Pending"
                    profile.review_notes = ""
                    profile.save()
                    request.user.email = email
                    request.user.username = email
                    if form.cleaned_data.get("password"):
                        request.user.set_password(form.cleaned_data["password"])
                    request.user.save()
                messages.success(request, "Updated documents submitted. Your application is back in review.")
                if form.cleaned_data.get("password"):
                    from django.contrib.auth import update_session_auth_hash
                    update_session_auth_hash(request, request.user)
                return redirect("recycler_dashboard")
    else:
        form = RecyclerRegistrationForm(instance=profile, initial={"email": request.user.email})
    return render(request, "marketplace/recycler_register.html", {"form": form, "editing": True})


@login_required
@never_cache
def recycler_document(request, profile_id, document_name):
    profile = get_object_or_404(RecyclerProfile, id=profile_id)
    if not (request.user.is_staff or profile.user_id == request.user.id):
        return HttpResponseForbidden("This verification document is private.")
    allowed_documents = {"pan_document", "cpcb_document", "cto_document", "authorization_document"}
    if document_name not in allowed_documents:
        return HttpResponseForbidden("Invalid document request.")
    document = getattr(profile, document_name)
    if not document:
        return HttpResponse("Document not found.", status=404)
    return FileResponse(document.open("rb"), as_attachment=True, filename=document.name.rsplit("/", 1)[-1])

@login_required
def download_certificate(request, pickup_id):
    pickup = get_object_or_404(
        PickupRequest,
        id=pickup_id,
        user=request.user
    )

    if pickup.status != "Completed":
        messages.error(
            request,
            "Certificate is available only after completion."
        )
        return redirect("my_pickups")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="EcoCycle_Certificate_{pickup.id}.pdf"'
    )

    pdf = canvas.Canvas(response, pagesize=(595, 842))
    width, height = 595, 842

    pdf.setTitle(f"EcoCycle Certificate {pickup.id}")
    pdf.setStrokeColorRGB(0.1, 0.5, 0.3)
    pdf.setLineWidth(3)
    pdf.rect(30, 30, width - 60, height - 60)

    pdf.setFont("Helvetica-Bold", 26)
    pdf.drawCentredString(width / 2, 770, "EcoCycle")

    pdf.setFont("Helvetica-Bold", 19)
    pdf.drawCentredString(width / 2, 720, "DIGITAL DISPOSAL CERTIFICATE")

    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(
        width / 2, 675,
        "This certificate confirms completion of the recorded e-waste request."
    )

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(75, 610, f"Certificate ID: EC-{pickup.id:05d}")

    pdf.setFont("Helvetica", 13)
    pdf.drawString(75, 565, f"User Name: {pickup.user.get_full_name() or pickup.user.username}")
    pdf.drawString(75, 525, f"E-Waste Category: {pickup.category}")
    pdf.drawString(75, 485, f"Quantity: {pickup.quantity}")
    pdf.drawString(75, 445, f"Condition: {pickup.condition}")
    pdf.drawString(75, 405, f"Pickup Date: {pickup.pickup_date.strftime('%d-%m-%Y')}")
    pdf.drawString(75, 365, f"Status: {pickup.status}")

    pdf.setFont("Helvetica-Oblique", 12)
    pdf.drawCentredString(
        width / 2, 290,
        "Thank you for supporting responsible e-waste management."
    )

    pdf.setFont("Helvetica", 10)
    pdf.drawCentredString(
        width / 2, 100,
        "Generated digitally by EcoCycle"
    )

    pdf.save()
    return response

@login_required
def submit_review(request, pickup_id):
    pickup = get_object_or_404(
        PickupRequest,
        id=pickup_id,
        user=request.user
    )

    if pickup.status != "Completed":
        messages.error(
            request,
            "You can review only completed pickups."
        )
        return redirect("my_pickups")

    if PickupReview.objects.filter(pickup=pickup).exists():
        messages.info(request, "You have already reviewed this pickup.")
        return redirect("my_pickups")

    if request.method == "POST":
        form = PickupReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.pickup = pickup
            review.user = request.user
            review.save()
            messages.success(request, "Thank you for your review!")
            return redirect("my_pickups")
    else:
        form = PickupReviewForm()

    return render(
        request,
        "marketplace/review_form.html",
        {"form": form, "pickup": pickup}
    )


def buy_electronics(request):
    listings = EWasteListing.objects.filter(status="Available").select_related("seller").order_by("-created_at")
    category = request.GET.get("category", "")
    search = request.GET.get("q", "").strip()
    if category:
        listings = listings.filter(category=category)
    if search:
        listings = listings.filter(title__icontains=search)
    return render(request, "marketplace/buy_electronics.html", {
        "listings": listings,
        "categories": PickupRequest.CATEGORY_CHOICES,
        "selected_category": category,
        "search_query": search,
    })


@login_required
def sell_item(request):
    if request.method == "POST":
        form = EWasteListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.seller = request.user
            listing.save()
            messages.success(request, "Your item is now listed for buyers.")
            return redirect("my_listings")
    else:
        form = EWasteListingForm()
    return render(request, "marketplace/sell_item.html", {"form": form})


@login_required
def listing_detail(request, listing_id):
    listing = get_object_or_404(EWasteListing.objects.select_related("seller"), id=listing_id)
    if request.method == "POST":
        if request.POST.get("action") != "request":
            messages.error(request, "That action is not available.")
        elif listing.seller_id == request.user.id:
            messages.error(request, "You cannot request your own listing.")
        elif listing.status != "Available":
            messages.error(request, "This item is no longer available.")
        else:
            purchase, created = PurchaseRequest.objects.get_or_create(
                listing=listing,
                buyer=request.user,
                defaults={"item_title": listing.title, "agreed_price": listing.asking_price},
            )
            if not created and purchase.status in {"Declined", "Cancelled"}:
                purchase.status = "Pending"
                purchase.item_title = listing.title
                purchase.agreed_price = listing.asking_price
                purchase.save(update_fields=["status", "item_title", "agreed_price", "updated_at"])
                created = True
            if created:
                messages.success(request, "Purchase request sent to the seller.")
            else:
                messages.info(request, "You have already sent a request for this item.")
        return redirect("my_orders")
    return render(request, "marketplace/listing_detail.html", {"listing": listing})


@login_required
def my_orders(request):
    orders = PurchaseRequest.objects.filter(
        Q(buyer=request.user) | Q(listing__seller=request.user)
    ).select_related("listing", "listing__seller", "buyer").order_by("-created_at")
    return render(request, "marketplace/my_orders.html", {"orders": orders})


@login_required
def my_listings(request):
    if request.method == "POST":
        request_id = request.POST.get("request_id")
        action = request.POST.get("action")
        purchase = get_object_or_404(
            PurchaseRequest.objects.select_related("listing"),
            id=request_id,
            listing__seller=request.user,
            status="Pending",
        )
        if action == "accept" and purchase.listing.status == "Available":
            with transaction.atomic():
                purchase.status = "Accepted"
                purchase.listing.status = "Reserved"
                purchase.listing.save(update_fields=["status"])
                PurchaseRequest.objects.filter(
                    listing=purchase.listing,
                    status="Pending",
                ).exclude(id=purchase.id).update(status="Declined")
                purchase.save(update_fields=["status", "updated_at"])
            messages.success(request, "Request accepted. Open the order to arrange handover with the buyer.")
            return redirect("order_detail", order_id=purchase.id)
        elif action == "decline":
            purchase.status = "Declined"
            purchase.save(update_fields=["status", "updated_at"])
        else:
            messages.error(request, "This request can no longer be updated.")
            return redirect("my_listings")
        messages.success(request, f"Purchase request {purchase.status.lower()}.")
        return redirect("my_listings")

    listings = EWasteListing.objects.filter(seller=request.user).prefetch_related("purchase_requests__buyer").order_by("-created_at")
    return render(request, "marketplace/my_listings.html", {"listings": listings})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        PurchaseRequest.objects.select_related("listing", "listing__seller", "buyer"),
        id=order_id,
    )
    is_buyer = order.buyer_id == request.user.id
    is_seller = order.listing.seller_id == request.user.id
    if not (is_buyer or is_seller):
        return HttpResponseForbidden("This order is private to its buyer and seller.")

    message_form = OrderMessageForm()
    handover_form = OrderHandoverForm(instance=order)
    chat_open = order.status in {"Accepted", "Handover Scheduled", "Awaiting Buyer Confirmation"}
    handover_open = order.status in {"Accepted", "Handover Scheduled"}

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "send_message":
            if not chat_open:
                messages.error(request, "Chat opens after the seller accepts the request.")
            else:
                message_form = OrderMessageForm(request.POST)
                if message_form.is_valid():
                    chat_message = message_form.save(commit=False)
                    chat_message.order = order
                    chat_message.sender = request.user
                    chat_message.save()
                    messages.success(request, "Message sent to the other person on this order.")
                    return redirect("order_detail", order_id=order.id)

        elif action == "save_handover" and handover_open:
            handover_form = OrderHandoverForm(request.POST, instance=order)
            if handover_form.is_valid():
                handover_date = handover_form.cleaned_data.get("handover_date")
                if handover_date and handover_date < timezone.localdate():
                    handover_form.add_error("handover_date", "Choose today or a future date.")
                else:
                    handover = handover_form.save(commit=False)
                    handover.status = "Handover Scheduled"
                    handover.save()
                    messages.success(request, "Handover details saved. Only you and the other order participant can see them.")
                    return redirect("order_detail", order_id=order.id)

        elif action == "mark_handed_over" and is_seller and handover_open:
            order.status = "Awaiting Buyer Confirmation"
            order.save(update_fields=["status", "updated_at"])
            messages.success(request, "The buyer has been asked to confirm they received the item.")
            return redirect("order_detail", order_id=order.id)

        elif action == "confirm_received" and is_buyer and order.status == "Awaiting Buyer Confirmation":
            with transaction.atomic():
                order.status = "Completed"
                order.completed_at = timezone.now()
                order.save(update_fields=["status", "completed_at", "updated_at"])
                order.listing.status = "Sold"
                order.listing.save(update_fields=["status"])
            messages.success(request, "Order completed. It will stay in your Order History.")
            return redirect("order_detail", order_id=order.id)

        elif action == "cancel" and order.status in {"Pending", "Accepted", "Handover Scheduled"}:
            with transaction.atomic():
                order.status = "Cancelled"
                order.save(update_fields=["status", "updated_at"])
                if order.listing.status == "Reserved":
                    order.listing.status = "Available"
                    order.listing.save(update_fields=["status"])
            messages.success(request, "Order request cancelled.")
            return redirect("my_orders")

        else:
            messages.error(request, "That order action is not available now.")

    context = {
        "order": order,
        "is_buyer": is_buyer,
        "is_seller": is_seller,
        "chat_open": chat_open,
        "handover_open": handover_open,
        "order_messages": order.messages.select_related("sender").all(),
        "message_form": message_form,
        "handover_form": handover_form,
    }
    return render(request, "marketplace/order_detail.html", context)
