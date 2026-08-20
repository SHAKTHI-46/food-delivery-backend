from django.contrib import admin
from .models import Cart, CartItem, Order, OrderItem, Coupon, OrderStatusHistory

admin.site.register(Coupon)
admin.site.register(Order)
admin.site.register(OrderStatusHistory)
# Register your models here.
