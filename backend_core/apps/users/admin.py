from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Role, UserAddress, DeliveryPartner

# Define the layout for User editing
class UserAdmin(BaseUserAdmin):
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('full_name', 'phone', 'profile_image')}),
        ('Permissions', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'is_verified')}),
        ('Important dates', {'fields': ('last_login', 'created_at')}),
    )
    
    readonly_fields = ('created_at', 'last_login')
    list_display = ('email', 'full_name', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('email', 'full_name')
    ordering = ('email',)

# --- SAFE REGISTRATION BLOCK ---

def safe_register(model, admin_class=None):
    try:
        admin.site.unregister(model)
    except admin.sites.NotRegistered:
        pass
    if admin_class:
        admin.site.register(model, admin_class)
    else:
        admin.site.register(model)

# Apply safe registration
safe_register(User, UserAdmin)
safe_register(Role)
safe_register(UserAddress)
safe_register(DeliveryPartner)