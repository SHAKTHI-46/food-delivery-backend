from rest_framework import serializers
from .models import Cart, CartItem, Order, OrderItem, OrderStatusHistory

# --- CART SERIALIZERS (For active shopping) ---

class CartItemSerializer(serializers.ModelSerializer):
    """
    Serializes items currently in the user's shopping cart.
    Includes unit and brand info for Grocery support.
    """
    product_name = serializers.ReadOnlyField(source='product.name')
    product_price = serializers.ReadOnlyField(source='product.price')
    product_unit = serializers.ReadOnlyField(source='product.unit') # e.g., "1 kg"
    product_brand = serializers.ReadOnlyField(source='product.brand')
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            'id', 'product', 'product_name', 'product_brand', 
            'product_price', 'product_unit', 'quantity', 'subtotal'
        ]

    def get_subtotal(self, obj):
        # Calculate subtotal for this specific item
        return obj.product.price * obj.quantity


class CartSerializer(serializers.ModelSerializer):
    """
    Serializes the user's cart including all products and calculated grand total.
    """
    items = CartItemSerializer(many=True, read_only=True)
    restaurant_name = serializers.ReadOnlyField(source='restaurant.name')
    # Helps UI distinguish between Grocery and Restaurant carts
    business_type = serializers.ReadOnlyField(source='restaurant.business_type')
    grand_total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'restaurant', 'restaurant_name', 'business_type', 'items', 'grand_total']

    def get_grand_total(self, obj):
        # Sum up the prices of all items in the cart
        return sum(item.product.price * item.quantity for item in obj.items.all())


# --- ORDER SERIALIZERS (For permanent records & history) ---

class OrderItemSerializer(serializers.ModelSerializer):
    """
    Serializes items that have already been purchased.
    Displays the unit (e.g. 1kg) from the product at the time of viewing history.
    """
    product_name = serializers.ReadOnlyField(source='product.name')
    unit = serializers.ReadOnlyField(source='product.unit')
    brand = serializers.ReadOnlyField(source='product.brand')

    class Meta:
        model = OrderItem
        fields = ['product_name', 'brand', 'unit', 'price', 'quantity']


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusHistory
        fields = ['status', 'notes', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    """
    Serializes the final Order for the customer's receipts and history.
    """
    items = OrderItemSerializer(many=True, read_only=True)
    restaurant_name = serializers.ReadOnlyField(source='restaurant.name')
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    # Shows "Grocery Store" or "Restaurant" in history
    store_type = serializers.ReadOnlyField(source='restaurant.get_business_type_display')

    class Meta:
        model = Order
        fields = [
            'id', 
            'order_number', 
            'restaurant_name', 
            'store_type',
            'items',
            'status_history',
            'subtotal', 
            'delivery_fee', 
            'tax', 
            'total_amount', 
            'status', 
            'payment_status',
            'delivery_address',
            'created_at'
        ]


# --- VENDOR SERIALIZERS (For Restaurant/Store Owners) ---

class VendorOrderSerializer(serializers.ModelSerializer):
    """
    Serializer for Store Owners / kitchen staff to manage incoming orders.
    Includes customer contact details and all the fields the Kitchen
    Dashboard needs. Every bonus field is read-only and derived from
    existing model data (no schema change), so this serializer stays
    backward compatible with the existing Orders page.
    """
    customer_name = serializers.ReadOnlyField(source='user.full_name')
    customer_phone = serializers.ReadOnlyField(source='user.phone')
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_label = serializers.SerializerMethodField()
    order_type = serializers.SerializerMethodField()
    special_instructions = serializers.SerializerMethodField()
    preparation_time = serializers.SerializerMethodField()
    eta_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id',
            'order_number',
            'customer_name',
            'customer_phone',
            'items',
            'total_amount',
            'status',
            'status_display',
            'payment_status',
            'payment_status_label',
            'order_type',
            'special_instructions',
            'preparation_time',
            'eta_minutes',
            'delivery_address',
            'created_at',
        ]

    def get_payment_status_label(self, obj):
        return "Paid" if obj.payment_status else "Pending"

    def get_order_type(self, obj):
        # "PICKUP" when no physical delivery partner/address is involved,
        # otherwise "DELIVERY". Existing orders are delivery by default.
        if getattr(obj, 'is_pickup', False):
            return "PICKUP"
        return "DELIVERY"

    def get_special_instructions(self, obj):
        return getattr(obj, 'special_instructions', '') or ''

    def get_preparation_time(self, obj):
        times = [
            i.product.preparation_time
            for i in obj.items.all()
            if i.product and i.product.preparation_time
        ]
        if times:
            return max(times)
        return obj.restaurant.average_preparation_time or 15

    def get_eta_minutes(self, obj):
        return self.get_preparation_time(obj)