from django.db import models
from apps.common.models import AppBaseModel
from apps.restaurants.models import Restaurant, Product
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
import uuid
import json
import redis

# Connect to Redis for real-time notifications
r = redis.StrictRedis(host='localhost', port=6379, db=0)

# --- 1. COUPON MODEL ---
class Coupon(AppBaseModel):
    DISCOUNT_TYPES = (
        ('FIXED', 'Fixed Amount'),
        ('PERCENT', 'Percentage'),
    )
    
    code = models.CharField(max_length=20, unique=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='FIXED')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    active = models.BooleanField(default=True)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()

    def __str__(self):
        return f"{self.code} ({self.discount_value})"


# --- 2. CART MODELS ---
class Cart(AppBaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return f"Cart: {self.user.full_name}"

class CartItem(AppBaseModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"


# --- 3. ORDER MODEL ---
class Order(AppBaseModel):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('PREPARING', 'Preparing'),
        ('OUT_FOR_DELIVERY', 'Out for Delivery'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    )

    order_number = models.CharField(max_length=50, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    
    # Logistics Assignment
    delivery_partner = models.ForeignKey(
        'users.DeliveryPartner', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_orders'
    )
    
    # Financials
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    payment_status = models.BooleanField(default=False)
    delivery_address = models.TextField()

    # Razorpay Specific Fields
    razorpay_order_id = models.CharField(max_length=255, null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=255, null=True, blank=True)
    razorpay_signature = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"Order {self.order_number} - {self.status}"

class OrderItem(AppBaseModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2) # Snapshotted price
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.quantity} x {self.product.name if self.product else 'Removed Item'}"


# --- 4. ORDER STATUS HISTORY ---
class OrderStatusHistory(AppBaseModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    status = models.CharField(max_length=20, choices=Order.STATUS_CHOICES)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "Order Status Histories"

    def __str__(self):
        return f"{self.order.order_number} -> {self.status}"


# --- 5. AUTOMATION SIGNALS ---

@receiver(post_save, sender=Order)
def order_post_save_handler(sender, instance, created, **kwargs):
    """
    1. Creates an entry in Status History automatically.
    2. Notifies FastAPI via Redis for live updates.
    """
    # Create History Log
    OrderStatusHistory.objects.create(
        order=instance,
        status=instance.status,
        notes="Status updated by system." if created else f"Status changed to {instance.status}"
    )

    # Prepare Real-time Notification Data
    notification_data = {
        "event": "ORDER_UPDATE",
        "order_id": str(instance.id),
        "order_number": instance.order_number,
        "status": instance.status,
        "restaurant_id": str(instance.restaurant.id),
        "customer_id": str(instance.user.id),
        "is_new": created
    }

    # Publish to Redis
    try:
        r.publish('order_notifications', json.dumps(notification_data))
    except Exception as e:
        print(f"Redis Notification Error: {e}")

    # Persist a dashboard notification record so the vendor's Notifications
    # page updates too (reuses the same real event - no duplicate systems).
    try:
        from apps.restaurants.notification_service import create_order_notifications
        create_order_notifications(
            instance,
            is_new=created,
            previous_status=getattr(instance, '_pre_save_status', None),
        )
    except Exception as e:
        print(f"Dashboard Notification Error: {e}")