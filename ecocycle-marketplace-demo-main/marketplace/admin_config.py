from django.contrib.admin.apps import AdminConfig


class EcoCycleAdminConfig(AdminConfig):
    default_site = "marketplace.admin_site.EcoCycleAdminSite"
