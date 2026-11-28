from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('promo/apply/', views.apply_promo, name='apply_promo'),
    path('promo/remove/', views.remove_promo, name='remove_promo'),
    path('create-razorpay-order/', views.create_razorpay_order, name='create_razorpay_order'),
    path('place/', views.place_order, name='place_order'),
    path('confirmation/<int:order_id>/', views.confirmation, name='confirmation'),
]
