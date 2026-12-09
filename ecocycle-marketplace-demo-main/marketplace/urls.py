
from django.urls import path
from . import views

urlpatterns = [
    # Home Page
    path('', views.home, name='home'),

    # User Authentication
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),

    # User Pages
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),

    # Pickup Requests
    path('pickup/', views.create_pickup, name='create_pickup'),
    path('my-pickups/', views.my_pickups, name='my_pickups'),
    path('pickup/<int:pickup_id>/', views.pickup_detail, name='pickup_detail'),
    path('buy/', views.buy_electronics, name='buy_electronics'),
    path('sell/', views.sell_item, name='sell_item'),
    path('listing/<int:listing_id>/', views.listing_detail, name='listing_detail'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('my-listings/', views.my_listings, name='my_listings'),

    # Recycler Pages
    path(
        'recycler-dashboard/',
        views.recycler_dashboard,
        name='recycler_dashboard'
    ),
    path(
        'recycler-register/',
        views.recycler_register,
        name='recycler_register'
    ),
    path('recycler-application/', views.recycler_application, name='recycler_application'),
    path('recycler-document/<int:profile_id>/<str:document_name>/', views.recycler_document, name='recycler_document'),

    # Digital Certificate
    path(
        'certificate/<int:pickup_id>/',
        views.download_certificate,
        name='download_certificate'
    ),

    # Pickup Review
    path(
        'review/<int:pickup_id>/',
        views.submit_review,
        name='submit_review'
    ),
]
