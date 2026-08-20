"""
Vendor notification endpoints.

Expose persisted, restaurant-scoped notifications (list / unread count /
mark read / mark all read) for the Notifications dashboard page. Vendors only
ever see their own restaurant's notifications.
"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from .models import Notification
from .serializers import NotificationSerializer
from apps.common.permissions import IsAdminOrRestaurantOwner


class NotificationPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only listing of a restaurant owner's notifications with actions to
    mark a single notification or every unread notification as read.
    """
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRestaurantOwner]
    pagination_class = NotificationPagination

    def get_restaurant(self):
        user = self.request.user
        # Super admins / staff can see every restaurant; vendors only their own.
        if user.is_superuser or user.is_staff:
            self._admin_view = True
            return None
        restaurant = user.restaurants.filter(status=True, is_archived=False).first()
        return restaurant

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return Notification.objects.all()
        restaurant = user.restaurants.filter(status=True, is_archived=False).first()
        if restaurant is None:
            return Notification.objects.none()
        queryset = Notification.objects.filter(restaurant=restaurant)
        filter_value = self.request.query_params.get('filter', 'all')
        if filter_value == 'unread':
            queryset = queryset.filter(is_read=False)
        return queryset

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        user = request.user
        if user.is_superuser or user.is_staff:
            count = Notification.objects.filter(is_read=False).count()
        else:
            restaurant = user.restaurants.filter(status=True, is_archived=False).first()
            count = (
                Notification.objects.filter(restaurant=restaurant, is_read=False).count()
                if restaurant else 0
            )
        return Response({'unread_count': count})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        queryset = self.get_queryset()
        updated = queryset.filter(is_read=False).update(is_read=True)
        return Response({'updated': updated, 'status': 'ok'})

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=['is_read', 'updated_at'])
        return Response(NotificationSerializer(notification).data, status=status.HTTP_200_OK)