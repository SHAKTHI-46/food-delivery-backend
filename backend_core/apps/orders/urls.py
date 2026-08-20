from django.urls import path, include
from rest_framework.routers import DefaultRouter
# ADD 'DriverOrderViewSet' to the line below

from .views import CartViewSet, OrderViewSet, VendorOrderViewSet, DriverOrderViewSet, PaymentVerificationView

router = DefaultRouter()

# 1. Shopping Cart
router.register(r'cart', CartViewSet, basename='cart')

# 2. Customer Order History
router.register(r'my-orders', OrderViewSet, basename='my-orders')

# 3. Restaurant Owner Dashboard
router.register(r'vendor-orders', VendorOrderViewSet, basename='vendor-orders')

# 4. Delivery Partner Dashboard
router.register(r'driver-orders', DriverOrderViewSet, basename='driver-orders')

urlpatterns = [
    path('', include(router.urls)),
    path('verify-payment/', PaymentVerificationView.as_view(), name='verify-payment'),
]