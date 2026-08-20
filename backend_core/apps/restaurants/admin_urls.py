from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AdminProductViewSet,
    AdminCategoryViewSet,
    AdminProductVariantViewSet,
    AdminProductImageViewSet,
    AdminDeliveryZoneViewSet,
    AdminInventoryLogViewSet,
)

router = DefaultRouter()
router.register(r'products', AdminProductViewSet, basename='admin-product')
router.register(r'categories', AdminCategoryViewSet, basename='admin-category')
router.register(r'variants', AdminProductVariantViewSet, basename='admin-variant')
router.register(r'images', AdminProductImageViewSet, basename='admin-image')
router.register(r'delivery-zones', AdminDeliveryZoneViewSet, basename='admin-delivery-zone')
router.register(r'inventory-logs', AdminInventoryLogViewSet, basename='admin-inventory-log')

urlpatterns = [
    path('', include(router.urls)),
]
