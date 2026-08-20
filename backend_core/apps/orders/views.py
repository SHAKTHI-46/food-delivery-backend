import uuid
import razorpay
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import Cart, CartItem, Order, OrderItem, Coupon
from .serializers import (
    CartSerializer,
    OrderSerializer,
    VendorOrderSerializer,
)
from apps.restaurants.models import Product
from apps.users.models import UserAddress, DeliveryPartner
from apps.common.permissions import IsAdminOrRestaurantOwner, IsDeliveryPartner

# Initialize Razorpay Client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

class CartViewSet(viewsets.ModelViewSet):
    """
    Handles Shopping Cart operations and Razorpay Checkout initiation.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = CartSerializer

    def get_queryset(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return Cart.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def add_item(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        # Accept both food_id (legacy customer app) and product_id
        product_id = request.data.get('product_id') or request.data.get('food_id')
        quantity = int(request.data.get('quantity', 1))

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        if cart.restaurant and cart.restaurant != product.restaurant:
            return Response({
                "error": f"Your cart already has items from {cart.restaurant.name}. Please clear it first."
            }, status=status.HTTP_400_BAD_REQUEST)

        cart.restaurant = product.restaurant
        cart.save()

        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created:
            item.quantity += quantity
        else:
            item.quantity = quantity
        item.save()

        return Response({"message": f"Added {product.name} to cart."}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def checkout(self, request):
        """
        1. Validates Stock & Coupons
        2. Creates Razorpay Order
        3. Creates Django Order (PENDING)
        4. Returns Payment Details to Frontend
        """
        address_id = request.data.get('address_id')
        coupon_code = request.data.get('coupon_code')

        if not address_id:
            return Response({"error": "Please select a delivery address"}, status=400)

        try:
            cart = Cart.objects.get(user=request.user)
            address = UserAddress.objects.get(id=address_id, user=request.user)
        except (Cart.DoesNotExist, UserAddress.DoesNotExist):
            return Response({"error": "Cart or Address not found"}, status=404)

        if not cart.items.exists():
            return Response({"error": "Cart is empty"}, status=400)

        # --- FINANCIAL CALCULATIONS ---
        subtotal = sum(item.product.price * item.quantity for item in cart.items.all())
        discount_amount = 0
        applied_coupon = None

        if coupon_code:
            try:
                coupon = Coupon.objects.get(code__iexact=coupon_code, active=True, 
                                            valid_from__lte=timezone.now(), 
                                            valid_to__gte=timezone.now())
                if subtotal >= coupon.min_order_value:
                    applied_coupon = coupon
                    discount_amount = (subtotal * coupon.discount_value / 100) if coupon.discount_type == 'PERCENT' else coupon.discount_value
                else:
                    return Response({"error": f"Min order ₹{coupon.min_order_value} required"}, status=400)
            except Coupon.DoesNotExist:
                return Response({"error": "Invalid coupon"}, status=400)

        delivery_fee = 20.00
        tax = (subtotal - discount_amount) * 0.05
        grand_total = (subtotal - discount_amount) + delivery_fee + tax
        
        # Razorpay expects amount in PAISE (₹1 = 100 paise)
        razorpay_amount = int(grand_total * 100)

        try:
            with transaction.atomic():
                # 1. STOCK VALIDATION
                for item in cart.items.all():
                    if item.product.stock_count < item.quantity:
                        return Response({"error": f"Low stock: {item.product.name}"}, status=400)

                # 2. INITIATE RAZORPAY ORDER
                razorpay_order = razorpay_client.order.create({
                    "amount": razorpay_amount,
                    "currency": "INR",
                    "payment_capture": "1"
                })

                # 3. SNAPSHOT ADDRESS
                full_addr = f"{address.address_line}, {address.landmark}, {address.city}, {address.state} - {address.postal_code}"
                
                # 4. CREATE ORDER (Linked to Razorpay ID)
                order = Order.objects.create(
                    user=request.user,
                    restaurant=cart.restaurant,
                    order_number=f"ORD-{str(uuid.uuid4())[:8].upper()}",
                    subtotal=subtotal,
                    coupon=applied_coupon,
                    discount_amount=discount_amount,
                    delivery_fee=delivery_fee,
                    tax=tax,
                    total_amount=grand_total,
                    delivery_address=full_addr,
                    status='PENDING',
                    razorpay_order_id=razorpay_order['id']
                )

                # 5. MOVE ITEMS & REDUCE STOCK
                for item in cart.items.all():
                    OrderItem.objects.create(
                        order=order, product=item.product, 
                        price=item.product.price, quantity=item.quantity
                    )
                    item.product.stock_count -= item.quantity
                    item.product.save()

                # 6. WIPE CART
                cart.items.all().delete()
                cart.restaurant = None
                cart.save()

            return Response({
                "message": "Payment Required",
                "order_number": order.order_number,
                "razorpay_order_id": razorpay_order['id'],
                "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                "amount": grand_total
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"error": f"Razorpay connection failed: {str(e)}"}, status=500)

    @action(detail=False, methods=['delete'])
    def clear_cart(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        cart.restaurant = None
        cart.save()
        return Response({"message": "Cart cleared"}, status=status.HTTP_204_NO_CONTENT)


class PaymentVerificationView(APIView):
    """
    Called by Frontend after user successfully pays via Razorpay popup.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Data from frontend
        params_dict = {
            'razorpay_order_id': request.data.get('razorpay_order_id'),
            'razorpay_payment_id': request.data.get('razorpay_payment_id'),
            'razorpay_signature': request.data.get('razorpay_signature')
        }

        try:
            # 1. Verify Razorpay Signature
            razorpay_client.utility.verify_payment_signature(params_dict)

            # 2. Mark Order as Confirmed
            order = Order.objects.get(razorpay_order_id=params_dict['razorpay_order_id'])
            order.payment_status = True
            order.razorpay_payment_id = params_dict['razorpay_payment_id']
            order.razorpay_signature = params_dict['razorpay_signature']
            order.status = 'CONFIRMED'
            order.save()

            return Response({"message": "Payment verified. Preparing your order!"}, status=200)

        except Exception:
            return Response({"error": "Fraudulent or Invalid payment signature!"}, status=400)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Customer Perspective: Order History"""
    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')


class VendorOrderViewSet(viewsets.ModelViewSet):
    """
    Kitchen / vendor order management.

    Permissions:
      - SUPER_ADMIN (superuser / staff / Admin role) sees and manages orders
        across ALL restaurants.
      - VENDOR / OWNER (Restaurant Owner role) sees and manages ONLY their own
        restaurant's orders.
      - Customers / Delivery Partners / others are denied (no web-dashboard).
    """
    permission_classes = [IsAuthenticated, IsAdminOrRestaurantOwner]
    serializer_class = VendorOrderSerializer

    def get_queryset(self):
        user = self.request.user
        # SUPER_ADMIN: full visibility across every restaurant.
        if user.is_superuser or user.is_staff or (user.role and user.role.name == 'Admin'):
            return Order.objects.all().order_by('-created_at')
        # VENDOR / OWNER: strictly scoped to their own restaurant.
        return Order.objects.filter(restaurant__owner=user).order_by('-created_at')

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """
        Kitchen-focused status transition endpoint.

        Enforces the kitchen workflow so invalid transitions are rejected
        at the API level:
            PENDING/CONFIRMED  ->  PREPARING  (accept order)
            PREPARING          ->  READY      (mark ready)
            READY / OUT_FOR_DELIVERY -> DELIVERED (picked up / completed)
        """
        order = self.get_object()
        new_status = request.data.get('status')
        valid_statuses = [c[0] for c in Order.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response({"error": "Invalid status"}, status=400)

        allowed = {
            'PENDING': {'PREPARING'},
            'CONFIRMED': {'PREPARING'},
            'PREPARING': {'READY'},
            'READY': {'DELIVERED'},
            'OUT_FOR_DELIVERY': {'DELIVERED'},
        }
        current = order.status
        # Completed / cancelled orders are terminal — no further transitions.
        if current in ('DELIVERED', 'CANCELLED'):
            return Response(
                {"error": f"Order already {current.lower()}, cannot change status."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if new_status != current and current in allowed and new_status not in allowed[current]:
            return Response(
                {
                    "error": (
                        f"Invalid status transition: {current} -> {new_status}. "
                        f"Allowed: {', '.join(sorted(allowed[current]))}"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = new_status
        order.save()
        return Response({
            "message": f"Updated to {new_status}",
            "order": self.get_serializer(order).data,
        })


class DriverOrderViewSet(viewsets.ModelViewSet):
    """Driver Perspective: Logistics"""
    permission_classes = [IsAuthenticated, IsDeliveryPartner]
    serializer_class = VendorOrderSerializer

    def get_queryset(self):
        return Order.objects.filter(
            Q(status='CONFIRMED') | Q(delivery_partner__user=self.request.user)
        ).order_by('-created_at')

    @action(detail=True, methods=['post'])
    def accept_delivery(self, request, pk=None):
        order = self.get_object()
        if order.delivery_partner:
            return Response({"error": "Already assigned"}, status=400)
        order.delivery_partner = request.user.delivery_profile
        order.status = 'OUT_FOR_DELIVERY'
        order.save()
        return Response({"message": "Order assigned to you!"})

    @action(detail=True, methods=['post'])
    def mark_delivered(self, request, pk=None):
        order = self.get_object()
        order.status = 'DELIVERED'
        order.save()
        return Response({"message": "Delivered successfully!"})