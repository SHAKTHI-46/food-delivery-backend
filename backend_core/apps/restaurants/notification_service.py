"""
Notification creation helper for the vendor dashboard.

Central place to create persisted Notification records from real events so the
Vendor Notifications page and the realtime WebSocket both stay in sync.
"""
from __future__ import annotations

import json

import redis as redis_lib

from .models import Notification


def create_notification(
    restaurant,
    *,
    ntype,
    title,
    message="",
    link="",
    metadata=None,
    publish=True,
):
    """
    Persist a notification for a restaurant and (optionally) push it live over
    the same Redis pubsub channel that the realtime FastAPI WebSocket listens on.

    `restaurant` is a Restaurant model instance. `ntype` is one of the
    Notification.NOTIFICATION_TYPE_CHOICES values.
    """
    notification = Notification.objects.create(
        restaurant=restaurant,
        type=ntype,
        title=title,
        message=message,
        link=link,
        metadata=metadata or {},
    )

    if publish and getattr(restaurant, "id", None):
        try:
            client = redis_lib.StrictRedis(host="localhost", port=6379, db=0)
            client.publish(
                "order_notifications",
                json.dumps(
                    {
                        "event": "NOTIFICATION",
                        "type": notification.type,
                        "notification_id": str(notification.id),
                        "title": notification.title,
                        "message": notification.message,
                        "link": notification.link,
                        "restaurant_id": str(restaurant.id),
                        "created_at": str(notification.created_at),
                    }
                ),
            )
        except Exception as exc:  # pragma: no cover - push is best-effort
            print(f"Notification publish error: {exc}")

    return notification


def create_order_notifications(order, *, is_new, previous_status=None):
    """
    Build the appropriate notification record(s) for an order event.

    Leverages the (already batched) status signals from apps.orders so the
    Vendor dashboard sees actionable, real events without duplicate systems.
    """
    restaurant = getattr(order, "restaurant", None)
    if restaurant is None:
        return None

    number = getattr(order, "order_number", None) or str(getattr(order, "id", ""))
    current = getattr(order, "status", "PENDING")
    link = f"/orders?highlight={order.pk}" if getattr(order, "pk", None) else "/orders"

    # New order event - the primary real-time notification.
    if is_new:
        return create_notification(
            restaurant,
            ntype=Notification.TYPE_NEW_ORDER,
            title=f"New order {number}",
            message=f"A new order {number} worth ₹{order.total_amount} was placed.",
            link=link,
            publish=True,
        )

    # Status transitions produce a follow-up notification.
    mapEvent = {
        "CONFIRMED": (
            Notification.TYPE_ORDER_ACCEPTED,
            "Order accepted",
            f"Order {number} was accepted and is moving to the kitchen.",
        ),
        "PREPARING": (
            Notification.TYPE_ORDER_ACCEPTED,
            "Order accepted",
            f"Order {number} is being prepared.",
        ),
        "READY": (
            Notification.TYPE_ORDER_ACCEPTED,
            "Order ready",
            f"Order {number} is ready.",
        ),
        "OUT_FOR_DELIVERY": (
            Notification.TYPE_DELIVERY_ASSIGNED,
            "Delivery assigned",
            f"A delivery partner is on the way for order {number}.",
        ),
        "DELIVERED": (
            Notification.TYPE_DELIVERY_ARRIVED,
            "Order delivered",
            f"Order {number} was delivered.",
        ),
        "CANCELLED": (
            Notification.TYPE_ORDER_CANCELLED,
            "Order cancelled",
            f"Order {number} was cancelled.",
        ),
    }

    notification_date = mapEvent.get(current)
    if notification_date:
        ntype, title, message = notification_date
        return create_notification(
            restaurant,
            ntype=ntype,
            title=title,
            message=message,
            link=link,
        )

    return None