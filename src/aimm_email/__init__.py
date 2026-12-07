"""Email providers with known settings for AI Marketplace Monitor.

``[email.gmail]``, ``[email.yahoo]``, ``[email.sohu]`` and others: a section needs only the
account's address and password. Any other SMTP server needs no plugin: aimm's own ``smtp``
provider serves it.
"""

from .gmail import GmailNotificationConfig
from .known import KnownProvider
from .providers import (
    AOLEmail,
    FastmailEmail,
    GMXEmail,
    ICloudEmail,
    NetEaseEmail,
    QQEmail,
    SohuEmail,
    YahooEmail,
    YandexEmail,
    ZohoEmail,
)

__all__ = [
    "AOLEmail",
    "FastmailEmail",
    "GMXEmail",
    "GmailNotificationConfig",
    "ICloudEmail",
    "KnownProvider",
    "NetEaseEmail",
    "QQEmail",
    "SohuEmail",
    "YahooEmail",
    "YandexEmail",
    "ZohoEmail",
]
