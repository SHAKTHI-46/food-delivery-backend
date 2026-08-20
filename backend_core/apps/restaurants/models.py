from django.db import models
from apps.common.models import AppBaseModel
from django.conf import settings


# --- SHARED CHOICE CONSTANTS ---
PRODUCT_TYPE_CHOICES = (
    ('GROCERY', 'Grocery'),
    ('RESTAURANT', 'Restaurant'),
)

KITCHEN_STATUS_CHOICES = (
    ('ACTIVE', 'Active'),
    ('INACTIVE', 'Inactive'),
)

CATEGORY_TYPE_CHOICES = (
    ('FOOD', 'Food'),
    ('BEVERAGE', 'Beverage'),
    ('DESSERT', 'Dessert'),
    ('COMBO', 'Combo'),
    ('OTHERS', 'Others'),
)


# --- 1. STORE / RESTAURANT MODEL ---
class Restaurant(AppBaseModel):
    BUSINESS_TYPES = (
        ('RESTAURANT', 'Restaurant'),
        ('GROCERY', 'Grocery Store'),
    )

    RESTAURANT_STATUS_CHOICES = (
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
        ('TEMPORARILY_CLOSED', 'Temporarily Closed'),
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='restaurants'
    )
    owner_name = models.CharField(max_length=255)
    name = models.CharField(max_length=255)
    business_type = models.CharField(
        max_length=20, 
        choices=BUSINESS_TYPES, 
        default='RESTAURANT'
    )
    description = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    customer_support_number = models.CharField(max_length=20, blank=True)
    
    # ImageFields for Cloudinary support
    logo = models.ImageField(upload_to='restaurants/logos/', null=True, blank=True)
    banner = models.ImageField(upload_to='restaurants/banners/', null=True, blank=True)
    
    license_number = models.CharField(max_length=100, unique=True)
    gst_number = models.CharField(max_length=15, blank=True)
    fssai_license_number = models.CharField(max_length=14, blank=True)
    pan_number = models.CharField(max_length=10, blank=True)
    business_registration_number = models.CharField(max_length=100, blank=True)
    
    # Address Fields
    address_line = models.TextField()
    address_line2 = models.TextField(blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default="India")
    postal_code = models.CharField(max_length=20)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    google_maps_link = models.URLField(blank=True)

    # Business Logic
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    delivery_radius = models.DecimalField(max_digits=5, decimal_places=2, default=5.0)
    minimum_order = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    delivery_charges = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    average_preparation_time = models.IntegerField(default=15)
    is_accepting_orders = models.BooleanField(default=True)
    restaurant_status = models.CharField(
        max_length=20, 
        choices=RESTAURANT_STATUS_CHOICES, 
        default='OPEN'
    )
    status = models.BooleanField(default=True)
    cuisine_types = models.JSONField(default=list, blank=True)

    # --- Vendor operations settings (used by the Settings / Hours pages) ---
    business_hours = models.JSONField(default=list, blank=True)
    notification_prefs = models.JSONField(default=dict, blank=True)
    bank_details = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.name} ({self.get_business_type_display()})"


# --- 2. CATEGORY MODEL ---
class Category(AppBaseModel):
    restaurant = models.ForeignKey(
        Restaurant, 
        on_delete=models.CASCADE, 
        related_name='categories'
    )
    name = models.CharField(max_length=100)
    status = models.BooleanField(default=True)
    type = models.CharField(
        max_length=20,
        choices=CATEGORY_TYPE_CHOICES,
        default='FOOD',
        blank=True,
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', null=True, blank=True)
    display_order = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.name} ({self.restaurant.name})"


# --- 3. PRODUCT MODEL (formerly Food) ---
class Product(AppBaseModel):
    restaurant = models.ForeignKey(
        Restaurant, 
        on_delete=models.CASCADE, 
        related_name='products'
    )
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        related_name='products'
    )
    type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPE_CHOICES,
        default='RESTAURANT',
        help_text='GROCERY or RESTAURANT - primary source of truth classification.',
    )
    name = models.CharField(max_length=255)
    brand = models.CharField(max_length=100, null=True, blank=True)
    description = models.TextField()
    
    # ImageField for Product Photos
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Grocery Specific Fields
    unit = models.CharField(
        max_length=20, 
        default="1 unit", 
        help_text="e.g., 1kg, 500g, 1pc"
    )
    stock_count = models.PositiveIntegerField(default=0) 
    sku = models.CharField(max_length=100, default="", help_text="Stock Keeping Unit")
    expiry_date = models.DateField(null=True, blank=True, help_text="Product expiry date")
    
    is_available = models.BooleanField(default=True)
    kitchen_status = models.CharField(
        max_length=20,
        choices=KITCHEN_STATUS_CHOICES,
        default='ACTIVE',
        help_text='Active/Inactive for the Menu Items dashboard.',
    )
    is_veg = models.BooleanField(default=True)
    preparation_time = models.IntegerField(help_text="In minutes", default=15)
    calories = models.IntegerField(null=True, blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    archived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def __str__(self):
        return f"{self.name} - {self.unit} ({self.restaurant.name})"


# --- 4. PRODUCT VARIANTS (e.g. Small vs Large Milk) ---
class ProductVariant(AppBaseModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPE_CHOICES,
        default='RESTAURANT',
        help_text='Must match the parent Product.type',
    )
    name = models.CharField(max_length=100) # e.g. "Pack of 6", "2kg"
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_count = models.PositiveIntegerField(default=0)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    archived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def save(self, *args, **kwargs):
        # Enforce consistency: type must match the parent Product.type
        if self.product_id and self.product.type:
            self.type = self.product.type
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} - {self.name}"


# --- 5. PRODUCT IMAGES (gallery for a Product) ---
class ProductImage(AppBaseModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPE_CHOICES,
        default='RESTAURANT',
        help_text='Must match the parent Product.type',
    )
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    image_url = models.TextField(blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    archived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def save(self, *args, **kwargs):
        # Enforce consistency: type must match the parent Product.type
        if self.product_id and self.product.type:
            self.type = self.product.type
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} image: {self.image_url or self.image}"


# --- 6. WISHLIST (Favorites) ---
class Wishlist(AppBaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='wishlist'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'product') # Prevents duplicate hearts

    def __str__(self):
        return f"{self.user.full_name} loves {self.product.name}"


# --- 6. REVIEW MODELS ---
class RestaurantReview(AppBaseModel):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(default=5) 
    comment = models.TextField()

    def __str__(self):
        return f"{self.user.full_name} -> {self.restaurant.name} ({self.rating} stars)"

class ProductReview(AppBaseModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(default=5)
    comment = models.TextField()

    def __str__(self):
        return f"{self.user.full_name} -> {self.product.name} ({self.rating} stars)"

class ProductReviewResponse(AppBaseModel):
    review = models.OneToOneField(ProductReview, on_delete=models.CASCADE, related_name='response')
    responder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.TextField()

    def __str__(self):
        return f"Response by {self.responder.full_name} to review for {self.review.product.name}"



# --- 7. DELIVERY ZONE (Vendor Dashboard - Delivery Zones section) ---
class DeliveryZone(AppBaseModel):
    ACTIVE_STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
    )

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='delivery_zones')
    name = models.CharField(max_length=100)
    area = models.CharField(max_length=255)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    minimum_order = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estimated_time = models.IntegerField(default=30, help_text="In minutes")
    status = models.CharField(max_length=20, choices=ACTIVE_STATUS_CHOICES, default='ACTIVE')

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    archived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def __str__(self):
        return f"{self.name} ({self.restaurant.name})"


# --- 8. INVENTORY LOG (stock-change history) ---
class InventoryLog(AppBaseModel):
    CHANGE_REASON_CHOICES = (
        ('RESTOCK', 'Restock'),
        ('ORDER', 'Order'),
        ('DAMAGED', 'Damaged'),
        ('RETURN', 'Return'),
        ('ADJUSTMENT', 'Adjustment'),
    )

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='inventory_logs')
    change_amount = models.IntegerField(default=0, help_text="Positive = stock added, negative = stock removed")
    reason = models.CharField(max_length=20, choices=CHANGE_REASON_CHOICES, default='ADJUSTMENT')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def __str__(self):
        return f"{self.product.name} {self.change_amount:+d} ({self.get_reason_display()})"


# --- 9. NOTIFICATIONS (Vendor real-time + persisted history) ---
class Notification(AppBaseModel):
    """
    Restaurant-scoped notification records shown in the Vendor dashboard.
    Records are created from existing events (new orders, status changes,
    new reviews, availability alerts, platform announcements) and can also be
    pushed live over the realtime WebSocket.
    """
    TYPE_NEW_ORDER = 'NEW_ORDER'
    TYPE_ORDER_ACCEPTED = 'ORDER_ACCEPTED'
    TYPE_ORDER_REJECTED = 'ORDER_REJECTED'
    TYPE_ORDER_CANCELLED = 'ORDER_CANCELLED'
    TYPE_ORDER_DELAYED = 'ORDER_DELAYED'
    TYPE_DELIVERY_ASSIGNED = 'DELIVERY_ASSIGNED'
    TYPE_DELIVERY_ARRIVED = 'DELIVERY_ARRIVED'
    TYPE_PAYMENT_UPDATE = 'PAYMENT_UPDATE'
    TYPE_SETTLEMENT_UPDATE = 'SETTLEMENT_UPDATE'
    TYPE_NEW_REVIEW = 'NEW_REVIEW'
    TYPE_PRODUCT_ISSUE = 'PRODUCT_ISSUE'
    TYPE_AVAILABILITY_ALERT = 'AVAILABILITY_ALERT'
    TYPE_OFFER_PROMOTION = 'OFFER_PROMOTION'
    TYPE_PLATFORM_ANNOUNCEMENT = 'PLATFORM_ANNOUNCEMENT'

    NOTIFICATION_TYPE_CHOICES = (
        (TYPE_NEW_ORDER, 'New Order'),
        (TYPE_ORDER_ACCEPTED, 'Order Accepted'),
        (TYPE_ORDER_REJECTED, 'Order Rejected'),
        (TYPE_ORDER_CANCELLED, 'Order Cancelled'),
        (TYPE_ORDER_DELAYED, 'Order Delayed'),
        (TYPE_DELIVERY_ASSIGNED, 'Delivery Assigned'),
        (TYPE_DELIVERY_ARRIVED, 'Delivery Arrived'),
        (TYPE_PAYMENT_UPDATE, 'Payment Update'),
        (TYPE_SETTLEMENT_UPDATE, 'Settlement Update'),
        (TYPE_NEW_REVIEW, 'New Review'),
        (TYPE_PRODUCT_ISSUE, 'Product Issue'),
        (TYPE_AVAILABILITY_ALERT, 'Availability Alert'),
        (TYPE_OFFER_PROMOTION, 'Offer / Promotion'),
        (TYPE_PLATFORM_ANNOUNCEMENT, 'Platform Announcement'),
    )

    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name='notifications'
    )
    type = models.CharField(max_length=32, choices=NOTIFICATION_TYPE_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    # Relative dashboard route to open when the vendor clicks the notification.
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_type_display()}] {self.title} -> {self.restaurant.name}"