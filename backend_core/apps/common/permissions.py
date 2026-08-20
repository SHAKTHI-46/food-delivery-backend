from rest_framework import permissions

class IsRestaurantOwner(permissions.BasePermission):
    """
    Allows access only to Store/Restaurant owners.
    Used for: Managing menus, stock, and viewing incoming orders.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            request.user.role and 
            request.user.role.name == 'Restaurant Owner'
        )

class IsDeliveryPartner(permissions.BasePermission):
    """
    Allows access only to Delivery Partners.
    Used for: Accepting orders, marking orders as picked up/delivered.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            request.user.role and 
            request.user.role.name == 'Delivery Partner'
        )

class IsCustomer(permissions.BasePermission):
    """
    Allows access only to regular Customers.
    Used for: managing personal carts and browsing history.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            request.user.role and 
            request.user.role.name == 'Customer'
        )

class IsSuperAdmin(permissions.BasePermission):
    """
    Allows access only to Platform Administrators.
    Used for: Approving new restaurants or viewing global analytics.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            (request.user.is_superuser or (request.user.role and request.user.role.name == 'Admin'))
        )


class IsAdminOrRestaurantOwner(permissions.BasePermission):
    """
    Allows access to Admins and Restaurant Owners for inventory management.
    Used for: Product CRUD, stock updates, category management.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        
        # Superusers and staff have full access
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        # Check role-based access
        if request.user.role and request.user.role.name in ['Admin', 'Restaurant Owner']:
            return True
        
        return False