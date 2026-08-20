
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Count, Avg, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
import csv
from apps.common.permissions import IsAdminOrRestaurantOwner
from apps.orders.models import Order, OrderItem
from apps.restaurants.models import Restaurant
from datetime import datetime, timedelta

class AnalyticsViewSet(viewsets.ViewSet):
    """
    Provides analytics data for the restaurant owner.
    """
    permission_classes = [IsAuthenticated, IsAdminOrRestaurantOwner]

    def get_queryset(self, request):
        user = self.request.user
        # SUPER_ADMIN: full visibility across every restaurant.
        if user.is_superuser or user.is_staff or (user.role and user.role.name == 'Admin'):
            return Order.objects.all()
        # VENDOR / OWNER: strictly scoped to their own restaurant.
        return Order.objects.filter(restaurant__owner=user)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """
        Returns summary analytics data for the restaurant.
        """
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        queryset = self.get_queryset(request)

        if start_date_str and end_date_str:
            start_date = datetime.fromisoformat(start_date_str)
            end_date = datetime.fromisoformat(end_date_str)
            queryset = queryset.filter(created_at__range=(start_date, end_date))

        # Calculate analytics
        total_revenue = queryset.filter(status='DELIVERED').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        total_orders = queryset.count()
        average_order_value = queryset.filter(status='DELIVERED').aggregate(Avg('total_amount'))['total_amount__avg'] or 0
        completed_orders = queryset.filter(status='DELIVERED').count()
        cancelled_orders = queryset.filter(status='CANCELLED').count()
        customers = queryset.values('user').distinct().count()

        return Response({
            'total_revenue': total_revenue,
            'total_orders': total_orders,
            'average_order_value': average_order_value,
            'completed_orders': completed_orders,
            'cancelled_orders': cancelled_orders,
            'customers': customers
        })

    @action(detail=False, methods=['get'])
    def revenue_and_orders_chart(self, request):
        """
        Returns data for the revenue and orders chart.
        """
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        queryset = self.get_queryset(request)

        if start_date_str and end_date_str:
            start_date = datetime.fromisoformat(start_date_str)
            end_date = datetime.fromisoformat(end_date_str)
            queryset = queryset.filter(created_at__range=(start_date, end_date))

        chart_data = queryset.annotate(date=TruncDate('created_at')) \
            .values('date') \
            .annotate(total_revenue=Sum('total_amount', filter=Q(status='DELIVERED')),
                      total_orders=Count('id')) \
            .order_by('date')

        return Response(chart_data)

    @action(detail=False, methods=['get'])
    def order_analytics(self, request):
        """
        Returns the count of orders for each status.
        """
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        queryset = self.get_queryset(request)

        if start_date_str and end_date_str:
            start_date = datetime.fromisoformat(start_date_str)
            end_date = datetime.fromisoformat(end_date_str)
            queryset = queryset.filter(created_at__range=(start_date, end_date))

        order_analytics_data = queryset.values('status').annotate(count=Count('status'))

        return Response(order_analytics_data)

    @action(detail=False, methods=['get'])
    def top_selling_products(self, request):
        """
        Returns the top 5 selling products.
        """
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        queryset = self.get_queryset(request)

        if start_date_str and end_date_str:
            start_date = datetime.fromisoformat(start_date_str)
            end_date = datetime.fromisoformat(end_date_str)
            queryset = queryset.filter(created_at__range=(start_date, end_date))
            
        top_products = OrderItem.objects.filter(order__in=queryset).values('product__name') \
            .annotate(order_count=Count('order__id'), revenue=Sum('price')) \
            .order_by('-order_count')[:5]

        return Response(top_products)

    def _date_filtered(self, request):
        """Return the restaurant-scoped, date-filtered Order queryset."""
        queryset = self.get_queryset(request)
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        if start_date_str and end_date_str:
            try:
                start_date = datetime.fromisoformat(start_date_str)
                end_date = datetime.fromisoformat(end_date_str)
                queryset = queryset.filter(created_at__range=(start_date, end_date))
            except ValueError:
                pass
        return queryset

    @action(detail=False, methods=['get'])
    def order_analysis(self, request):
        """
        Order lifecycle summary: completed / cancelled / rejected counts and
        average preparation time (minutes).
        """
        queryset = self._date_filtered(request)
        completed = queryset.filter(status='DELIVERED').count()
        cancelled = queryset.filter(status='CANCELLED').count()
        preparing = queryset.filter(
            status__in=['PENDING', 'CONFIRMED', 'PREPARING', 'READY', 'OUT_FOR_DELIVERY']
        ).count()
        # "Rejected" = cancelled orders that never reached confirmation.
        rejected = 0
        for order in queryset.filter(status='CANCELLED'):
            had_confirmed = order.status_history.filter(
                status__in=['CONFIRMED', 'PREPARING', 'READY', 'DELIVERED']
            ).exists()
            if not had_confirmed:
                rejected += 1

        prep_time = queryset.aggregate(avg=Avg('restaurant__average_preparation_time'))['avg']
        return Response({
            'completed': completed,
            'cancelled': cancelled,
            'rejected': rejected,
            'preparing': preparing,
            'total': queryset.count(),
            'average_preparation_time': round(prep_time or 0, 1),
        })

    @action(detail=False, methods=['get'])
    def product_performance(self, request):
        """Per-product quantity sold and revenue, best- and worst-performing."""
        queryset = self._date_filtered(request)
        rows = (
            OrderItem.objects.filter(order__in=queryset)
            .values('product__name')
            .annotate(
                qty=Sum('quantity'),
                revenue=Sum('price'),
                order_count=Count('order__id', distinct=True),
            )
            .order_by('-revenue')
        )
        return Response(list(rows))

    @action(detail=False, methods=['get'])
    def customer_insights(self, request):
        """New vs returning customers, repeat order rate, average spend."""
        queryset = self._date_filtered(request)
        total_revenue = (
            queryset.filter(status='DELIVERED')
            .aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        )
        per_customer = queryset.values('user').annotate(order_total=Count('id'))
        total_customers = per_customer.count()
        returning = per_customer.filter(order_total__gt=1).count()
        new_customers = total_customers - returning
        repeat_rate = round((returning / total_customers) * 100, 1) if total_customers else 0.0
        avg_spend = round(total_revenue / total_customers, 2) if total_customers else 0.0

        return Response({
            'total_customers': total_customers,
            'new_customers': new_customers,
            'returning_customers': returning,
            'repeat_order_rate': repeat_rate,
            'average_customer_spend': avg_spend,
        })

    @action(detail=False, methods=['get'])
    def settlement(self, request):
        """Settlement snapshot: earnings, commission, taxes, discounts, refunds."""
        queryset = self._date_filtered(request)
        delivered = queryset.filter(status='DELIVERED')
        cancelled = queryset.filter(status='CANCELLED')

        gross_sales = delivered.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        total_taxes = delivered.aggregate(Sum('tax'))['tax__sum'] or 0
        total_discounts = delivered.aggregate(Sum('discount_amount'))['discount_amount__sum'] or 0
        refunds = cancelled.aggregate(Sum('total_amount'))['total_amount__sum'] or 0

        commission_rate = 10.0  # configurable platform commission % (no stored field yet)
        commission = round(gross_sales * (commission_rate / 100.0), 2)
        net_settlement = max(round(gross_sales - commission - refunds, 2), 0.0)

        history_qs = (
            self._date_filtered(request)
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(
                gross=Sum('total_amount', filter=Q(status='DELIVERED')),
                cancelled_amount=Sum('total_amount', filter=Q(status='CANCELLED')),
                orders_count=Count('id'),
            )
            .order_by('day')
        )
        history = [
            {
                'date': str(item['day']),
                'gross_sales': item['gross'] or 0,
                'cancelled': item['cancelled_amount'] or 0,
                'orders_count': item['orders_count'],
            }
            for item in history_qs
        ]

        return Response({
            'gross_sales': gross_sales,
            'total_taxes': total_taxes,
            'total_discounts': total_discounts,
            'commission': commission,
            'commission_rate': commission_rate,
            'refunds': refunds,
            'net_settlement': net_settlement,
            'history': history,
        })

    @action(detail=False, methods=['get'])
    def reports_summary(self, request):
        """
        Business Overview for the Reports page.
        Net sales = gross revenue - taxes - discounts - refunds.
        """
        queryset = self._date_filtered(request)
        delivered = queryset.filter(status='DELIVERED')
        cancelled = queryset.filter(status='CANCELLED')
        gross_sales = delivered.aggregate(total=Sum('total_amount'))['total'] or 0
        total_taxes = delivered.aggregate(total=Sum('tax'))['total'] or 0
        total_discounts = delivered.aggregate(total=Sum('discount_amount'))['total'] or 0
        refunds = cancelled.aggregate(total=Sum('total_amount'))['total'] or 0
        net_sales = max(round(gross_sales - total_taxes - total_discounts - refunds, 2), 0.0)
        total_orders = queryset.count()
        avg_order = delivered.aggregate(avg=Avg('total_amount'))['avg'] or 0
        cancel_rate = round((cancelled.count() / total_orders) * 100, 1) if total_orders else 0.0
        # Build the summary response (net sales = gross - taxes - discounts - refunds).
        summary = {
            'gross_sales': gross_sales,
            'net_sales': net_sales,
            'total_orders': total_orders,
            'average_order_value': round(avg_order, 2),
            'cancellation_rate': cancel_rate,
        }

        # Average rating across the owner's restaurant(s) from real reviews.
        restaurant_qs = (
            Restaurant.objects.filter(owner=self.request.user)
            if not (self.request.user.is_superuser or self.request.user.is_staff)
            else Restaurant.objects.all()
        )
        ratings = []
        for restaurant in restaurant_qs:
            avg = restaurant.reviews.aggregate(avg=Avg('rating'))['avg']
            if avg:
                ratings.append(avg)
        summary['average_rating'] = round(sum(ratings) / len(ratings), 1) if ratings else 0.0
        return Response(summary)

    @action(detail=False, methods=['get'])
    def export_csv(self, request):
        """
        Export a report table as a CSV download. Support report values:
        product_performance | order_analysis | settlement_history | customer_insights.
        """
        report = request.query_params.get('report', 'product_performance')
        queryset = self._date_filtered(request)
        filename = f"{report}_{request.query_params.get('start_date', 'report')}.csv"

        if report == 'order_analysis':
            rows = (
                queryset.values('status')
                .annotate(count=Count('id'))
                .order_by('status')
            )
            header = ['status', 'count']
            body = [[r['status'], r['count']] for r in rows]
        elif report == 'settlement_history':
            rows = (
                self._date_filtered(request)
                .annotate(day=TruncDate('created_at'))
                .values('day')
                .annotate(
                    gross=Sum('total_amount', filter=Q(status='DELIVERED')),
                    cancelled=Sum('total_amount', filter=Q(status='CANCELLED')),
                    orders=Count('id'),
                )
                .order_by('day')
            )
            header = ['date', 'gross_sales', 'cancelled', 'orders']
            body = [[str(r['day']), r['gross'] or 0, r['cancelled'] or 0, r['orders']] for r in rows]
        elif report == 'customer_insights':
            header = ['metric', 'value']
            insight = self.customer_insights(request).data
            body = [[k, v] for k, v in insight.items()]
        else:  # product_performance
            rows = (
                OrderItem.objects.filter(order__in=queryset)
                .values('product__name')
                .annotate(
                    qty=Sum('quantity'),
                    revenue=Sum('price'),
                    order_count=Count('order__id', distinct=True),
                )
                .order_by('-revenue')
            )
            header = ['product', 'quantity_sold', 'revenue', 'order_count']
            body = [[r['product__name'], r['qty'], r['revenue'], r['order_count']] for r in rows]

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow(header)
        writer.writerows(body)
        return response
