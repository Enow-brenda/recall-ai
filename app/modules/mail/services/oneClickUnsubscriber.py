import ipaddress
import logging
import socket
from urllib.parse import urlsplit

import httpx

logger = logging.getLogger(__name__)

ONE_CLICK_BODY = {"List-Unsubscribe": "One-Click"}  # RFC 8058 section 3.2
TIMEOUT_SECONDS = 10
HTTPS = "https"
HTTPS_PORT = 443
HTTP_ERROR_FROM = 400
USER_AGENT = "Recall unsubscribe (RFC 8058)"


class OneClickUnsubscriber:
    """Sends the RFC 8058 one-click unsubscribe POST.

    The URL comes from an email header, so anyone can choose it: only public
    HTTPS addresses are called, and redirects are not followed, so a message
    cannot make the server reach into its own network.
    """

    def unsubscribe(self, url: str) -> bool:
        if not self.isSafeUrl(url):
            logger.info("Refused one-click unsubscribe to a non-public URL")
            return False
        try:
            response = httpx.post(
                url,
                data=ONE_CLICK_BODY,
                timeout=TIMEOUT_SECONDS,
                follow_redirects=False,
                headers={"User-Agent": USER_AGENT},
            )
        except httpx.HTTPError as error:
            logger.info("One-click unsubscribe failed: %s", error.__class__.__name__)
            return False
        return response.status_code < HTTP_ERROR_FROM

    @staticmethod
    def isSafeUrl(url: str) -> bool:
        try:
            parts = urlsplit(url)
            if parts.scheme != HTTPS or not parts.hostname or parts.username or parts.password:
                return False
            addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, parts.port or HTTPS_PORT)}
        except (ValueError, OSError):
            return False
        return bool(addresses) and all(ipaddress.ip_address(address.split("%", 1)[0]).is_global for address in addresses)
