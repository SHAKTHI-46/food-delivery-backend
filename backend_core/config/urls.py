from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

# Simple function to show a welcome message and a list of active endpoints
def home(request):
    return JsonResponse({
        "message": "Welcome to Food Delivery API",
        "status": "Running",
        "available_endpoints": {
            "admin_panel": "/admin/",
            "auth_module": "/api/users/",
            "restaurant_catalog": "/api/restaurants/",
            "ordering_system": "/api/orders/"
        }
    })

urlpatterns = [
    # 1. Root URL - Welcome Page
    path('', home, name='home'),
    
    # 2. Admin Dashboard - Internal Management
    path('admin/', admin.site.urls),
    
    # 3. User & Auth Module - Signup, Login, Profile, Addresses
    path('api/users/', include('apps.users.urls')),
    
    # 4. Restaurant Module - Menus, Categories, Food List
    path('api/restaurants/', include('apps.restaurants.urls')),
    
    # 4a. Inventory / Admin Product Management
    path('api/inventory/', include('apps.restaurants.admin_urls')),
    
    # 5. Order & Cart Module - Shopping Cart, Checkout, Order History
    path('api/orders/', include('apps.orders.urls')),
]