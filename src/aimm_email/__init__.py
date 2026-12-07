"""Email providers with known settings for AI Marketplace Monitor: Gmail (``[email.gmail]``).

Any other SMTP server needs no plugin: aimm's own ``smtp`` provider serves it.
"""

from .gmail import GmailNotificationConfig

__all__ = ["GmailNotificationConfig"]
