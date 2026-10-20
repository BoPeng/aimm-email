"""Email notifications for AI Marketplace Monitor: SMTP (``email``) and Gmail (``gmail``)."""

from .channel import EmailError, EmailNotificationConfig, GmailNotificationConfig
from .messages import sample_listing

__all__ = [
    "EmailError",
    "EmailNotificationConfig",
    "GmailNotificationConfig",
    "sample_listing",
]
