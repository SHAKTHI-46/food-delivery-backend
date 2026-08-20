from django.contrib import admin
from .models import (
    Restaurant, Category, Product, RestaurantReview, ProductReview,
    ProductVariant, ProductImage, Wishlist, DeliveryZone, InventoryLog,
)


admin.site.register(ProductVariant)
admin.site.register(ProductImage)
admin.site.register(Wishlist)
admin.site.register(Restaurant)
admin.site.register(Category)
admin.site.register(Product)
admin.site.register(RestaurantReview)
admin.site.register(ProductReview)
admin.site.register(DeliveryZone)
admin.site.register(InventoryLog)