from rest_framework import generics, viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from .models import (
    Restaurant, Category, Product, ProductReview, Wishlist,
    ProductVariant, ProductImage, DeliveryZone, InventoryLog,
)
from .serializers import (
    RestaurantListSerializer, 
    RestaurantDetailSerializer, 
    RestaurantWriteSerializer,
    ProductSerializer, 
    CategorySerializer,
    ProductReviewSerializer,
    WishlistSerializer,
    AdminProductSerializer,
    AdminProductCreateUpdateSerializer,
    AdminCategorySerializer,
    AdminProductVariantSerializer,
    AdminProductImageSerializer,
    AdminDeliveryZoneSerializer,
    AdminInventoryLogSerializer,
)
from apps.common.permissions import IsAdminOrRestaurantOwner

# --- 1. HOME PAGE API ---
class HomePageView(APIView):
    """
    Super-endpoint to provide all data for the Figma Home Screen (12_home_page).
    Returns Categories, Best Sellers, and Featured items in a single call.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        # 1. Fetch all active categories (Vegetables, Fruits, etc.)
        categories = Category.objects.filter(status=True)[:10]
        
        # 2. Fetch "Best Selling" (Items with high stock levels or specific ranking)
        best_selling = Product.objects.filter(is_available=True).order_by('-stock_count')[:6]
        
        # 3. Fetch "Featured Products" (Items currently having a discount price)
        featured = Product.objects.filter(discount_price__isnull=False)[:6]

        # 4. Fetch Nearby Stores (Both Grocery and Restaurants)
        stores = Restaurant.objects.filter(status=True)[:5]

        return Response({
            "categories": CategorySerializer(categories, many=True).data,
            "best_selling": ProductSerializer(best_selling, many=True).data,
            "featured_products": ProductSerializer(featured, many=True).data,
            "stores": RestaurantListSerializer(stores, many=True).data,
            "banners": [
                {
                    "id": 1,
                    "title": "Exclusive Offer",
                    "subtitle": "Get 30% Off on Fruits",
                    "image_url": "https://res.cloudinary.com/demo/image/upload/v1631234567/sample_banner.jpg"
                }
            ]
        })

# --- 2. SEARCH & FILTERING ---
class ProductSearchView(generics.ListAPIView):
    """
    Matches the Search Bar in your Figma.
    Searches across Product Name, Brand Name, Category Name, and Store Name.
    """
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        query = self.request.query_params.get('q', '')
        if not query:
            return Product.objects.none()
        
        # Advanced query to find items across multiple related tables
        return Product.objects.filter(
            Q(name__icontains=query) | 
            Q(brand__icontains=query) | 
            Q(category__name__icontains=query) |
            Q(restaurant__name__icontains=query)
        ).filter(is_available=True).distinct()

# --- 3. STORE LISTING & DETAIL ---
class RestaurantListView(generics.ListAPIView):
    """
    Returns a list of all Stores. 
    Usage: /api/restaurants/list/?type=GROCERY or ?type=RESTAURANT
    """
    serializer_class = RestaurantListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Restaurant.objects.filter(status=True, is_archived=False)
        business_type = self.request.query_params.get('type')
        if business_type:
            queryset = queryset.filter(business_type=business_type)
        return queryset

class RestaurantDetailView(generics.RetrieveAPIView):
    """Returns the full store profile and the nested menu/product list."""
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantDetailSerializer
    permission_classes = [AllowAny]


class RestaurantMeView(APIView):
    """
    GET/PUT/PATCH the authenticated vendor's own restaurant profile.
    Returns 404 if the user does not own an active restaurant.
    """
    permission_classes = [IsAuthenticated]

    def get_restaurant(self, request):
        return request.user.restaurants.filter(
            status=True, is_archived=False
        ).first()

    def get(self, request):
        restaurant = self.get_restaurant(request)
        if not restaurant:
            return Response(
                {"detail": "No restaurant found for this user."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = RestaurantDetailSerializer(
            restaurant, context={"request": request}
        )
        return Response(serializer.data)

    def put(self, request):
        restaurant = self.get_restaurant(request)
        if not restaurant:
            return Response(
                {"detail": "No restaurant found for this user."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = RestaurantWriteSerializer(
            restaurant, data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            RestaurantDetailSerializer(restaurant, context={"request": request}).data
        )

    def patch(self, request):
        restaurant = self.get_restaurant(request)
        if not restaurant:
            return Response(
                {"detail": "No restaurant found for this user."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = RestaurantWriteSerializer(
            restaurant, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            RestaurantDetailSerializer(restaurant, context={"request": request}).data
        )


# --- 4. WISHLIST VIEWSET (Heart Icon Logic) ---
class WishlistViewSet(viewsets.ModelViewSet):
    """
    Handles adding and removing items from the user's favorites.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = WishlistSerializer

    def get_queryset(self):
        # Users only see their own favorites
        return Wishlist.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def toggle(self, request):
        """
        Custom action to 'heart' or 'unheart' a product.
        POST Body: {"product_id": "UUID_HERE"}
        """
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({"error": "product_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Check if it already exists
        wishlist_item = Wishlist.objects.filter(user=request.user, product_id=product_id)

        if wishlist_item.exists():
            wishlist_item.delete()
            return Response({"message": "Removed from wishlist", "is_favorited": False}, status=status.HTTP_200_OK)
        
        # Otherwise, create it
        Wishlist.objects.create(user=request.user, product_id=product_id)
        return Response({"message": "Added to wishlist", "is_favorited": True}, status=status.HTTP_201_CREATED)

# --- 5. REVIEW & RATING SYSTEM ---
class ProductReviewViewSet(viewsets.ModelViewSet):
    """
    Allows customers to view and post reviews/ratings for products.
    Vendors can reply to reviews.
    """
    serializer_class = ProductReviewSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = PageNumberPagination

    def get_queryset(self):
        user = self.request.user
        queryset = ProductReview.objects.all()

        # Filter by restaurant
        if not user.is_superuser:
            queryset = queryset.filter(product__restaurant__owner=user)
        else:
            restaurant_id = self.request.query_params.get('restaurant_id')
            if restaurant_id:
                queryset = queryset.filter(product__restaurant_id=restaurant_id)

        # Filter by replied/not_replied
        filter_status = self.request.query_params.get('filter')
        if filter_status == 'replied':
            queryset = queryset.filter(response__isnull=False)
        elif filter_status == 'not_replied':
            queryset = queryset.filter(response__isnull=True)
            
        # Search
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(user__full_name__icontains=search) | Q(comment__icontains=search)
            )

        # Sort
        ordering = self.request.query_params.get('ordering', 'newest')
        if ordering == 'newest':
            queryset = queryset.order_by('-created_at')
        elif ordering == 'oldest':
            queryset = queryset.order_by('created_at')
        elif ordering == 'highest':
            queryset = queryset.order_by('-rating')
        elif ordering == 'lowest':
            queryset = queryset.order_by('rating')

        return queryset

    def perform_create(self, serializer):
        from apps.orders.models import OrderItem
        product_id = self.request.data.get('product')
        
        has_purchased = OrderItem.objects.filter(
            order__user=self.request.user,
            order__status='DELIVERED',
            product_id=product_id
        ).exists()

        if not has_purchased:
            pass
        
        review = serializer.save(user=self.request.user)

        # Notify the product's restaurant owner that a new review/rating arrived.
        try:
            from apps.restaurants.notification_service import create_notification
            restaurant = review.product.restaurant if review.product else None
            if restaurant:
                create_notification(
                    restaurant,
                    ntype="NEW_REVIEW",
                    title=f"New {review.rating}-star review",
                    message=f"{self.request.user.full_name} reviewed {review.product.name}.",
                    link="/reviews",
                )
        except Exception as e:
            print(f"Review Notification Error: {e}")

    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrRestaurantOwner])
    def reply(self, request, pk=None):
        review = self.get_object()
        if hasattr(review, 'response'):
            return Response({'error': 'A response to this review already exists.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ProductReviewResponseSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(review=review, responder=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# --- 8. ADMIN / INVENTORY APIs ---
class InventoryPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminProductViewSet(viewsets.ModelViewSet):
    """
    Admin-facing CRUD for Products (Food).
    Supports filtering by business type, category, and search.
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    pagination_class = InventoryPagination

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return AdminProductCreateUpdateSerializer
        return AdminProductSerializer

    def get_queryset(self):
        queryset = Product.objects.select_related('restaurant', 'category').filter(
            is_archived=False
        )

        # Filter by business type (GROCERY or RESTAURANT)
        business_type = self.request.query_params.get('type')
        if business_type:
            queryset = queryset.filter(restaurant__business_type=business_type)

        # Filter by category
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        # Search by name, sku, or brand
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(sku__icontains=search) |
                Q(brand__icontains=search)
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()

    @action(detail=True, methods=['patch'])
    def stock(self, request, pk=None):
        """
        Dedicated endpoint for updating stock count only.
        PATCH /inventory/products/{id}/stock/
        Body: { "stock_count": 10 }
        """
        product = self.get_object()
        stock_count = request.data.get('stock_count')

        if stock_count is None:
            return Response(
                {"detail": "stock_count is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            stock_count = int(stock_count)
            if stock_count < 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"detail": "stock_count must be a non-negative integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product.stock_count = stock_count
        product.save(update_fields=['stock_count', 'updated_at'])

        serializer = AdminProductSerializer(product, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def availability(self, request, pk=None):
        """
        Toggle product availability.
        PATCH /inventory/products/{id}/availability/
        Body: { "is_active": true/false }
        """
        product = self.get_object()
        is_active = request.data.get('is_active')

        if is_active is None:
            return Response(
                {"detail": "is_active is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product.is_available = bool(is_active)
        product.save(update_fields=['is_available', 'updated_at'])

        serializer = AdminProductSerializer(product, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def kitchen_status(self, request, pk=None):
        """
        Toggle the kitchen status (Active / Inactive) used by the Menu Items dashboard.
        PATCH /inventory/products/{id}/kitchen_status/
        Body: { "kitchen_status": "ACTIVE" | "INACTIVE" }
        """
        product = self.get_object()
        new_status = request.data.get('kitchen_status')

        valid = [c[0] for c in product.KITCHEN_STATUS_CHOICES]
        if new_status not in valid:
            return Response(
                {"detail": f"kitchen_status must be one of {valid}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product.kitchen_status = new_status
        product.save(update_fields=['kitchen_status', 'updated_at'])

        serializer = AdminProductSerializer(product, context={'request': request})
        return Response(serializer.data)


class AdminCategoryViewSet(viewsets.ModelViewSet):
    """
    Admin-facing CRUD for Categories.
    Supports filtering by business type via the restaurant relationship.
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    serializer_class = AdminCategorySerializer
    pagination_class = InventoryPagination

    def get_queryset(self):
        queryset = Category.objects.select_related('restaurant')

        # Filter by business type through the restaurant relationship
        business_type = self.request.query_params.get('type')
        if business_type:
            queryset = queryset.filter(restaurant__business_type=business_type)

        return queryset


class AdminProductVariantViewSet(viewsets.ModelViewSet):
    """
    Admin-facing CRUD for ProductVariants.
    The variant type is always derived from its parent Product.
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    serializer_class = AdminProductVariantSerializer
    pagination_class = InventoryPagination

    def get_queryset(self):
        queryset = ProductVariant.objects.select_related('product').filter(is_archived=False)
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()


class AdminProductImageViewSet(viewsets.ModelViewSet):
    """
    Admin-facing CRUD for ProductImages.
    The image type is always derived from its parent Product.
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    serializer_class = AdminProductImageSerializer
    pagination_class = InventoryPagination

    def get_queryset(self):
        queryset = ProductImage.objects.select_related('product').filter(is_archived=False)
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()


class AdminDeliveryZoneViewSet(viewsets.ModelViewSet):
    """
    Admin/vendor-facing CRUD for Delivery Zones (Vendor Dashboard).
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    serializer_class = AdminDeliveryZoneSerializer
    pagination_class = InventoryPagination

    def get_queryset(self):
        queryset = DeliveryZone.objects.select_related('restaurant').filter(is_archived=False)

        # Scope to the requesting owner's own restaurant(s) when not a superuser/staff.
        if not (self.request.user.is_superuser or self.request.user.is_staff):
            queryset = queryset.filter(restaurant__owner=self.request.user)

        restaurant_id = self.request.query_params.get('restaurant')
        if restaurant_id:
            queryset = queryset.filter(restaurant_id=restaurant_id)

        return queryset


class AdminInventoryLogViewSet(viewsets.ModelViewSet):
    """
    Admin/vendor-facing CRUD for InventoryLog (stock-change history).
    """
    permission_classes = [IsAdminOrRestaurantOwner]
    serializer_class = AdminInventoryLogSerializer
    pagination_class = InventoryPagination

    def get_queryset(self):
        queryset = InventoryLog.objects.select_related('product__restaurant')

        if not (self.request.user.is_superuser or self.request.user.is_staff):
            queryset = queryset.filter(product__restaurant__owner=self.request.user)

        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)

        return queryset.order_by('-created_at')