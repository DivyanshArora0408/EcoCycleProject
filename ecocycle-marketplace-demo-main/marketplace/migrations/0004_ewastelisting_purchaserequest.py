import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("marketplace", "0003_pickupreview"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EWasteListing",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=120)),
                ("category", models.CharField(choices=[("Mobile", "Mobile"), ("Laptop", "Laptop"), ("Computer", "Computer"), ("Battery", "Battery"), ("Television", "Television"), ("Other", "Other")], max_length=50)),
                ("condition", models.CharField(choices=[("Working", "Working"), ("Damaged", "Damaged"), ("Not Working", "Not Working")], max_length=30)),
                ("description", models.TextField()),
                ("asking_price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("location", models.CharField(max_length=120)),
                ("image", models.ImageField(upload_to="listings/")),
                ("status", models.CharField(choices=[("Available", "Available"), ("Reserved", "Reserved"), ("Sold", "Sold")], default="Available", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("seller", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="ewaste_listings", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="PurchaseRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("Pending", "Pending"), ("Accepted", "Accepted"), ("Declined", "Declined"), ("Completed", "Completed")], default="Pending", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("buyer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="purchase_requests", to=settings.AUTH_USER_MODEL)),
                ("listing", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="purchase_requests", to="marketplace.ewastelisting")),
            ],
        ),
        migrations.AddConstraint(
            model_name="purchaserequest",
            constraint=models.UniqueConstraint(fields=("listing", "buyer"), name="unique_buyer_request_per_listing"),
        ),
    ]
