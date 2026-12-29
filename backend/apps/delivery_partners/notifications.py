import logging

from django.conf import settings
from django.core.mail import send_mail


logger = logging.getLogger(__name__)


def send_order_notification(order):
    if not order.recipient_email:
        logger.warning(
            "Skipping customer email for order %s because the recipient email "
            "is empty.",
            order.order_number,
        )
        return

    tracking_url = (
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}/track/{order.tracking_token}"
    )
    status_label = order.get_status_display()
    if order.status == order.Status.ASSIGNED:
        subject = f"Order {order.order_number} has been assigned"
        message = (
            f"Hello {order.recipient_name},\n\n"
            f"Your order {order.order_number} has been assigned for delivery.\n"
            f"Track your order: {tracking_url}\n"
        )
    else:
        subject = f"Order {order.order_number}: {status_label}"
        message = (
            f"Hello {order.recipient_name},\n\n"
            f"Your order {order.order_number} is now {status_label.lower()}.\n"
            f"Track your order: {tracking_url}\n"
        )

    sent_count = send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [order.recipient_email],
        fail_silently=False,
    )
    if sent_count != 1:
        raise RuntimeError(
            f"Could not send delivery notification for order {order.order_number}."
        )
