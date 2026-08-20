from rest_framework import serializers
from django.db.models import Avg
import re
from .models import (
    Restaurant, Category, Product, ProductReview, RestaurantReview,
    ProductVariant, ProductImage, Wishlist, DeliveryZone, InventoryLog,
    ProductReviewResponse, Notification,
)

# --- 1. PRODUCT VARIANT SERIALIZER ---
class ProductVariantSerializer(serializers.ModelSerializer):
    """
    Handles different sizes or versions of a product (e.g., 500ml vs 1L Milk).
    """
    class Meta:
        model = ProductVariant
        fields = ['id', 'name', 'price', 'stock_count']


# --- 1b. PRODUCT IMAGE SERIALIZER ---
class ProductImageSerializer(serializers.ModelSerializer):
    """
    Serializes gallery images belonging to a Product.
    """
    image_url = serializers.ImageField(source='image', use_url=True, required=False, allow_null=True)

    class Meta:
        model = ProductImage
        fields = ['id', 'type', 'image', 'image_url']


# --- 2. PRODUCT SERIALIZER ---
class ProductSerializer(serializers.ModelSerializer):
    """
    Main Product Serializer. Includes nested variants, dynamic ratings, 
    and Cloudinary image URLs.
    """
    image = serializers.ImageField(use_url=True, required=False)
    variants = ProductVariantSerializer(many=True, read_only=True) # Nested Variants
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'restaurant', 'category', 'type', 'name', 'brand', 
            'description', 'price', 'discount_price', 'unit', 
            'image', 'stock_count', 'is_available', 'kitchen_status', 'is_veg', 
            'preparation_time', 'calories', 'average_rating', 
            'review_count', 'variants'
        ]

    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else 0.0

    def get_review_count(self, obj):
        return obj.reviews.count()


# --- 3. WISHLIST SERIALIZER ---
class WishlistSerializer(serializers.ModelSerializer):
    """
    Serializes the user's favorite products.
    Nests the full ProductSerializer so the frontend can render product cards.
    """
    product_details = ProductSerializer(source='product', read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'product', 'product_details', 'created_at']


# --- 4. CATEGORY SERIALIZER ---
class CategorySerializer(serializers.ModelSerializer):
    products = ProductSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'status', 'type', 'description', 'image', 'display_order', 'products']


# --- 5. STORE / RESTAURANT LIST SERIALIZER ---
class RestaurantListSerializer(serializers.ModelSerializer):
    business_type_display = serializers.CharField(source='get_business_type_display', read_only=True)
    logo = serializers.ImageField(use_url=True, required=False)
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = [
            'id', 'name', 'business_type', 'business_type_display', 
            'logo', 'rating', 'average_rating', 'city', 'address_line'
        ]
    
    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else 0.0


# --- 6. STORE DETAIL SERIALIZER ---
class RestaurantDetailSerializer(serializers.ModelSerializer):
    categories = CategorySerializer(many=True, read_only=True)
    business_type_display = serializers.CharField(source='get_business_type_display', read_only=True)
    restaurant_status_display = serializers.CharField(source='get_restaurant_status_display', read_only=True)
    logo = serializers.ImageField(use_url=True, required=False)
    banner = serializers.ImageField(use_url=True, required=False)
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = [
            'id', 'owner_name', 'name', 'business_type', 'business_type_display',
            'description', 'phone', 'email', 'customer_support_number',
            'logo', 'banner',
            'license_number', 'gst_number', 'fssai_license_number', 'pan_number',
            'business_registration_number',
            'address_line', 'address_line2', 'city', 'state', 'country', 'postal_code',
            'latitude', 'longitude', 'google_maps_link',
            'rating', 'average_rating',
            'delivery_radius', 'minimum_order', 'delivery_charges',
            'average_preparation_time', 'is_accepting_orders',
            'restaurant_status', 'restaurant_status_display',
            'cuisine_types', 'status', 'categories',
            'business_hours', 'notification_prefs', 'bank_details',
        ]

    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else 0.0


# --- 6a. STORE WRITE SERIALIZER ---
class RestaurantWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Restaurant
        fields = [
            'name', 'description', 'phone', 'email', 'customer_support_number',
            'owner_name', 'logo', 'banner',
            'license_number', 'gst_number', 'fssai_license_number', 'pan_number',
            'business_registration_number',
            'address_line', 'address_line2', 'city', 'state', 'country', 'postal_code',
            'latitude', 'longitude', 'google_maps_link',
            'minimum_order', 'delivery_charges', 'delivery_radius',
            'average_preparation_time', 'is_accepting_orders',
            'restaurant_status', 'cuisine_types',
            'business_hours', 'notification_prefs', 'bank_details',
        ]
        extra_kwargs = {
            'logo': {'required': False, 'allow_null': True},
            'banner': {'required': False, 'allow_null': True},
            'latitude': {'required': False, 'allow_null': True},
            'longitude': {'required': False, 'allow_null': True},
            'cuisine_types': {'required': False, 'allow_null': True},
            'customer_support_number': {'required': False, 'allow_blank': True},
            'gst_number': {'required': False, 'allow_blank': True},
            'fssai_license_number': {'required': False, 'allow_blank': True},
            'pan_number': {'required': False, 'allow_blank': True},
            'business_registration_number': {'required': False, 'allow_blank': True},
            'google_maps_link': {'required': False, 'allow_blank': True},
            'address_line2': {'required': False, 'allow_blank': True},
        }

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Restaurant name is required.")
        return value

    def validate_phone(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Phone number is required.")
        return value

    def validate_email(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Email is required.")
        return value

    def validate_gst_number(self, value):
        if value and not re.match(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$', value):
            raise serializers.ValidationError("Invalid GST number format.")
        return value

    def validate_fssai_license_number(self, value):
        if value and not re.match(r'^[0-9]{14}$', value):
            raise serializers.ValidationError("Invalid FSSAI license number format. Must be 14 digits.")
        return value

    def validate_pan_number(self, value):
        if value and not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', value):
            raise serializers.ValidationError("Invalid PAN number format.")
        return value

    def validate_average_preparation_time(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Preparation time must be a positive integer.")
        return value

    def validate_delivery_charges(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Delivery charges must be a positive number.")
        return value

    def validate_minimum_order(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Minimum order must be a positive number.")
        return value

    def validate_latitude(self, value):
        if value is not None and (value < -90 or value > 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value

    def validate_longitude(self, value):
        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value

    def validate_cuisine_types(self, value):
        if value is not None and not isinstance(value, list):
            raise serializers.ValidationError("Cuisine types must be a list.")
        return value


# --- 7. REVIEW SERIALIZERS ---
class ProductReviewResponseSerializer(serializers.ModelSerializer):
    responder_name = serializers.ReadOnlyField(source='responder.full_name')

    class Meta:
        model = ProductReviewResponse
        fields = ['id', 'responder_name', 'comment', 'created_at']

class ProductReviewSerializer(serializers.ModelSerializer):
    reviewer = serializers.ReadOnlyField(source='user.full_name')
    response = ProductReviewResponseSerializer(read_only=True)
    product_name = serializers.ReadOnlyField(source='product.name')
    order_id = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = ['id', 'reviewer', 'rating', 'comment', 'created_at', 'response', 'product_name', 'order_id']

    def get_order_id(self, obj):
        # This is a placeholder. The actual logic to get the order ID might be different.
        # For example, it could be a field on the ProductReview model.
        return None



class RestaurantReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='user.full_name')

    class Meta:
        model = RestaurantReview
        fields = ['id', 'customer_name', 'rating', 'comment', 'created_at']


# --- 8. ADMIN / INVENTORY SERIALIZERS ---
class AdminCategorySerializer(serializers.ModelSerializer):
    """Lightweight category serializer for admin dropdowns."""
    class Meta:
        model = Category
        fields = ['id', 'name', 'type', 'description', 'image', 'display_order', 'restaurant', 'status']


class AdminProductSerializer(serializers.ModelSerializer):
    """
    Admin-facing product serializer. 
    Exposes image_url, category_name, is_active, type, kitchen_status, and sku for the dashboard.
    """
    image_url = serializers.ImageField(source='image', use_url=True, required=False, allow_null=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_id = serializers.UUIDField(source='category.id', read_only=True)
    is_active = serializers.BooleanField(source='is_available', read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    kitchen_status_display = serializers.CharField(source='get_kitchen_status_display', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'brand', 'description', 'price', 'discount_price',
            'unit', 'image_url', 'stock_count', 'is_active', 'is_veg',
            'preparation_time', 'calories', 'category_name', 'category_id',
            'type', 'type_display', 'kitchen_status', 'kitchen_status_display',
            'restaurant', 'created_at', 'updated_at', 'expiry_date'
        ]
        extra_kwargs = {
            'image': {'required': False, 'allow_null': True},
            'sku': {'required': False},
            'expiry_date': {'required': False, 'allow_null': True},
        }

    def validate_price(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Price must be greater than 0.")
        return value

    def validate_stock_count(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Stock count cannot be negative.")
        return value

    def validate_image(self, value):
        if value and hasattr(value, 'content_type'):
            allowed = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
            if value.content_type not in allowed:
                raise serializers.ValidationError(
                    "Unsupported image type. Use JPEG, PNG, WebP, or GIF."
                )
        return value


class AdminProductCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Write-only serializer for creating and updating products via admin API.
    Accepts category as UUID and image as multipart upload.
    If no explicit type is provided, the product type is derived from the
    restaurant's business_type (GROCERY -> GROCERY, RESTAURANT -> RESTAURANT).
    """
    image = serializers.ImageField(required=False, allow_null=True)
    category = serializers.UUIDField(required=False, allow_null=True)
    is_active = serializers.BooleanField(source='is_available', required=False)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'brand', 'description', 'price', 'discount_price',
            'unit', 'image', 'stock_count', 'is_active', 'is_veg',
            'preparation_time', 'calories', 'category', 'restaurant',
            'type', 'kitchen_status', 'expiry_date'
        ]
        read_only_fields = ['id']

    def validate_price(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Price must be greater than 0.")
        return value

    def validate_stock_count(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Stock count cannot be negative.")
        return value

    def validate_image(self, value):
        if value and hasattr(value, 'content_type'):
            allowed = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
            if value.content_type not in allowed:
                raise serializers.ValidationError(
                    "Unsupported image type. Use JPEG, PNG, WebP, or GIF."
                )
        return value

    def validate(self, attrs):
        # Enforce/derive the product type from the restaurant when not provided
        if 'type' not in attrs:
            restaurant = attrs.get('restaurant') or getattr(self.instance, 'restaurant', None)
            if restaurant is not None:
                attrs['type'] = restaurant.business_type
        return attrs

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        validated_data['updated_by'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


# --- 9. VARIANT / IMAGE / DELIVERY ZONE / INVENTORY LOG SERIALIZERS ---
class AdminProductVariantSerializer(serializers.ModelSerializer):
    """
    Write serializer for product variants. The variant type is always derived
    from its parent Product so the two can never become inconsistent.
    """
    class Meta:
        model = ProductVariant
        fields = ['id', 'product', 'type', 'name', 'price', 'stock_count']
        read_only_fields = ['id', 'type']

    def create(self, validated_data):
        validated_data['type'] = validated_data['product'].type
        validated_data['created_by'] = self.context['request'].user
        validated_data['updated_by'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['type'] = instance.product.type
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class AdminProductImageSerializer(serializers.ModelSerializer):
    """
    Write serializer for product gallery images. The image type is always
    derived from its parent Product so the two can never become inconsistent.
    """
    image_url = serializers.ImageField(source='image', use_url=True, required=False, allow_null=True)

    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'type', 'image', 'image_url']
        read_only_fields = ['id', 'type']

    def create(self, validated_data):
        validated_data['type'] = validated_data['product'].type
        validated_data['created_by'] = self.context['request'].user
        validated_data['updated_by'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['type'] = instance.product.type
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class AdminDeliveryZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryZone
        fields = [
            'id', 'restaurant', 'name', 'area', 'delivery_fee', 'minimum_order',
            'estimated_time', 'status', 'created_at', 'updated_at', 'is_archived'
        ]
        read_only_fields = ['id']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        validated_data['updated_by'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class AdminInventoryLogSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = InventoryLog
        fields = ['id', 'product', 'product_name', 'change_amount', 'reason', 'created_at']
        read_only_fields = ['id', 'created_at']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# --- 9. NOTIFICATION SERIALIZER ---
class NotificationSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'type', 'type_display', 'title', 'message',
            'link', 'is_read', 'metadata', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']