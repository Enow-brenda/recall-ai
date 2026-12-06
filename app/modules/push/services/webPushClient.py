import json
import logging

from pywebpush import WebPushException, webpush

from app.core.config import settings
from app.modules.push.models.pushSubscription import PushSubscription

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10
TIME_TO_LIVE_SECONDS = 24 * 60 * 60  # an alert older than a day is not worth showing
GONE_STATUS_CODES = {404, 410}


class PushSubscriptionGoneError(Exception):
    """The browser unsubscribed or the app was uninstalled: drop the subscription."""


class WebPushClient:
    """Sends one encrypted Web Push message (VAPID) to one device."""

    def send(self, subscription: PushSubscription, payload: dict) -> None:
        """Raises PushSubscriptionGoneError when the device is gone; logs other failures."""
        try:
            webpush(
                subscription_info={"endpoint": subscription.endpoint, "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth}},
                data=json.dumps(payload),
                vapid_private_key=settings.vapid_private_key,
                vapid_claims={"sub": settings.vapid_subject},
                ttl=TIME_TO_LIVE_SECONDS,
                timeout=TIMEOUT_SECONDS,
            )
        except WebPushException as error:
            status = getattr(error.response, "status_code", None)
            if status in GONE_STATUS_CODES:
                raise PushSubscriptionGoneError(subscription.endpoint) from None
            logger.warning("Web push failed (%s): %s", status, error)
