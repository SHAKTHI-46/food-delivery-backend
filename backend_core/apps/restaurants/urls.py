from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RestaurantListView, 
    RestaurantDetailView, 
    RestaurantMeView,
    HomePageView, 
    ProductSearchView, 
    ProductReviewViewSet,
    WishlistViewSet
)
from .analytics_views import AnalyticsViewSet
from .notification_views import NotificationViewSet

# 1. Initialize the Router for ViewSets (like Reviews)
router = DefaultRouter()
router.register(r'reviews', ProductReviewViewSet, basename='product-reviews')
router.register(r'wishlist', WishlistViewSet, basename='wishlist')
router.register(r'analytics', AnalyticsViewSet, basename='analytics')
router.register(r'notifications', NotificationViewSet, basename='notifications')

urlpatterns = [
    # 2. Home Page API (All-in-one endpoint for Figma Home Screen)
    path('home/', HomePageView.as_view(), name='api-home'),
    
    # 3. Global Search API (Search by Product, Brand, Category, or Store)
    path('search/', ProductSearchView.as_view(), name='api-search'),
    
    # 4. Store Listing (Filtered by ?type=GROCERY or ?type=RESTAURANT)
    path('list/', RestaurantListView.as_view(), name='restaurant-list'),
    
    # 5. Store Detail (Returns the full Store Profile + Menu/Product Catalog)
    path('<uuid:pk>/', RestaurantDetailView.as_view(), name='restaurant-detail'),
    
    # 5a. Authenticated vendor's own restaurant details (GET/PUT/PATCH)
    path('me/', RestaurantMeView.as_view(), name='restaurant-me'),
    
    # 6. Include Router URLs (Handles /api/restaurants/reviews/)
    path('', include(router.urls)),
]